import copy
import json
import os
import time
from pathlib import Path
from PyQt6.QtCore import QObject, QRunnable, QThreadPool, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QIcon, QPixmap
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QComboBox, QLineEdit, QPlainTextEdit, QFileDialog, QMessageBox,
    QScrollArea, QGroupBox, QTableWidget, QTableWidgetItem, QHeaderView, QDialog,
    QDialogButtonBox, QFormLayout, QTabWidget, QCheckBox, QSystemTrayIcon, QMenu, QInputDialog, QFrame, QSlider)
from .settings import Settings
from .storage import ProjectStore, atomic_json
from .names import proposed
from .files import scan, media_path, plan, execute, rollback, available
from .prompts import prepare
from .monitor import OutputMonitor
from .sounds import UiSounds
from .prompt_pages import PromptPage, new_prompt_key


from .theme import STYLE
from .organizer import Organizer, label, ElidedLabel


def button(text, action, primary=False):
    widget = QPushButton(text)
    if primary:
        widget.setObjectName('primary')
    widget.clicked.connect(action)
    return widget


def combo(values, current=None):
    widget = QComboBox()
    widget.addItems([str(v) for v in values])
    if current is not None:
        if widget.findText(str(current)) < 0:
            widget.addItem(str(current))
        widget.setCurrentText(str(current))
    return widget


class Signals(QObject):
    done = pyqtSignal(object)
    error = pyqtSignal(str)


class Job(QRunnable):
    def __init__(self, action):
        super().__init__()
        self.action, self.signals = action, Signals()

    def run(self):
        try:
            self.signals.done.emit(self.action())
        except Exception as exc:
            self.signals.error.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self, settings=None):
        super().__init__()
        self.settings = settings or Settings()
        self.sounds = UiSounds(self, self.settings.data['sfx_volume'])
        self.store, self.state = None, None
        self.busy, self.quitting, self.paused = False, False, False
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self.monitor = OutputMonitor()
        self.monitor.detected.connect(self.detected)
        self.monitor.failed.connect(lambda message: self.statusBar().showMessage(message))
        self.setWindowTitle('4Gamers • Mídia Hub')
        self.resize(1360, 900)
        self.setMinimumSize(1050, 650)
        pixmap = QPixmap(32, 32)
        pixmap.fill(QColor('#9980ff'))
        logo_path = Path(__file__).parent / 'assets' / 'logo-4gamers.png'
        if logo_path.exists():
            pixmap = QPixmap(str(logo_path))
        self.setWindowIcon(QIcon(pixmap))
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        menu = QMenu()
        menu.addAction('Abrir', self.showNormal)
        self.pause_action = QAction('Pausar monitoramento', self)
        self.pause_action.setCheckable(True)
        self.pause_action.toggled.connect(self.pause_monitor)
        menu.addAction(self.pause_action)
        menu.addAction('Sair', self.quit_app)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason: self.showNormal() if reason == QSystemTrayIcon.ActivationReason.DoubleClick else None)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        self.render()

    def error(self, message):
        self.sounds.play('error')
        QMessageBox.warning(self, 'Não foi possível concluir', message)

    def work(self, action, done):
        if self.busy:
            return
        self.busy = True
        self.centralWidget().setEnabled(False)
        self.statusBar().showMessage('Trabalhando… aguarde a operação de disco.')
        job = Job(action)
        self.job = job
        def finish(value):
            self.busy = False
            self.centralWidget().setEnabled(True)
            self.statusBar().clearMessage()
            try:
                done(value)
            except Exception as exc:
                self.error(str(exc))
        def fail(message):
            self.busy = False
            self.centralWidget().setEnabled(True)
            self.statusBar().showMessage('Operação interrompida. Nenhum conflito será sobrescrito.')
            self.error(message)
            self.render()
        job.signals.done.connect(finish)
        job.signals.error.connect(fail)
        self.pool.start(job)

    def save(self):
        if not self.store:
            return False
        try:
            self.store.save(self.state)
            if getattr(self, 'save_status', None):
                self.save_status.setText('●  Tudo salvo neste aparelho')
            return True
        except Exception as exc:
            if getattr(self, 'save_status', None):
                self.save_status.setText('Alterações não salvas')
            self.error(str(exc))
            return False

    def choose_project(self):
        path = QFileDialog.getExistingDirectory(self, 'Selecionar projeto existente', self.settings.data['root'])
        if path:
            self.open_project(path)

    def close_project(self):
        if self.busy or not self.store:
            return
        if not self.save():
            return
        self.monitor.stop()
        self.store.close()
        self.store, self.state = None, None
        self.render()
        self.sounds.play('open')

    def remove_recent(self, path):
        self.settings.data['recent'] = [p for p in self.settings.data['recent'] if p != path]
        self.settings.save()
        self.render()
        self.sounds.play('remove')

    def template_name(self, key):
        return self.settings.data['template_meta'].get(key, {}).get('name', key)

    def template_choices(self, mode, current=None):
        control = QComboBox()
        for key in self.settings.data['templates']:
            if self.settings.data['template_meta'][key]['mode'] == mode:
                control.addItem(self.template_name(key), key)
        if current and control.findData(current) < 0:
            control.addItem(self.template_name(current), current)
        if current:
            control.setCurrentIndex(control.findData(current))
        return control

    def open_project(self, path):
        self.monitor.stop()
        if self.store:
            self.store.close()
            self.store = None
        self.state = None
        def load():
            store = ProjectStore(path)
            try:
                state = store.load()
                journal_path = store.folder / 'rename.json'
                if journal_path.exists():
                    journal = json.loads(journal_path.read_text(encoding='utf-8'))
                    if journal['status'] in ('running', 'renamed', 'rolling_back', 'rolled_back'):
                        return store, state, journal
                state['media'] = scan(store.root, state['media'])
                state['takes'] = sorted(set(state['takes']) | {m['take'] for m in state['media'] if m['take']})
                store.save(state)
                return store, state, None
            except Exception:
                store.close()
                raise
        def loaded(result):
            self.store, self.state, journal = result
            if journal:
                self.render()
                QMessageBox.information(self, 'Renomeação interrompida', 'Há uma operação pendente. Use “Recuperar renomeação” antes de continuar.')
                return
            recent = self.settings.data['recent']
            self.settings.data['recent'] = [str(self.store.root)] + [p for p in recent if p != str(self.store.root)][:7]
            self.settings.save()
            self.render()
            self.restart_monitor()
        self.work(load, loaded)

    def render(self):
        # Rebuild only for project/flow changes, never for a clip transfer.
        active = self.tabs.currentIndex() if getattr(self, 'tabs', None) else 0
        self.setUpdatesEnabled(False)
        try:
            self._render(active)
        finally:
            self.setUpdatesEnabled(True)

    def _render(self, active):
        self.tabs = None
        self.organizer = None
        page = QWidget()
        page.setObjectName('shell')
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 22, 28, 14)
        layout.setSpacing(16)
        top = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(self.windowIcon().pixmap(46, 46))
        top.addWidget(logo)
        brand = QVBoxLayout()
        brand.setSpacing(2)
        brand.addWidget(label('Mídia Hub', 'brand'))
        brand.addWidget(label('4Gamers · suas gravações em ordem'))
        top.addLayout(brand)
        top.addStretch()
        self.save_status = label('●  Tudo salvo neste aparelho' if self.store else '●  Pronto para organizar', 'saved')
        top.addWidget(self.save_status)
        top.addSpacing(18)
        top.addWidget(button('Configurações', self.configure))
        if self.store:
            top.addWidget(button('Fechar projeto', self.close_project))
        top.addWidget(button('Trocar projeto' if self.store else 'Selecionar projeto', self.choose_project))
        layout.addLayout(top)
        if not self.store:
            layout.addStretch()
            hero = QFrame()
            hero.setObjectName('panel')
            welcome = QVBoxLayout(hero)
            welcome.setContentsMargins(32, 32, 32, 32)
            welcome.setSpacing(12)
            welcome.addWidget(label('DO TAKE AO VÍDEO PRONTO', 'eyebrow'))
            welcome.addWidget(label('Um lugar para organizar suas gravações.', 'hero'))
            welcome.addWidget(label('Separe por take, padronize os nomes e prepare sua próxima edição.'))
            choose = button('Selecionar pasta do projeto  →', self.choose_project, True)
            welcome.addWidget(choose, 0, Qt.AlignmentFlag.AlignLeft)
            layout.addWidget(hero)
            if self.settings.data['recent']:
                layout.addWidget(label('PROJETOS RECENTES', 'eyebrow'))
            for path in self.settings.data['recent']:
                row = QHBoxLayout()
                recent = button(Path(path).name + '   →', lambda checked=False, p=path: self.open_project(p))
                recent.setToolTip(path)
                row.addWidget(recent, 1)
                remove = button('Remover dos recentes', lambda checked=False, p=path: self.remove_recent(p))
                remove.setToolTip('Retira apenas da lista. A pasta e as mídias são preservadas.')
                row.addWidget(remove)
                layout.addLayout(row)
            layout.addStretch()
        else:
            project = QFrame()
            project.setObjectName('panel')
            info = QHBoxLayout(project)
            info.setContentsMargins(18, 14, 18, 14)
            names = QVBoxLayout()
            names.setSpacing(3)
            names.addWidget(label(self.store.root.name, 'sectionTitle'))
            names.addWidget(ElidedLabel(str(self.store.root), 'muted'))
            info.addLayout(names, 1)
            info.addWidget(label('Perfil da edição'))
            profile = self.template_choices('initial', self.state['profile'])
            profile.currentIndexChanged.connect(lambda _: self.change_profile(profile.currentData()))
            info.addWidget(profile)
            layout.addWidget(project)
            journal_path = self.store.folder / 'rename.json'
            pending = journal_path.exists() and json.loads(journal_path.read_text(encoding='utf-8'))['status'] in ('running', 'renamed', 'rolling_back', 'rolled_back')
            if pending:
                layout.addWidget(label('Renomeação pendente: recupere os nomes anteriores para retomar o projeto.'))
                layout.addWidget(button('Recuperar renomeação', self.recover, True))
            else:
                self.tabs = QTabWidget()
                self.tabs.tabBar().setExpanding(True)
                self.tabs.addTab(self.organize_page(), '01   Organizar mídias')
                self.tabs.addTab(self.workflow_page(), '02   Edição / Premiere')
                self.tabs.addTab(self.exports_page(), '03   Motion / Cortes')
                self.tabs.setCurrentIndex(min(active, 2))
                layout.addWidget(self.tabs, 1)
                footer = QFrame()
                footer.setObjectName('footer')
                foot = QHBoxLayout(footer)
                foot.setContentsMargins(16, 12, 16, 12)
                self.counter = label('')
                foot.addWidget(self.counter)
                foot.addStretch()
                foot.addWidget(button('Exportação concluída', self.export_dialog))
                self.review_button = button('Revisar nomes  →', self.review, True)
                foot.addWidget(self.review_button)
                self.tabs.currentChanged.connect(lambda index: self.review_button.setVisible(index == 0))
                self.review_button.setVisible(self.tabs.currentIndex() == 0)
                layout.addWidget(footer)
                self.update_counter()
        self.setCentralWidget(page)

    def update_counter(self):
        assigned = sum(m['take'] is not None and not m['ignored'] for m in self.state['media'])
        pending = sum(m['take'] is None and not m['ignored'] for m in self.state['media'])
        self.counter.setText(f"{len(self.state['media'])} mídias   ·   {assigned} em takes   ·   {pending} a classificar")

    def refresh_organizer(self):
        if self.organizer:
            self.organizer.sync()
            self.update_counter()

    def change_profile(self, value):
        self.state['profile'] = value
        self.save()

    def organize_page(self):
        self.organizer = Organizer(self)
        return self.organizer

    def assign(self, item, value):
        before = (item['ignored'], item['take'])
        item['ignored'] = value == 'Ignorar'
        item['take'] = int(value.split()[1]) if value.startswith('Take ') else None
        if not self.save():
            item['ignored'], item['take'] = before
        # Defer until the combo popup closes, then reparent the same card.
        QTimer.singleShot(0, self.refresh_organizer)

    def add_take(self):
        number = 1
        while number in self.state['takes']:
            number += 1
        self.state['takes'].append(number)
        self.state['takes'].sort()
        self.save()
        self.refresh_organizer()

    def remove_take(self, take):
        members = [m for m in self.state['media'] if m['take'] == take]
        if members and QMessageBox.question(self, 'Remover take', f'Remover o Take {take}? As {len(members)} mídias voltarão para “A classificar”. Nenhum arquivo será apagado ou renomeado.') != QMessageBox.StandardButton.Yes:
            return
        before = copy.deepcopy(self.state)
        for item in members:
            item['take'] = None
        self.state['takes'].remove(take)
        if not self.save():
            self.state = before
            self.render()
            return
        self.refresh_organizer()
        self.sounds.play('remove')

    def select_media(self, take):
        paths, _ = QFileDialog.getOpenFileNames(self, 'Selecionar mídias do take', str(self.store.root / 'Midia'), 'Mídias (*.mp4 *.mov *.mxf *.avi *.mkv *.mts *.m2ts *.wav *.mp3 *.m4a *.aac *.flac *.aiff *.ogg)')
        if not paths:
            return
        try:
            relative = [str(media_path(self.store.root, p).relative_to(self.store.root)) for p in paths]
            self.state['media'] = scan(self.store.root, self.state['media'])
            selected = [m for m in self.state['media'] if m['path'] in relative]
            if any(m['take'] not in (None, take) for m in selected):
                if QMessageBox.question(self, 'Transferir mídias', 'Há arquivos em outro take. Transferir para este take?') != QMessageBox.StandardButton.Yes:
                    return
            for item in selected:
                item.update(take=take, ignored=False)
            self.save()
            self.refresh_organizer()
        except Exception as exc:
            self.error(str(exc))

    def review(self):
        snapshot = copy.deepcopy(self.state['media'])
        def reviewed(operations):
            if not operations:
                QMessageBox.information(self, 'Nomes em dia', 'Não há nomes para alterar. Mídias não atribuídas ou ignoradas ficam fora do lote.')
                return
            dialog = QDialog(self)
            dialog.setWindowTitle('Revisar renomeação')
            dialog.resize(1000, 600)
            layout = QVBoxLayout(dialog)
            layout.addWidget(QLabel('Renomear mídias já importadas pode deixá-las offline no Premiere.\nO Hub não atualiza o arquivo .prproj.'))
            text = QPlainTextEdit('\n\n'.join(f"{op['source']}\n→ {op['target']}" for op in operations))
            text.setReadOnly(True)
            layout.addWidget(text)
            confirm = QCheckBox('Revisei os nomes e confirmo a renomeação, ciente dos vínculos no Premiere.')
            layout.addWidget(confirm)
            apply = button('Aplicar nomes', dialog.accept, True)
            apply.setEnabled(False)
            confirm.toggled.connect(apply.setEnabled)
            layout.addWidget(apply)
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return
            def rename():
                self.store.save(self.state)
                journal = execute(self.store.root, operations, self.store.folder / 'rename.json', copy.deepcopy(self.state))
                mapping = {op['source']: op['target'] for op in operations}
                for item in self.state['media']:
                    item['path'] = mapping.get(item['path'], item['path'])
                self.state['history'].append(copy.deepcopy(operations))
                self.store.save(self.state)
                journal['status'] = 'committed'
                atomic_json(self.store.folder / 'rename.json', journal)
            self.work(rename, lambda _: self.render())
        self.work(lambda: plan(self.store.root, snapshot), reviewed)

    def recover(self):
        def action():
            path = self.store.folder / 'rename.json'
            journal = json.loads(path.read_text(encoding='utf-8'))
            rollback(self.store.root, journal, path)
            if 'before_state' in journal:
                # Restore only organization; keep later workflow requests and settings.
                for key in ('media', 'takes', 'history'):
                    self.state[key] = copy.deepcopy(journal['before_state'][key])
            else:
                mapping = {op['target']: op['source'] for op in journal['operations']}
                for item in self.state['media']:
                    item['path'] = mapping.get(item['path'], item['path'])
            self.store.save(self.state)
            journal['status'] = 'reverted'
            atomic_json(path, journal)
        self.work(action, lambda _: self.open_project(str(self.store.root)))

    def undo(self):
        path = self.store.folder / 'rename.json'
        if not path.exists() or json.loads(path.read_text(encoding='utf-8'))['status'] != 'committed':
            self.error('Não há uma última renomeação disponível para desfazer.')
            return
        if QMessageBox.question(self, 'Desfazer nomes', 'Restaurar os nomes anteriores? Isso também pode afetar vínculos no Premiere.') == QMessageBox.StandardButton.Yes:
            self.recover()

    def workflow_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 18, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(label('PRÓXIMA ETAPA', 'eyebrow'))
        layout.addWidget(label('Da organização à edição', 'hero'))
        layout.addWidget(label('Prepare a edição no Claude e traga a timeline para o Premiere.'))
        for number, title, description, actions in [
            ('01', 'Preparar a edição', 'Revise o prompt e copie para o Claude com acesso ao plugin e à pasta.',
             [('Preparar prompt  →', lambda: self.prepare_prompt('initial'), True), ('Abrir pasta', lambda: self.open_folder(self.store.root), False)]),
            ('02', 'Revisar no Premiere', 'Selecione o resultado gerado. Importe e confira a timeline no Premiere.',
             [('Selecionar timeline', self.select_result, False), ('Já importei no Premiere', self.mark_imported, False)])]:
            panel = QFrame()
            panel.setObjectName('panel')
            row = QHBoxLayout(panel)
            row.setContentsMargins(20, 20, 20, 20)
            row.setSpacing(16)
            row.addWidget(label(number, 'badge'))
            text = QVBoxLayout()
            text.addWidget(label(title, 'sectionTitle'))
            hint = label(description)
            hint.setWordWrap(True)
            text.addWidget(hint)
            row.addLayout(text, 1)
            for caption, callback, primary in actions:
                row.addWidget(button(caption, callback, primary))
            layout.addWidget(panel)
        layout.addWidget(label('Etapa atual: ' + self.state['stage'], 'saved'))
        layout.addWidget(label('SOLICITAÇÕES RECENTES', 'eyebrow'))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        requests = QVBoxLayout(content)
        requests.setContentsMargins(0, 0, 8, 0)
        requests.setSpacing(8)
        if not self.state['runs']:
            requests.addWidget(label('Nenhuma solicitação ainda. Comece preparando o prompt da edição.'))
        for run in self.state['runs'][-8:][::-1]:
            panel = QFrame()
            panel.setObjectName('panel')
            row = QHBoxLayout(panel)
            row.setContentsMargins(16, 12, 16, 12)
            row.addWidget(label(run.get('template_name', 'Edição inicial' if run['kind'] == 'initial' else self.template_name(run['kind'])), 'sectionTitle'))
            row.addWidget(label(run['status'], 'badge'))
            row.addStretch()
            row.addWidget(button('Ver prompt', lambda checked=False, r=run: self.prompt_dialog(r)))
            row.addWidget(button('Saída', lambda checked=False, r=run: self.open_folder(self.store.root / r['output'])))
            panel.setToolTip(run['id'])
            requests.addWidget(panel)
        requests.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        layout.addWidget(label('Modo assistido · copiar o prompt não envia arquivos. Revise cada saída antes de usar.'))
        return page

    def exports_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 18, 0, 0)
        layout.setSpacing(14)
        layout.addWidget(label('DEPOIS DO RENDER', 'eyebrow'))
        layout.addWidget(label('Seu vídeo pode ir além.', 'hero'))
        layout.addWidget(label('Escolha o que criar a partir da exportação finalizada no Premiere.'))
        options = QHBoxLayout()
        options.setSpacing(16)
        for kind, title, description, detail in [
            ('Motion', 'Dê movimento à sua edição', 'Aplique motion em elementos específicos ou no vídeo inteiro.', '16:9, 9:16 ou ambos · você define o escopo'),
            ('Cortes', 'Transforme em novos cortes', 'Selecione as exportações e descreva os cortes que deseja gerar.', '16:9, 9:16 ou ambos · a partir do vídeo pronto')]:
            panel = QFrame()
            panel.setObjectName('panel')
            box = QVBoxLayout(panel)
            box.setContentsMargins(24, 24, 24, 24)
            box.setSpacing(16)
            box.addWidget(label(self.template_name(kind).upper(), 'eyebrow'))
            box.addWidget(label(title, 'sectionTitle'))
            hint = label(description)
            hint.setWordWrap(True)
            box.addWidget(hint)
            box.addWidget(label(detail))
            box.addSpacing(8)
            box.addWidget(button('Selecionar vídeo para ' + self.template_name(kind) + '  →', lambda checked=False, k=kind: self.export_dialog(k), True))
            options.addWidget(panel, 1)
        layout.addLayout(options)
        for key, meta in self.settings.data['template_meta'].items():
            if meta['mode'] == 'export' and key not in ('Motion', 'Cortes'):
                layout.addWidget(button('Selecionar vídeo para ' + meta['name'] + '  →', lambda checked=False, k=key: self.export_dialog(k)))
        layout.addWidget(label('A renderização precisa estar concluída. Você revisa o pedido antes de copiar para o Claude.'))
        layout.addStretch()
        return page

    def prepare_prompt(self, kind, exports=None, extra=''):
        if not self.settings.data['templates'].get(self.state['profile'] if kind == 'initial' else kind, '').strip():
            self.error('Preencha o modelo nas configurações e tente novamente.')
            self.configure()
            return
        def action():
            if kind == 'initial' and plan(self.store.root, self.state['media']):
                raise ValueError('Há nomes pendentes. Revise e aplique os nomes antes de preparar a edição.')
            if exports:
                before = [available(Path(p)) for p in exports]
                time.sleep(2)
                if before != [available(Path(p)) for p in exports]:
                    raise ValueError('Uma exportação ainda está sendo gravada. Aguarde o término no Premiere.')
            return prepare(self.store.root, self.state, self.settings.data, kind, exports, extra)
        def ready(run):
            self.state['runs'].append(run)
            self.state['exports'] = exports or self.state['exports']
            if self.save():
                self.prompt_dialog(run)
                self.render()
        self.work(action, ready)

    def prompt_dialog(self, run):
        dialog = QDialog(self)
        dialog.setWindowTitle('Revisar prompt • modo assistido')
        dialog.resize(900, 680)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel('Cole no Claude que tem acesso ao plugin e às pastas.\nA autorização de acesso acontece no Claude. Nenhum envio é feito pelo Hub.'))
        edit = QPlainTextEdit(run['prompt'])
        layout.addWidget(edit)
        def copy_prompt():
            if not edit.toPlainText().strip():
                self.error('O prompt não pode ficar vazio.')
                return
            run['prompt'] = edit.toPlainText()
            run['status'] = 'Aguardando ação no Claude'
            self.state['stage'] = 'Edição inicial' if run['kind'] == 'initial' else 'Motion / Cortes'
            if self.save():
                QApplication.clipboard().setText(run['prompt'])
                self.sounds.play('success')
                self.restart_monitor()
                dialog.accept()
        layout.addWidget(button('Copiar prompt e acompanhar a pasta de saída', copy_prompt, True))
        dialog.exec()

    def export_dialog(self, default_kind=None):
        dialog = QDialog(self)
        dialog.setWindowTitle('Exportação concluída • Motion / Cortes')
        dialog.resize(880, 620)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel('Confirme o término da renderização no Premiere e selecione apenas as versões desejadas.'))
        table = QTableWidget(0, 3)
        table.setHorizontalHeaderLabels(['Arquivo', 'Tamanho', 'Modificação'])
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        selected = []
        def rebuild():
            from datetime import datetime
            table.setRowCount(len(selected))
            for row, path in enumerate(selected):
                p = Path(path)
                stat = p.stat()
                for col, value in enumerate((p.name, f'{stat.st_size / 1024**2:.1f} MB', datetime.fromtimestamp(stat.st_mtime).strftime('%d/%m/%Y %H:%M:%S'))):
                    table.setItem(row, col, QTableWidgetItem(value))
        def select():
            paths, _ = QFileDialog.getOpenFileNames(dialog, 'Selecionar exportações finalizadas', str(self.store.root / 'Exports'), 'Vídeos (*.mp4 *.mov *.mxf *.mkv *.avi)')
            selected.extend(p for p in paths if p not in selected)
            try:
                rebuild()
            except OSError as exc:
                self.error(str(exc))
        def remove():
            for row in sorted({index.row() for index in table.selectedIndexes()}, reverse=True):
                selected.pop(row)
            rebuild()
        layout.addWidget(table)
        buttons = QHBoxLayout()
        buttons.addWidget(button('Selecionar exportações', select))
        buttons.addWidget(button('Remover seleção', remove))
        layout.addLayout(buttons)
        form = QFormLayout()
        kind = self.template_choices('export', default_kind if isinstance(default_kind, str) else 'Motion')
        scope = combo(['Vídeo inteiro', 'Elementos específicos'])
        ratio = combo(['16:9', '9:16', '16:9 e 9:16'])
        instructions = QPlainTextEdit()
        instructions.setPlaceholderText('Descreva os elementos, trechos, estilo ou objetivo do resultado.')
        form.addRow('Etapa', kind)
        form.addRow('Aplicar motion em', scope)
        form.addRow('Formato de saída', ratio)
        form.addRow('Instruções adicionais', instructions)
        kind.currentIndexChanged.connect(lambda _: scope.setEnabled(kind.currentData() == 'Motion'))
        scope.setEnabled(kind.currentData() == 'Motion')
        layout.addLayout(form)
        confirmation = QCheckBox('A renderização terminou e estes são os arquivos que quero processar.')
        layout.addWidget(confirmation)
        def submit():
            if not selected or not confirmation.isChecked():
                self.error('Selecione os arquivos e confirme que a renderização terminou.')
                return
            if kind.currentData() == 'Motion' and scope.currentText() == 'Elementos específicos' and not instructions.toPlainText().strip():
                self.error('Descreva os elementos que devem receber motion.')
                return
            previous = {p for r in self.state['runs'] for p in r.get('exports', [])}
            if previous.intersection(selected) and QMessageBox.question(dialog, 'Reprocessar exportação', 'Esta exportação já foi preparada antes. Criar uma nova solicitação em outra pasta de saída?') != QMessageBox.StandardButton.Yes:
                return
            dialog.accept()
            extra = f'Formato de saída: {ratio.currentText()}.\n'
            if kind.currentData() == 'Motion':
                extra += f'Aplicar motion em: {scope.currentText()}.\n'
            extra += instructions.toPlainText()
            self.prepare_prompt(kind.currentData(), selected, extra)
        layout.addWidget(button('Preparar no Claude • revisar prompt', submit, True))
        dialog.exec()

    def select_result(self):
        paths, _ = QFileDialog.getOpenFileNames(self, 'Selecionar resultado para revisar no Premiere', str(self.store.root / self.state['destinations']['initial']))
        if paths:
            runs = [r for r in self.state['runs'] if r['kind'] == 'initial']
            if runs:
                runs[-1]['results'] = list(dict.fromkeys(runs[-1]['results'] + paths))
                runs[-1]['status'] = 'Saída detectada'
            self.state['selected_timeline'] = paths
            self.state['stage'] = 'Revisar resultado no Premiere'
            self.save()
            self.render()

    def mark_imported(self):
        if QMessageBox.question(self, 'Importação manual', 'Você já importou e verificou a timeline no Premiere?') == QMessageBox.StandardButton.Yes:
            self.state['stage'] = 'Exportação'
            self.save()
            self.render()

    def detected(self, run_id, path):
        if self.busy:
            QTimer.singleShot(500, lambda: self.detected(run_id, path))
            return
        if not self.state:
            return
        for run in self.state['runs']:
            if run['id'] == run_id and path not in run['results']:
                run['results'].append(path)
                run['status'] = 'Saída detectada'
                self.save()
                message = 'Saída detectada — revisar para importar no Premiere' if run['kind'] == 'initial' else 'Saída detectada — revise o resultado do plugin'
                self.statusBar().showMessage(message)
                self.tray.showMessage('4Gamers Mídia Hub', message)
                self.sounds.play('notify')

    def restart_monitor(self):
        if self.store and not self.paused:
            self.monitor.start(copy.deepcopy(self.state['runs']), self.store.root)

    def pause_monitor(self, paused):
        self.paused = paused
        self.monitor.stop() if paused else self.restart_monitor()
        self.statusBar().showMessage('Monitoramento pausado' if paused else 'Monitoramento ativo')

    def open_folder(self, path):
        try:
            os.startfile(str(path))
        except OSError as exc:
            self.error(str(exc))

    def configure(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('Configurações')
        dialog.resize(850, 700)
        layout = QVBoxLayout(dialog)
        tabs = QTabWidget()
        tabs.setUsesScrollButtons(True)
        general = QWidget()
        form = QFormLayout(general)
        fields = {}
        for key, label in [('root', 'Raiz dos projetos'), ('cameras', 'Câmeras'), ('people', 'Pessoas / foco'), ('audio', 'Fontes de áudio')]:
            value = self.settings.data[key]
            edit = QLineEdit(', '.join(value) if isinstance(value, list) else value)
            fields[key] = edit
            form.addRow(label, edit)
        form.addRow(QLabel('Listas: separe por vírgulas. Remover uma opção desativa sugestões futuras;\nclassificações salvas são preservadas. Use nomes sem hífen ou underscore.'))
        tray = QCheckBox('Ao fechar, manter na bandeja (use Sair para encerrar)')
        tray.setChecked(self.settings.data['tray'])
        form.addRow(tray)
        volume_row = QHBoxLayout()
        volume = QSlider(Qt.Orientation.Horizontal)
        volume.setRange(0, 100)
        volume.setValue(self.settings.data['sfx_volume'])
        volume.setAccessibleName('Volume dos efeitos sonoros')
        volume_text = QLabel(f'{volume.value()}%')
        volume_row.addWidget(volume, 1)
        volume_row.addWidget(volume_text)
        volume_row.addWidget(button('Ouvir', lambda: self.sounds.play('select')))
        volume.valueChanged.connect(lambda value: (self.sounds.set_volume(value), volume_text.setText(f'{value}%')))
        form.addRow('Volume SFX • 0 = mudo', volume_row)
        destinations = {}
        if self.state:
            for key, value in self.state['destinations'].items():
                edit = QLineEdit(value)
                destinations[key] = edit
                form.addRow('Destino ' + key, edit)
        tabs.addTab(general, 'Geral')
        templates = {}
        def add_page(key, text, meta):
            page = PromptPage(key, text, meta, tabs)
            templates[key] = page
            tabs.addTab(page, meta['name'])
            return page
        for key, value in self.settings.data['templates'].items():
            add_page(key, value, self.settings.data['template_meta'][key])
        def new_page():
            name, ok = QInputDialog.getText(dialog, 'Adicionar página de prompt', 'Nome da página:')
            if not ok:
                return
            name = name.strip()
            if not name or name.casefold() in {page.name.text().strip().casefold() for page in templates.values()}:
                self.error('Escolha um nome não vazio e diferente das páginas existentes.')
                return
            key = new_prompt_key()
            page = add_page(key, '', {'name': name, 'mode': 'export', 'destination': 'ResultadosClaude/' + key})
            tabs.setCurrentWidget(page)
        form.addRow('Prompts do Claude', button('+ Adicionar página de prompt', new_page))
        form.addRow(QLabel('Para renomear, abra a aba do prompt e edite “Nome da página”.\nEscolha se a nova página usa os takes ou um vídeo já exportado.'))
        layout.addWidget(tabs)
        def save_settings():
            from .names import valid_component
            try:
                data = copy.deepcopy(self.settings.data)
                for key, edit in fields.items():
                    if key == 'root':
                        data[key] = edit.text().strip()
                    else:
                        values = list(dict.fromkeys(v.strip() for v in edit.text().split(',') if v.strip()))
                        if not values:
                            raise ValueError('As listas precisam de pelo menos uma opção.')
                        for value in values:
                            valid_component(value)
                            if '_' in value or '-' in value:
                                raise ValueError('Não use hífen ou underscore nas opções.')
                        data[key] = values
                values = {key: page.values() for key, page in templates.items()}
                names = [meta['name'].casefold() for _, meta in values.values()]
                if len(set(names)) != len(names):
                    raise ValueError('Cada página de prompt precisa ter um nome diferente.')
                data['templates'] = {key: text for key, (text, _) in values.items()}
                data['template_meta'] = {key: meta for key, (_, meta) in values.items()}
                data['sfx_volume'] = volume.value()
                data['tray'] = tray.isChecked()
                for key, edit in destinations.items():
                    if not edit.text().strip():
                        raise ValueError('Preencha os destinos de saída.')
                self.settings.data = data
                self.settings.save()
                if self.state:
                    self.state['destinations'] = {key: edit.text().strip() for key, edit in destinations.items()}
                    if not self.save():
                        return
                dialog.accept()
                self.render()
                self.sounds.play('success')
            except Exception as exc:
                self.error(str(exc))
        layout.addWidget(button('Salvar configurações', save_settings, True))
        dialog.exec()
        self.sounds.set_volume(self.settings.data['sfx_volume'])

    def quit_app(self):
        self.quitting = True
        self.close()

    def closeEvent(self, event):
        if self.busy:
            event.ignore()
            self.statusBar().showMessage('Aguarde a operação terminar antes de sair.')
            return
        if self.settings.data['tray'] and not self.quitting and self.tray.isVisible():
            self.hide()
            self.tray.showMessage('Mídia Hub continua aberto', 'Use Abrir ou Sair no ícone da bandeja. O monitoramento continua ativo.')
            event.ignore()
            return
        self.monitor.stop()
        self.sounds.close()
        if self.store:
            self.store.close()
        event.accept()

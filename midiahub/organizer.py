"""Persistent take sections: moving a clip reparents its card, not the window."""
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (QWidget, QFrame, QLabel, QPushButton, QComboBox,
    QLineEdit, QVBoxLayout, QHBoxLayout, QGridLayout, QScrollArea, QSizePolicy)
from .names import proposed


def label(text, role='muted'):
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setObjectName(role)
    return widget


def action(text, callback, role=''):
    widget = QPushButton(text)
    widget.setObjectName(role)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.clicked.connect(callback)
    return widget


class ElidedLabel(QLabel):
    """A one-line name that never widens a card beyond the viewport."""
    def __init__(self, text='', role=''):
        super().__init__()
        self.full_text = ''
        self.setObjectName(role)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setText(text)

    def setText(self, text):
        self.full_text = text
        self.setToolTip(text)
        self.elide()

    def elide(self):
        super().setText(self.fontMetrics().elidedText(self.full_text, Qt.TextElideMode.ElideMiddle, max(20, self.width())))

    def resizeEvent(self, event):
        self.elide()
        super().resizeEvent(event)


class MediaCard(QFrame):
    def __init__(self, hub, item):
        super().__init__()
        self.hub, self.item = hub, item
        self.section_key = None
        self.setObjectName('mediaCard')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)
        head = QHBoxLayout()
        self.badge = label(item['kind'].upper(), 'badge')
        head.addWidget(self.badge)
        names = QVBoxLayout()
        names.setSpacing(3)
        self.filename = ElidedLabel(Path(item['path']).name)
        self.filename.setStyleSheet('font-weight: 600; font-size: 14px;')
        self.summary = ElidedLabel('', 'muted')
        names.addWidget(self.filename)
        names.addWidget(self.summary)
        head.addLayout(names, 1)
        head.addWidget(label('Mover para'))
        self.assignment = QComboBox()
        self.assignment.setMinimumWidth(145)
        self.assignment.setAccessibleName('Take de ' + Path(item['path']).name)
        head.addWidget(self.assignment)
        self.edit = action('Ajustar', self.toggle_editor, 'ghost')
        self.edit.setCheckable(True)
        head.addWidget(self.edit)
        layout.addLayout(head)
        preview_row = QHBoxLayout()
        preview_row.addWidget(label('NOME FINAL', 'eyebrow'))
        self.preview = ElidedLabel('', 'preview')
        preview_row.addWidget(self.preview, 1)
        layout.addLayout(preview_row)
        self.editor = QWidget()
        grid = QGridLayout(self.editor)
        grid.setContentsMargins(0, 12, 0, 3)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(12)
        self.controls = {}
        settings = hub.settings.data
        configs = [('kind', 'Tipo de mídia', ['Vídeo', 'Áudio']),
                   ('camera', 'Câmera', settings['cameras']), ('camera_focus', 'Quem aparece', settings['people']),
                   ('original', 'Nome original / sufixo', None),
                   ('audio', 'Fonte do áudio', settings['audio']), ('audio_focus', 'Quem fala', settings['people'])]
        self.field_boxes = {}
        for index, (key, caption, options) in enumerate(configs):
            box = QWidget()
            fields = QVBoxLayout(box)
            fields.setContentsMargins(0, 0, 0, 0)
            fields.setSpacing(5)
            fields.addWidget(label(caption, 'fieldLabel'))
            if options is None:
                control = QLineEdit(item[key])
                control.editingFinished.connect(lambda k=key, w=control: self.change(k, w.text()))
            else:
                control = QComboBox()
                control.addItems(list(dict.fromkeys([*options, item[key]])))
                control.setCurrentText(item[key])
                control.currentTextChanged.connect(lambda value, k=key: self.change(k, value))
            control.setAccessibleName(caption + ' de ' + Path(item['path']).name)
            control.setMinimumWidth(0)
            if isinstance(control, QComboBox):
                control.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
                control.setMinimumContentsLength(8)
            fields.addWidget(control)
            self.controls[key] = control
            self.field_boxes[key] = box
            grid.addWidget(box, index // 3, index % 3)
            grid.setColumnStretch(index % 3, 1)
        layout.addWidget(self.editor)
        self.editor.hide()
        self.sync_assignment()
        self.assignment.currentTextChanged.connect(lambda value: hub.assign(item, value))
        self.refresh()

    def toggle_editor(self, checked):
        self.editor.setVisible(checked)
        self.edit.setText('Concluir' if checked else 'Ajustar')

    def sync_assignment(self):
        current = 'Ignorar' if self.item['ignored'] else f"Take {self.item['take']}" if self.item['take'] else 'Não atribuída'
        self.assignment.blockSignals(True)
        self.assignment.clear()
        self.assignment.addItems(['Não atribuída', *[f'Take {t}' for t in self.hub.state['takes']], 'Ignorar'])
        self.assignment.setCurrentText(current)
        self.assignment.blockSignals(False)

    def change(self, key, value):
        before = dict(self.item)
        self.item[key] = value
        if key == 'kind':
            self.item['audio'] = 'AudioMicrofone' if value == 'Áudio' else 'AudioCamera'
        elif key == 'camera':
            self.item['audio'] = 'AudioCelular' if value == 'CameraCelular' else 'AudioCamera'
        if not self.hub.save():
            self.item.update(before)
        for field, widget in self.controls.items():
            widget.blockSignals(True)
            if isinstance(widget, QComboBox):
                if widget.findText(self.item[field]) < 0:
                    widget.addItem(self.item[field])
                widget.setCurrentText(self.item[field])
            else:
                widget.setText(self.item[field])
            widget.blockSignals(False)
        self.refresh()

    def refresh(self):
        item = self.item
        video = item['kind'] == 'Vídeo'
        self.badge.setText(item['kind'].upper())
        self.summary.setText('  ·  '.join(([item['camera'], item['camera_focus']] if video else ['Áudio separado']) + [item['audio'], item['audio_focus']]))
        for key in ('camera', 'camera_focus'):
            self.field_boxes[key].setVisible(video)
        try:
            self.preview.setText(proposed(item) if item['take'] and not item['ignored'] else 'Fora da renomeação' if item['ignored'] else 'Escolha um take para gerar o nome')
        except ValueError as exc:
            self.preview.setText('Pendente: ' + str(exc))


class TakeSection(QFrame):
    def __init__(self, hub, key, title):
        super().__init__()
        self.key, self.title = key, title
        self.setObjectName('takeSection')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 16)
        layout.setSpacing(12)
        head = QHBoxLayout()
        self.toggle = action(title, self.toggle_content, 'collapse')
        self.toggle.setIcon(QIcon(str(Path(__file__).parent / 'assets' / 'chevron-down.svg')))
        self.toggle.setCheckable(True)
        self.toggle.setChecked(True)
        head.addWidget(self.toggle)
        self.count = label('0 mídias', 'badge')
        head.addWidget(self.count)
        head.addStretch()
        self.remove = None
        if isinstance(key, int):
            self.remove = action('Remover take', lambda: hub.remove_take(key), 'ghost')
            head.addWidget(self.remove)
            head.addWidget(action('+ Selecionar mídias', lambda: hub.select_media(key)))
        layout.addLayout(head)
        self.body = QWidget()
        self.rows = QVBoxLayout(self.body)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.rows.setSpacing(8)
        self.empty = label('Nenhuma mídia neste take. Selecione arquivos ou mova um clipe para cá.')
        self.empty.setWordWrap(True)
        self.rows.addWidget(self.empty)
        layout.addWidget(self.body)

    def toggle_content(self, expanded):
        self.body.setVisible(expanded)
        icon = 'chevron-down.svg' if expanded else 'chevron-right.svg'
        self.toggle.setIcon(QIcon(str(Path(__file__).parent / 'assets' / icon)))


class Organizer(QWidget):
    def __init__(self, hub):
        super().__init__()
        self.hub, self.cards, self.sections = hub, {}, {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 16, 0, 0)
        layout.setSpacing(14)
        hero = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(4)
        titles.addWidget(label('SUAS GRAVAÇÕES', 'eyebrow'))
        titles.addWidget(label('Organize por take', 'hero'))
        titles.addWidget(label('Agrupe os clipes. Ajuste os detalhes. Revise os nomes antes de aplicar.'))
        hero.addLayout(titles, 1)
        hero.addWidget(action('+ Adicionar take', hub.add_take, 'primary'))
        layout.addLayout(hero)
        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText('Buscar arquivo, câmera ou pessoa…')
        self.search.setClearButtonEnabled(True)
        self.search.setAccessibleName('Buscar mídias')
        toolbar.addWidget(self.search, 1)
        self.filter = QComboBox()
        self.filter.addItems(['Todas as mídias', 'Não atribuídas', 'Vídeos', 'Áudios', 'Ignoradas'])
        self.filter.setAccessibleName('Filtrar mídias')
        toolbar.addWidget(self.filter)
        toolbar.addWidget(action('Atualizar', lambda: hub.open_project(str(hub.store.root)), 'ghost'))
        toolbar.addWidget(action('Desfazer nomes', hub.undo, 'ghost'))
        layout.addLayout(toolbar)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.body = QWidget()
        self.rows = QVBoxLayout(self.body)
        self.rows.setContentsMargins(0, 0, 8, 4)
        self.rows.setSpacing(14)
        self.no_results = label('Nenhuma mídia encontrada. Tente outra busca ou filtro.')
        self.rows.addWidget(self.no_results)
        self.rows.addStretch()
        self.scroll.setWidget(self.body)
        layout.addWidget(self.scroll)
        self.search.textChanged.connect(self.apply_filter)
        self.filter.currentTextChanged.connect(self.apply_filter)
        self.sync()

    def sync(self):
        """Move only changed cards; preserve editors, collapse states and scroll."""
        position = self.scroll.verticalScrollBar().value()
        self.setUpdatesEnabled(False)
        try:
            keys = ['unassigned', *self.hub.state['takes'], 'ignored']
            for index, key in enumerate(keys):
                if key not in self.sections:
                    title = 'A classificar' if key == 'unassigned' else 'Ignoradas' if key == 'ignored' else f'Take {key}'
                    self.sections[key] = TakeSection(self.hub, key, title)
                    self.rows.insertWidget(index, self.sections[key])
            for item in self.hub.state['media']:
                card = self.cards.get(item['path'])
                if card is None:
                    card = MediaCard(self.hub, item)
                    self.cards[item['path']] = card
                key = 'ignored' if item['ignored'] else item['take'] or 'unassigned'
                if card.section_key != key:
                    if card.section_key in self.sections:
                        self.sections[card.section_key].rows.removeWidget(card)
                    self.sections[key].rows.addWidget(card)
                    card.section_key = key
                card.sync_assignment()
                card.refresh()
            # Move the surviving cards before deleting their old parent section.
            for key in list(self.sections):
                if key not in keys:
                    section = self.sections.pop(key)
                    self.rows.removeWidget(section)
                    section.deleteLater()
            self.apply_filter()
            for section in self.sections.values():
                section.rows.activate()
                section.layout().activate()
            self.rows.activate()
            self.scroll.verticalScrollBar().setValue(position)
        finally:
            self.setUpdatesEnabled(True)

    def apply_filter(self, *_):
        query = self.search.text().casefold().strip()
        mode = self.filter.currentText()
        visible, totals = {}, {}
        for card in self.cards.values():
            item, key = card.item, card.section_key
            match = query in ' '.join(str(v) for v in item.values()).casefold()
            match = match and (mode == 'Todas as mídias' or
                mode == 'Não atribuídas' and item['take'] is None and not item['ignored'] or
                mode == 'Vídeos' and item['kind'] == 'Vídeo' and not item['ignored'] or
                mode == 'Áudios' and item['kind'] == 'Áudio' and not item['ignored'] or
                mode == 'Ignoradas' and item['ignored'])
            card.setVisible(match)
            totals[key] = totals.get(key, 0) + 1
            visible[key] = visible.get(key, 0) + int(match)
        filtered = bool(query) or mode != 'Todas as mídias'
        self.no_results.setVisible(filtered and not any(visible.values()))
        for key, section in self.sections.items():
            total, count = totals.get(key, 0), visible.get(key, 0)
            section.count.setText(f'{count} de {total}' if filtered else f'{total} mídia' + ('s' if total != 1 else ''))
            section.empty.setVisible(total == 0)
            section.setVisible(count > 0 or isinstance(key, int) and not filtered)

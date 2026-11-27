import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import tempfile
import time
import unittest
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QTableWidget, QMessageBox
from unittest.mock import patch
from midiahub.ui import MainWindow, STYLE
from midiahub.settings import Settings
from midiahub.monitor import OutputMonitor
from midiahub.organizer import MediaCard
from PyQt6.QtCore import QTimer, QUrl
from PyQt6.QtWidgets import QDialog, QPushButton, QSlider, QInputDialog, QTabWidget
from midiahub.prompt_pages import PromptPage

APP = QApplication.instance() or QApplication([])
APP.setStyleSheet(STYLE)


def wait_until(predicate, timeout=12):
    deadline = time.monotonic() + timeout
    while not predicate():
        APP.processEvents()
        if time.monotonic() > deadline:
            raise AssertionError('Timeout waiting for UI')
        time.sleep(0.02)
    APP.processEvents()


class UiTests(unittest.TestCase):
    def test_delete_category_reassigns_prompts_only_after_confirmation_and_save(self):
        from midiahub.configuration import CategoriesEditor
        from PyQt6.QtCore import Qt
        with tempfile.TemporaryDirectory() as folder:
            settings = Settings(Path(folder) / 'settings.json')
            settings.data['sfx_volume'] = 0
            window = MainWindow(settings)
            window.show()
            failures = []
            def edit():
                dialog = APP.activeModalWidget()
                try:
                    categories = dialog.findChild(CategoriesEditor)
                    row = next(i for i in range(categories.table.rowCount()) if categories.table.item(i, 0).data(Qt.ItemDataRole.UserRole) == 'motion')
                    categories.table.setCurrentCell(row, 0)
                    self.assertEqual(categories.prompt_count('motion'), 1)
                    with patch.object(categories, 'confirm_removal', return_value=(False, 'other')):
                        categories.remove.click()
                    self.assertIn('motion', categories.values())
                    with patch.object(categories, 'confirm_removal', return_value=(True, 'other')):
                        categories.remove.click()
                    motion = next(p for p in dialog.findChildren(PromptPage) if p.key == 'Motion')
                    self.assertEqual(motion.category.currentData(), 'other')
                    self.assertNotIn('motion', categories.values())
                    self.assertIn('motion', settings.data['categories'])
                    self.assertEqual(settings.data['template_meta']['Motion']['category'], 'motion')
                    next(b for b in dialog.findChildren(QPushButton) if b.text() == 'Salvar configurações').click()
                except Exception as exc:
                    failures.append(exc)
                    dialog.reject()
            try:
                original = settings.data['templates']['Motion']
                QTimer.singleShot(0, edit)
                window.configure('categories')
                self.assertFalse(failures, str(failures))
                loaded = Settings(settings.path).data
                self.assertNotIn('motion', loaded['categories'])
                self.assertEqual(loaded['template_meta']['Motion']['category'], 'other')
                self.assertEqual(loaded['templates']['Motion'], original)
            finally:
                window.quitting = True
                window.close()

    def test_category_confirmation_and_last_category_guard(self):
        from midiahub.configuration import CategoriesEditor
        from PyQt6.QtWidgets import QComboBox
        editor = CategoriesEditor({'a': 'Primeira', 'b': 'Segunda'})
        editor.show()
        failures = []
        def confirm():
            dialog = APP.activeModalWidget()
            try:
                choices = dialog.findChild(QComboBox)
                self.assertEqual(choices.count(), 1)
                self.assertEqual(choices.currentData(), 'b')
                next(b for b in dialog.findChildren(QPushButton) if b.text() == 'Excluir categoria').click()
            except Exception as exc:
                failures.append(exc)
                dialog.reject()
        try:
            editor.table.setCurrentCell(0, 0)
            editor.prompt_count = lambda key: 2
            QTimer.singleShot(0, confirm)
            editor.remove.click()
            self.assertFalse(failures, str(failures))
            self.assertEqual(editor.values(), {'b': 'Segunda'})
            self.assertFalse(editor.remove.isEnabled())
            editor.remove_selected()
            self.assertEqual(editor.values(), {'b': 'Segunda'})
        finally:
            editor.close()

    def test_prompt_categories_variables_and_order_persist(self):
        from midiahub.configuration import VariablesEditor, CategoriesEditor
        with tempfile.TemporaryDirectory() as folder:
            settings = Settings(Path(folder) / 'settings.json')
            settings.data['sfx_volume'] = 0
            window = MainWindow(settings)
            window.show()
            failures = []
            def edit():
                dialog = APP.activeModalWidget()
                try:
                    sections = dialog.findChild(QTabWidget, 'settingsSections')
                    self.assertEqual(sections.currentWidget().property('sectionKey'), 'prompts')
                    prompts = dialog.findChild(QTabWidget, 'promptTabs')
                    motion = next(p for p in dialog.findChildren(PromptPage) if p.key == 'Motion')
                    prompts.tabBar().moveTab(prompts.indexOf(motion), 0)
                    variables = dialog.findChild(VariablesEditor)
                    variables.add_row('assets_teste', folder)
                    categories = dialog.findChild(CategoriesEditor)
                    categories.add_row('extra', 'Elementos visuais')
                    motion.category.setCurrentIndex(motion.category.findData('extra'))
                    categories.table.item(categories.table.rowCount() - 1, 0).setText('Elementos e motion')
                    self.assertEqual(motion.category.currentText(), 'Elementos e motion')
                    motion.variables.setCurrentIndex(motion.variables.findData('assets_teste'))
                    motion.text.clear()
                    motion.insert_variable()
                    self.assertEqual(motion.text.toPlainText(), '{assets_teste}')
                    sections.tabBar().moveTab(sections.indexOf(variables), 0)
                    next(b for b in dialog.findChildren(QPushButton) if b.text() == 'Salvar configurações').click()
                except Exception as exc:
                    failures.append(exc)
                    dialog.reject()
            try:
                QTimer.singleShot(0, edit)
                window.configure('prompts')
                self.assertFalse(failures, str(failures))
                loaded = Settings(settings.path).data
                self.assertEqual(next(iter(loaded['templates'])), 'Motion')
                self.assertEqual(loaded['variables']['assets_teste'], folder)
                self.assertEqual(loaded['template_meta']['Motion']['category'], 'extra')
                self.assertEqual(loaded['categories']['extra'], 'Elementos e motion')
                self.assertEqual(loaded['settings_tab_order'][0], 'variables')
            finally:
                window.quitting = True
                window.close()

    def test_main_tab_reordering_keeps_navigation_and_survives_render(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / '26-11-25_Ads'
            (root / 'Midia').mkdir(parents=True)
            window = MainWindow(Settings(Path(folder) / 'settings.json'))
            window.show()
            try:
                window.open_project(str(root))
                wait_until(lambda: not window.busy)
                window.tabs.tabBar().moveTab(1, 0)
                self.assertEqual(window.tabs.currentWidget().property('pageKey'), 'organize')
                next(b for b in window.findChildren(QPushButton) if b.text().startswith('Ir para os prompts')).click()
                self.assertEqual(window.tabs.currentWidget().property('pageKey'), 'prompts')
                window.render()
                self.assertEqual(window.tabs.currentWidget().property('pageKey'), 'prompts')
                self.assertEqual(window.tabs.widget(0).property('pageKey'), 'prompts')
                self.assertEqual(Settings(window.settings.path).data['main_tab_order'], ['prompts', 'organize'])
            finally:
                window.quitting = True
                window.close()

    def test_two_tabs_and_direct_video_selection_without_monitor(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / '26-11-25_Ads'
            (root / 'Midia').mkdir(parents=True)
            settings = Settings(Path(folder) / 'settings.json')
            settings.data['sfx_volume'] = 0
            window = MainWindow(settings)
            window.show()
            try:
                window.open_project(str(root))
                wait_until(lambda: not window.busy)
                self.assertEqual(window.tabs.count(), 2)
                self.assertFalse(hasattr(window, 'monitor'))
                buttons = [b.text() for b in window.tabs.widget(1).findChildren(QPushButton)]
                self.assertEqual(sum('Preparar prompt para edição' in t for t in buttons), 2)
                self.assertTrue(any('Selecionar vídeo para Motion' in t for t in buttons))
                self.assertTrue(any('Selecionar vídeo para Cortes' in t for t in buttons))
                with patch('midiahub.ui.QFileDialog.getOpenFileNames', return_value=([], '')) as picker:
                    window.export_dialog('Motion')
                    picker.assert_called_once()
                # The error dialog never calls the Windows warning message box.
                def accept_error():
                    for dialog in window.findChildren(QDialog):
                        if dialog.isVisible():
                            dialog.accept()
                with patch.object(QMessageBox, 'warning') as native, patch.object(window.sounds, 'play') as sound:
                    QTimer.singleShot(0, accept_error)
                    window.error('Erro proposital de teste')
                    native.assert_not_called()
                    self.assertEqual([call.args[0] for call in sound.call_args_list], ['error'])
            finally:
                window.quitting = True
                window.close()

    def test_prompt_delete_confirmation_and_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            settings = Settings(Path(folder) / 'settings.json')
            settings.data['sfx_volume'] = 0
            settings.data['templates']['custom_delete'] = '/test'
            settings.data['template_meta']['custom_delete'] = dict(name='Teste', mode='export', destination='Teste')
            window = MainWindow(settings)
            window.show()
            failures = []
            def edit():
                dialog = next(d for d in window.findChildren(QDialog) if d.isVisible())
                try:
                    for key in ('custom_delete', 'Motion'):
                        page = next(p for p in dialog.findChildren(PromptPage) if p.key == key)
                        remove = next(b for b in page.findChildren(QPushButton) if b.text() == 'Excluir página de prompt')
                        with patch.object(window, 'confirm_prompt_delete', return_value=False):
                            remove.click()
                        self.assertIn(page, dialog.findChildren(PromptPage))
                        with patch.object(window, 'confirm_prompt_delete', return_value=True):
                            remove.click()
                        self.assertNotIn(page, dialog.findChildren(PromptPage))
                    next(b for b in dialog.findChildren(QPushButton) if b.text() == 'Salvar configurações').click()
                except Exception as exc:
                    failures.append(exc)
                    dialog.reject()
            try:
                QTimer.singleShot(0, edit)
                window.configure()
                self.assertFalse(failures, str(failures))
                loaded = Settings(settings.path)
                for key in ('custom_delete', 'Motion'):
                    self.assertNotIn(key, loaded.data['templates'])
                    self.assertNotIn(key, loaded.data['template_meta'])
            finally:
                window.quitting = True
                window.close()

    def test_sound_fires_before_modal_button_handler(self):
        with tempfile.TemporaryDirectory() as folder:
            window = MainWindow(Settings(Path(folder) / 'settings.json'))
            window.show()
            dialog = QDialog(window)
            from PyQt6.QtWidgets import QVBoxLayout
            layout = QVBoxLayout(dialog)
            control = QPushButton('Selecionar vídeo para Motion')
            layout.addWidget(control)
            order = []
            control.clicked.connect(lambda: order.append('handler'))
            dialog.show()
            APP.processEvents()
            try:
                with patch.object(window.sounds, 'play', side_effect=lambda kind: order.append(kind)):
                    control.click()
                self.assertEqual(order, ['click', 'handler'])
            finally:
                dialog.close()
                window.quitting = True
                window.close()

    def test_remove_take_close_project_and_remove_recent(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / '26-11-25_Ads'
            (root / 'Midia').mkdir(parents=True)
            media = root / 'Midia/Take1_AudioMicrofone-Geral_record.wav'
            media.write_bytes(b'preserve')
            settings = Settings(Path(folder) / 'settings.json')
            settings.data['sfx_volume'] = 0
            window = MainWindow(settings)
            window.show()
            try:
                window.open_project(str(root))
                wait_until(lambda: not window.busy)
                card = next(iter(window.organizer.cards.values()))
                with patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.No):
                    window.remove_take(1)
                self.assertIn(1, window.state['takes'])
                with patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes):
                    window.remove_take(1)
                APP.processEvents()
                self.assertEqual(card.section_key, 'unassigned')
                self.assertNotIn(1, window.organizer.sections)
                self.assertEqual(media.read_bytes(), b'preserve')
                window.close_project()
                self.assertIsNone(window.store)
                from midiahub.storage import ProjectStore
                store = ProjectStore(root)  # the project lock was released
                store.close()
                window.remove_recent(str(root))
                self.assertEqual(Settings(settings.path).data['recent'], [])
                self.assertTrue(media.exists())
            finally:
                window.quitting = True
                window.close()

    def test_configure_prompt_pages_and_volume(self):
        with tempfile.TemporaryDirectory() as folder:
            settings = Settings(Path(folder) / 'settings.json')
            settings.data['sfx_volume'] = 0
            window = MainWindow(settings)
            window.show()
            errors = []
            def edit_dialog():
                dialog = window.findChildren(QDialog)[-1]
                try:
                    pages = dialog.findChildren(PromptPage)
                    motion = next(p for p in pages if p.key == 'Motion')
                    original = motion.text.toPlainText()
                    motion.name.setText('Motion personalizado')
                    add = next(b for b in dialog.findChildren(QPushButton) if b.text() == '+ Adicionar página de prompt')
                    with patch.object(QInputDialog, 'getText', return_value=('Legendas', True)):
                        add.click()
                    page = next(p for p in dialog.findChildren(PromptPage) if p.key.startswith('custom_'))
                    page.text.setPlainText('/legendas\n{arquivos_selecionados}\n{pasta_saida}')
                    dialog.findChild(QSlider).setValue(0)
                    next(b for b in dialog.findChildren(QPushButton) if b.text() == 'Salvar configurações').click()
                    self.assertEqual(settings.data['templates']['Motion'], original)
                except Exception as exc:
                    errors.append(exc)
                    dialog.reject()
            try:
                QTimer.singleShot(0, edit_dialog)
                window.configure()
                self.assertFalse(errors, str(errors))
                loaded = Settings(settings.path)
                self.assertEqual(loaded.data['template_meta']['Motion']['name'], 'Motion personalizado')
                key = next(k for k in loaded.data['templates'] if k.startswith('custom_'))
                self.assertEqual(loaded.data['template_meta'][key]['name'], 'Legendas')
                choice = window.template_choices('export', key)
                self.assertEqual(choice.currentText(), 'Legendas')
                self.assertEqual(choice.currentData(), key)
                self.assertEqual(loaded.data['sfx_volume'], 0)
                with patch.object(window.sounds, 'send') as play:
                    window.sounds.play('click')
                    play.assert_not_called()
            finally:
                window.quitting = True
                window.close()

    def test_settings_preview_save_and_dialog_open_do_not_double_sound(self):
        with tempfile.TemporaryDirectory() as folder:
            window = MainWindow(Settings(Path(folder) / 'settings.json'))
            window.show()
            APP.processEvents()
            errors = []
            def inspect_dialog():
                try:
                    dialog = APP.activeModalWidget()
                    APP.processEvents()
                    preview = next(b for b in dialog.findChildren(QPushButton) if b.text() == 'Ouvir')
                    save = next(b for b in dialog.findChildren(QPushButton) if b.text().startswith('Salvar configura'))
                    self.assertEqual(play.call_count, 0)
                    preview.click()
                    self.assertEqual([call.args[0] for call in play.call_args_list], ['select'])
                    play.reset_mock()
                    save.click()
                    self.assertEqual([call.args[0] for call in play.call_args_list], ['success'])
                except Exception as exc:
                    errors.append(exc)
                    APP.activeModalWidget().reject()
            try:
                with patch.object(window.sounds, 'play') as play:
                    QTimer.singleShot(0, inspect_dialog)
                    window.configure()
                self.assertFalse(errors, str(errors))
            finally:
                window.quitting = True
                window.close()

    def test_transfer_preserves_widgets_scroll_and_editor(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / '26-11-25_Ads'
            (root / 'Midia').mkdir(parents=True)
            for number in range(12):
                (root / 'Midia' / f'Take1_AudioMicrofone-Geral_audio{number}.wav').write_bytes(b'audio')
            (root / 'Midia/Take2_AudioMicrofone-Geral_other.wav').write_bytes(b'other')
            window = MainWindow(Settings(Path(folder) / 'settings.json'))
            window.show()
            try:
                window.open_project(str(root))
                wait_until(lambda: not window.busy)
                view, central, tabs = window.organizer, window.centralWidget(), window.tabs
                item = window.state['media'][0]
                card = view.cards[item['path']]
                card.edit.click()
                view.sections[2].toggle.click()
                APP.processEvents()
                view.scroll.verticalScrollBar().setValue(120)
                position = view.scroll.verticalScrollBar().value()
                card.assignment.setCurrentText('Take 2')
                APP.processEvents()
                self.assertIs(window.centralWidget(), central)
                self.assertIs(window.tabs, tabs)
                self.assertIs(window.organizer, view)
                self.assertIs(view.cards[item['path']], card)
                self.assertEqual(card.section_key, 2)
                self.assertEqual(view.scroll.verticalScrollBar().value(), position)
                self.assertTrue(card.edit.isChecked())
                self.assertFalse(view.sections[2].toggle.isChecked())
                self.assertIn('Take2_', card.preview.full_text)
                self.assertTrue((root / item['path']).exists())
                # Saved classification, not just a visual move.
                import json
                saved = json.loads(window.store.path.read_text(encoding='utf-8'))
                self.assertEqual(saved['media'][0]['take'], 2)
                card.assignment.setCurrentText('Ignorar')
                APP.processEvents()
                self.assertEqual(card.section_key, 'ignored')
                card.assignment.setCurrentText('Não atribuída')
                APP.processEvents()
                self.assertEqual(card.section_key, 'unassigned')
                view.search.setText('no-such-clip')
                self.assertTrue(view.no_results.isVisible())
                view.search.clear()
                view.filter.setCurrentText('Não atribuídas')
                self.assertTrue(card.isVisible())
                # Editing stays inline and preserves metadata independence.
                card.controls['audio_focus'].setCurrentText('Rodrigo')
                self.assertEqual(item['audio_focus'], 'Rodrigo')
                self.assertTrue(card.field_boxes['camera'].isHidden())
                window.tabs.setCurrentIndex(1)
                window.add_take()
                self.assertIs(window.tabs, tabs)
                self.assertEqual(window.tabs.currentIndex(), 1)
            finally:
                window.quitting = True
                window.close()

    def test_project_classification_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / '26-11-25_Ads'
            (root / 'Midia').mkdir(parents=True)
            (root / 'Midia/MVI_2911.MP4').write_bytes(b'demo')
            (root / 'Midia/Take2_AudioMicrofone-Rodrigo_Nova Gravação.m4a').write_bytes(b'audio')
            settings = Settings(Path(folder) / 'settings.json')
            window = MainWindow(settings)
            window.show()
            with patch.object(QMessageBox, 'warning') as warning:
                window.open_project(str(root))
                wait_until(lambda: not window.busy)
                self.assertFalse(warning.called, str(warning.call_args))
                self.assertEqual(window.state['profile'], 'Anúncios')
                self.assertEqual(window.state['takes'], [1, 2])
                item = next(m for m in window.state['media'] if m['take'] is None)
                central = window.centralWidget()
                window.assign(item, 'Take 1')
                APP.processEvents()
                self.assertIs(window.centralWidget(), central, 'Transferir um clipe não deve recriar a janela')
                self.assertTrue(window.findChildren(MediaCard))
                window.open_project(str(root))
                wait_until(lambda: not window.busy)
                self.assertEqual(sum(m['take'] == 1 for m in window.state['media']), 1)
                self.assertTrue((root / 'Midia/MVI_2911.MP4').exists())
            window.quitting = True
            window.close()

    def test_monitor_deduplication_and_no_exports_watch(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            output = root / 'CorteAuto/run'
            output.mkdir(parents=True)
            (root / 'Exports').mkdir()
            monitor = OutputMonitor()
            found = []
            monitor.detected.connect(lambda run, path: found.append((run, path)))
            monitor.start([dict(id='test', status='Aguardando ação no Claude', output='CorteAuto/run', results=[])], root)
            try:
                (root / 'Exports/render.mp4').write_bytes(b'export')
                (output / 'timeline.xml').write_text('<candidate/>')
                wait_until(lambda: len(found) == 1)
                self.assertTrue(found[0][1].endswith('timeline.xml'))
                (output / 'timeline.xml').write_text('<updated/>')
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    APP.processEvents()
                    time.sleep(.05)
                self.assertEqual(len(found), 1)
            finally:
                monitor.stop()


if __name__ == '__main__':
    unittest.main()

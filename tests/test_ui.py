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
                with patch.object(window.sounds.player, 'play') as play:
                    window.sounds.play('click')
                    play.assert_not_called()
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
                window.tabs.setCurrentIndex(2)
                window.add_take()
                self.assertIs(window.tabs, tabs)
                self.assertEqual(window.tabs.currentIndex(), 2)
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

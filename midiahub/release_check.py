"""Packaged smoke check using temporary data, never the user's settings/projects."""
import json
import os
import tempfile
import time
import traceback
from pathlib import Path


def verify(report_path):
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    from PyQt6.QtWidgets import QApplication, QDialog, QTabWidget
    from PyQt6.QtCore import QTimer, QProcess
    from PyQt6.QtGui import QFontDatabase
    from .ui import MainWindow, STYLE
    from .settings import Settings
    from . import __version__
    report = Path(report_path).resolve()
    app = QApplication([])
    font_path = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts/segoeui.ttf'
    if font_path.exists():
        QFontDatabase.addApplicationFont(str(font_path))
    app.setStyle('Fusion')
    app.setStyleSheet(STYLE)
    window = None
    try:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / '26-11-27_Test'
            (root / 'Midia').mkdir(parents=True)
            settings = Settings(Path(folder) / 'settings.json')
            settings.data['sfx_volume'] = 0
            window = MainWindow(settings)
            window.show()
            window.open_project(str(root))
            deadline = time.monotonic() + 20
            while (window.busy or not window.sounds.audio_ready) and time.monotonic() < deadline:
                app.processEvents()
                time.sleep(.01)
            assert not window.busy, 'Project opening timed out'
            assert window.sounds.audio_ready, window.sounds.audio_error or 'Audio worker did not start'
            assert not window.sounds.audio_error, window.sounds.audio_error
            assert window.tabs.count() == 2
            assert not window.windowIcon().isNull()
            assert len(list((Path(__file__).parent / 'assets/sfx').glob('*.wav'))) == 7
            captured = []
            def inspect():
                dialog = app.activeModalWidget()
                if isinstance(dialog, QDialog):
                    tabs = dialog.findChild(QTabWidget, 'settingsSections')
                    captured.append(tabs is not None and tabs.count() == 4)
                    dialog.grab().save(str(report.with_suffix('.png')))
                    dialog.reject()
            QTimer.singleShot(100, inspect)
            window.configure('prompts')
            assert captured == [True]
            window.quitting = True
            window.close()
            assert window.sounds.worker.state() == QProcess.ProcessState.NotRunning
            report.write_text(json.dumps({'ok': True, 'version': __version__, 'audio': 'ready and stopped', 'tabs': 2, 'settings_sections': 4, 'sfx': 7}, indent=2), encoding='utf-8')
        return 0
    except Exception:
        report.write_text(json.dumps({'ok': False, 'error': traceback.format_exc()}, indent=2), encoding='utf-8')
        if window is not None:
            window.quitting = True
            window.close()
        return 1

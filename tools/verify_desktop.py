"""Synthetic Windows desktop smoke test, screenshot and resource sample."""
import ctypes
import json
import os
import sys
import tempfile
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFontDatabase
from midiahub.ui import MainWindow, STYLE
from midiahub.settings import Settings


class Memory(ctypes.Structure):
    _fields_ = [('cb', ctypes.c_ulong), ('faults', ctypes.c_ulong),
                *[(name, ctypes.c_size_t) for name in ('peak_working', 'working', 'peak_paged', 'paged', 'peak_nonpaged', 'nonpaged', 'pagefile', 'peak_pagefile')]]


def memory_mb():
    if os.name != 'nt':
        return None
    result = Memory()
    result.cb = ctypes.sizeof(result)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(Memory), ctypes.c_ulong]
    if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(result), result.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return round(result.working / 1024**2, 2)


def main():
    app = QApplication([])
    if os.name == 'nt':
        QFontDatabase.addApplicationFont('C:/Windows/Fonts/segoeui.ttf')
    app.setStyle('Fusion')
    app.setStyleSheet(STYLE)
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder) / '26-11-25_Ads'
        (root / 'Midia').mkdir(parents=True)
        for name in ('Take1_CameraCanonEosR3-Rodrigo_AudioCamera-Geral_MVI_2911.MP4',
                     'Take1_AudioMicrofone-Rodrigo_Nova Gravação 543.m4a',
                     'Take2_CameraCelular-Geral_AudioCelular-Geral_IMG_0891.MOV', 'MVI_2914.MP4'):
            (root / 'Midia' / name).write_bytes(b'synthetic-test-only')
        window = MainWindow(Settings(Path(folder) / 'settings.json'))
        window.show()
        wall, cpu = time.monotonic(), time.process_time()
        window.open_project(str(root))
        while window.busy:
            app.processEvents()
            time.sleep(.01)
        app.processEvents()
        load_seconds = time.monotonic() - wall
        load_cpu = time.process_time() - cpu
        output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.gettempdir()) / 'midiahub-preview.png'
        window.grab().save(str(output))
        if '--views' in sys.argv:
            from PyQt6.QtCore import QTimer
            from PyQt6.QtWidgets import QDialog, QTabWidget
            def capture_config():
                dialog = window.findChildren(QDialog)[-1]
                dialog.grab().save(str(output.with_stem(output.stem + '-config')))
                sections = dialog.findChild(QTabWidget, 'settingsSections')
                for i in range(sections.count()):
                    sections.setCurrentIndex(i)
                    app.processEvents()
                    key = sections.widget(i).property('sectionKey')
                    dialog.grab().save(str(output.with_stem(output.stem + '-settings-' + key)))
                dialog.reject()
            QTimer.singleShot(100, capture_config)
            window.configure()
            for index, name in [(1, 'prompts')]:
                window.tabs.setCurrentIndex(index)
                app.processEvents()
                window.grab().save(str(output.with_stem(output.stem + '-' + name)))
            window.tabs.setCurrentIndex(0)
            window.resize(1050, 780)
            video = next(card for card in window.organizer.cards.values() if card.item['kind'] == 'Vídeo')
            video.edit.click()
            app.processEvents()
            window.grab().save(str(output.with_stem(output.stem + '-compact')))
        start, cpu = time.monotonic(), time.process_time()
        while time.monotonic() - start < 10:
            app.processEvents()
            time.sleep(.05)
        elapsed = time.monotonic() - start
        report = dict(platform=sys.platform, python=sys.version.split()[0], media_count=4,
                      idle_seconds=round(elapsed, 2), idle_cpu_percent_one_core=round((time.process_time() - cpu) / elapsed * 100, 3),
                      working_set_mb=memory_mb(), project_open_seconds=round(load_seconds, 3),
                      project_open_cpu_seconds=round(load_cpu, 3), screenshot=str(output))
        print(json.dumps(report, indent=2))
        window.quitting = True
        window.close()


if __name__ == '__main__':
    main()

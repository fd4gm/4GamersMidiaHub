"""Local, bounded UI audio playback. No network or media processing."""
import time
from pathlib import Path
from PyQt6.QtCore import QObject, QEvent, QUrl, Qt
from PyQt6.QtWidgets import QApplication, QAbstractButton, QComboBox, QSlider, QTabBar, QDialog, QWidget
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer

FILES = {'click': 'target_select.wav', 'select': 'Cute_sfx_short_select.mp3',
         'open': 'menu-fx-03-ascending.wav', 'remove': '662343__fmaudio__interface-erase-7.wav',
         'success': 'elegant-double-chime.wav', 'error': 'robo-nope-16bit-flac.flac',
         'notify': 'pickup-notification-videogame-ui-sound.mp3'}


class UiSounds(QObject):
    def __init__(self, window, volume):
        super().__init__(window)
        self.window = window
        self.folder = Path(__file__).resolve().parents[1] / 'sfx'
        self.output = QAudioOutput(self)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.output)
        self.last = 0.0
        self.set_volume(volume)
        QApplication.instance().installEventFilter(self)

    def set_volume(self, value):
        self.volume = max(0, min(100, int(value)))
        self.output.setVolume(self.volume / 100)
        if not self.volume:
            self.player.stop()

    def play(self, kind='click'):
        now = time.monotonic()
        if not self.volume or (kind in ('click', 'select', 'open') and now - self.last < .12):
            return
        path = self.folder / FILES.get(kind, FILES['click'])
        if not path.is_file():
            return
        self.last = now
        self.player.stop()
        self.player.setSource(QUrl.fromLocalFile(str(path)))
        self.player.play()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Show and isinstance(obj, QWidget) and (obj is self.window or self.window.isAncestorOf(obj)):
            if not obj.property('hubSoundConnected'):
                if isinstance(obj, QAbstractButton):
                    obj.clicked.connect(lambda: self.play('click'))
                elif isinstance(obj, QComboBox):
                    obj.activated.connect(lambda: self.play('select'))
                elif isinstance(obj, QSlider):
                    obj.sliderReleased.connect(lambda: self.play('select'))
                elif isinstance(obj, QTabBar):
                    obj.tabBarClicked.connect(lambda: self.play('select'))
                elif isinstance(obj, QDialog):
                    self.play('open')
                obj.setProperty('hubSoundConnected', True)
        elif event.type() == QEvent.Type.KeyRelease and isinstance(obj, (QSlider, QTabBar)) and self.window.isAncestorOf(obj):
            if event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down):
                self.play('select')
        return False

    def close(self):
        QApplication.instance().removeEventFilter(self)
        self.player.stop()

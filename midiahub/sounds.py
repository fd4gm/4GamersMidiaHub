"""UI sound routing; an isolated SDL service owns decoding and playback."""
import json
import sys
from pathlib import Path
from PyQt6.QtCore import QObject, QEvent, QProcess, Qt
from PyQt6.QtWidgets import QApplication, QAbstractButton, QComboBox, QSlider, QTabBar, QWidget

FILES = {'click': 'target_select.wav', 'select': 'Cute_sfx_short_select.mp3',
         'open': 'menu-fx-03-ascending.wav', 'remove': '662343__fmaudio__interface-erase-7.wav',
         'success': 'elegant-double-chime.wav', 'error': 'robo-nope-16bit-flac.flac',
         'notify': 'pickup-notification-videogame-ui-sound.mp3'}

class UiSounds(QObject):
    def __init__(self, window, volume):
        super().__init__(window)
        self.window = window
        self.audio_error = ''
        self.audio_ready = False
        self.volume = 0
        self.worker = QProcess(self)
        self.worker.setWorkingDirectory(str(Path(__file__).resolve().parents[1]))
        self.worker.readyReadStandardOutput.connect(self.read_status)
        self.worker.errorOccurred.connect(lambda _: setattr(self, 'audio_error', self.worker.errorString()))
        if getattr(sys, 'frozen', False):
            self.worker.start(str(Path(sys.executable).with_name('4GamersMidiaHub-Audio.exe')), [])
        else:
            self.worker.start(sys.executable, ['-m', 'midiahub.audio_worker'])
        self.set_volume(volume)
        QApplication.instance().installEventFilter(self)

    def read_status(self):
        while self.worker.canReadLine():
            try:
                response = json.loads(bytes(self.worker.readLine()))
                if response.get('ready'):
                    self.audio_error = ''
                    self.audio_ready = True
                if 'error' in response:
                    self.audio_error = response['error']
            except ValueError:
                pass

    def send(self, action, **values):
        if self.worker.state() != QProcess.ProcessState.NotRunning:
            self.worker.write((json.dumps(dict(action=action, **values)) + '\n').encode())
            # Flush the tiny command before a modal dialog or synchronous save.
            # All playback and channel completion occur in the separate process.
            if self.worker.bytesToWrite():
                self.worker.waitForBytesWritten(20)

    def set_volume(self, value):
        self.volume = max(0, min(100, int(value)))
        self.send('volume', value=self.volume)

    def play(self, kind='click'):
        if self.volume:
            self.send('play', kind=kind if kind in FILES else 'click')

    def button_sound(self, button):
        kind = button.property('hubSound')
        if kind != 'none':
            self.play(kind or 'click')

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Show and isinstance(obj, QWidget) and self.owns(obj):
            if not obj.property('hubSoundConnected'):
                if isinstance(obj, QAbstractButton):
                    obj.pressed.connect(lambda obj=obj: self.button_sound(obj))
                elif isinstance(obj, QComboBox):
                    obj.activated.connect(lambda: self.play('select'))
                elif isinstance(obj, QSlider):
                    obj.sliderReleased.connect(lambda: self.play('select'))
                elif isinstance(obj, QTabBar):
                    obj.tabBarClicked.connect(lambda: self.play('select'))
                obj.setProperty('hubSoundConnected', True)
        elif event.type() == QEvent.Type.KeyRelease and isinstance(obj, (QSlider, QTabBar)) and self.owns(obj):
            if event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down):
                self.play('select')
        return False

    def owns(self, obj):
        while obj is not None:
            if obj is self.window:
                return True
            obj = obj.parent()
        return False

    def close(self):
        QApplication.instance().removeEventFilter(self)
        self.send('quit')
        self.worker.closeWriteChannel()
        if not self.worker.waitForFinished(1000):
            self.worker.kill()
            self.worker.waitForFinished(1000)

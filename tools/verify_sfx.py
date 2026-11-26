"""Check that Qt can read every local SFX format without playing audio."""
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import QCoreApplication, QUrl
from PyQt6.QtMultimedia import QAudioDecoder
from midiahub.sounds import FILES

app = QCoreApplication([])
for filename in FILES.values():
    decoder = QAudioDecoder()
    result = {'bytes': 0, 'finished': False}
    def consume():
        result['bytes'] += decoder.read().byteCount()
    def finished():
        result['finished'] = True
    decoder.bufferReady.connect(consume)
    decoder.finished.connect(finished)
    decoder.setSource(QUrl.fromLocalFile(str(Path(__file__).resolve().parents[1] / 'sfx' / filename)))
    decoder.start()
    deadline = time.monotonic() + 8
    while not result['finished'] and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(.01)
    decoder.stop()
    if not result['finished'] or not result['bytes']:
        raise RuntimeError(f'Falha de decodificação: {filename}: {decoder.errorString()}')
    print(f'OK {filename}: {result["bytes"]} bytes PCM')

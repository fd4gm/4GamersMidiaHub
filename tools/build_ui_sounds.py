"""Build playback WAVs with headroom, short diffuse ambience and smooth tails.

Original downloads are never modified. Run only when changing source SFX.
"""
import array
import math
import sys
import time
import wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import QCoreApplication, QUrl
from PyQt6.QtMultimedia import QAudioDecoder, QAudioFormat
from midiahub.sounds import FILES


def decode(path, app):
    decoder = QAudioDecoder()
    chunks, formats, done = [], [], []
    def receive():
        buffer = decoder.read()
        chunks.append(buffer.constData().asstring(buffer.byteCount()))
        formats.append(buffer.format())
    decoder.bufferReady.connect(receive)
    decoder.finished.connect(lambda: done.append(True))
    decoder.setSource(QUrl.fromLocalFile(str(path)))
    decoder.start()
    deadline = time.monotonic() + 10
    while not done and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(.005)
    decoder.stop()
    if not done or not chunks:
        raise RuntimeError(f'{path}: {decoder.errorString()}')
    fmt = formats[0]
    code, scale, offset = {
        QAudioFormat.SampleFormat.Float: ('f', 1, 0),
        QAudioFormat.SampleFormat.Int16: ('h', 32768, 0),
        QAudioFormat.SampleFormat.Int32: ('i', 2147483648, 0),
        QAudioFormat.SampleFormat.UInt8: ('B', 128, 128),
    }[fmt.sampleFormat()]
    data = array.array(code)
    data.frombytes(b''.join(chunks))
    frames = len(data) // fmt.channelCount()
    mono = [sum((data[i * fmt.channelCount() + c] - offset) / scale for c in range(fmt.channelCount())) / fmt.channelCount() for i in range(frames)]
    count = int(frames * 44100 / fmt.sampleRate())
    samples = []
    for i in range(count):
        at = i * fmt.sampleRate() / 44100
        base = min(int(at), frames - 1)
        frac = at - base
        samples.append(mono[base] * (1 - frac) + mono[min(base + 1, frames - 1)] * frac)
    return samples


def finish(samples):
    # Discard source padding before adding the room tail; padding must not keep
    # an inaudible voice alive for seconds after a short UI gesture.
    last = next((i for i in range(len(samples)-1, -1, -1) if abs(samples[i]) > .0005), len(samples)-1)
    samples = samples[:min(len(samples), last + 442)]
    # Four damped feedback combs blend into a quiet short room, not distinct echoes.
    # Smooth the source boundary itself, before the reverb tail starts.
    dry = [value * min(1, i / 132, max(0, len(samples) - 1 - i) / 352)
           for i, value in enumerate(samples)] + [0.0] * int(.32 * 44100)
    wet = [0.0] * len(dry)
    for milliseconds in (23.7, 29.3, 34.9, 41.1):
        size = int(milliseconds * 44.1)
        ring = [0.0] * size
        low = 0.0
        for i, sample in enumerate(dry):
            at = i % size
            low = .6 * low + .4 * ring[at]
            wet[i] += low / 4
            ring[at] = sample + low * .48
    mixed = [sample + .20 * room for sample, room in zip(dry, wet)]
    gain = min(1.0, .55 / max(max(abs(v) for v in mixed), .0001))
    fade_in, fade_out = 132, 2205
    result = array.array('h')
    for i, sample in enumerate(mixed):
        envelope = min(1, i / fade_in, (len(mixed) - 1 - i) / fade_out)
        result.append(round(sample * gain * max(0, envelope) * 32767))
    return result


if __name__ == '__main__':
    app = QCoreApplication([])
    root = Path(__file__).resolve().parents[1]
    output = root / 'midiahub/assets/sfx'
    output.mkdir(parents=True, exist_ok=True)
    for key, name in FILES.items():
        data = finish(decode(root / 'sfx' / name, app))
        with wave.open(str(output / (key + '.wav')), 'wb') as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(44100)
            stream.writeframes(data.tobytes())
        print(f'{key}: {len(data)/44100:.2f}s, peak {max(abs(v) for v in data)/32768:.3f}')

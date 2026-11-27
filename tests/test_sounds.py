import array
import unittest
import wave
from pathlib import Path
from midiahub.sounds import FILES


class SoundTests(unittest.TestCase):
    def test_prepared_audio_has_headroom_and_smooth_ends(self):
        for key in FILES:
            with self.subTest(sound=key):
                path = Path(__file__).resolve().parents[1] / 'midiahub/assets/sfx' / (key + '.wav')
                with wave.open(str(path), 'rb') as source:
                    self.assertEqual((source.getnchannels(), source.getsampwidth()), (1, 2))
                    # SDL accepts the user's replacement assets at either rate.
                    self.assertIn(source.getframerate(), (44100, 48000))
                    data = array.array('h', source.readframes(source.getnframes()))
                self.assertLessEqual(abs(data[0]), 32)
                self.assertLessEqual(abs(data[-1]), 32)
                self.assertLessEqual(max(abs(value) for value in data), round(.65 * 32768))

    def test_native_playback_finishes_while_python_and_qt_are_busy(self):
        # Dummy SDL output exercises the native mixer without emitting test sounds.
        import subprocess, sys
        code = """
import json, os, subprocess, sys, time
from pathlib import Path
child = subprocess.Popen([sys.executable, '-m', 'midiahub.audio_worker'],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    text=True, env=dict(os.environ, SDL_AUDIODRIVER='dummy'))
def send(action, **values):
    child.stdin.write(json.dumps(dict(action=action, **values)) + chr(10))
    child.stdin.flush()
try:
    assert json.loads(child.stdout.readline()).get('ready')
    send('volume', value=35)
    for _ in range(12):
        send('play', kind='click')
    send('status')
    assert json.loads(child.stdout.readline())['busy'] == 12
    previous = sys.getswitchinterval()
    sys.setswitchinterval(2)
    try:
        deadline = time.monotonic() + 1.2
        while time.monotonic() < deadline:
            pass
    finally:
        sys.setswitchinterval(previous)
    send('status')
    assert json.loads(child.stdout.readline())['busy'] == 0
    send('play', kind='click')
    send('status')
    assert json.loads(child.stdout.readline())['busy'] == 1
    send('quit')
    child.wait(timeout=3)
    assert child.returncode == 0
finally:
    if child.poll() is None:
        child.kill()
        child.wait()
"""
        subprocess.run([sys.executable, '-c', code], check=True, timeout=15)


if __name__ == '__main__':
    unittest.main()

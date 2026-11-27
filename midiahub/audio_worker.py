"""Isolated SDL audio service. The UI never runs audio callbacks or decoding."""
import json
import os
import sys
from pathlib import Path
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
from pygame import mixer


def main():
    try:
        mixer.init(frequency=44100, size=-16, channels=2, buffer=1024)
        mixer.set_num_channels(64)
        folder = Path(__file__).parent / 'assets' / 'sfx'
        effects = {path.stem: mixer.Sound(str(path)) for path in folder.glob('*.wav')}
        print(json.dumps({'ready': True, 'driver': mixer.get_driver()}), flush=True)
        for line in sys.stdin:
            command = json.loads(line)
            if command['action'] == 'quit':
                break
            if command['action'] == 'volume':
                value = max(0, min(100, command['value']))
                for effect in effects.values():
                    effect.set_volume(value / 100 * .18)
                if value == 0:
                    mixer.fadeout(12)
            elif command['action'] == 'play':
                channel = mixer.find_channel()
                if channel is not None and command['kind'] in effects:
                    channel.play(effects[command['kind']], fade_ms=3)
            elif command['action'] == 'status':
                print(json.dumps({'busy': sum(mixer.Channel(i).get_busy() for i in range(64))}), flush=True)
    except Exception as exc:
        print(json.dumps({'error': str(exc)}), flush=True)
        return 1
    finally:
        mixer.quit()
    return 0


if __name__ == '__main__':
    sys.exit(main())

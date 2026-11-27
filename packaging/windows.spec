from pathlib import Path
root = Path(SPECPATH).parent
app = Analysis([str(root / 'packaging/launch.py')], pathex=[str(root)],
    datas=[(str(root / 'midiahub/assets'), 'midiahub/assets')],
    excludes=['tkinter', 'PyQt6.QtMultimedia'])
app_exe = EXE(PYZ(app.pure), app.scripts, [], exclude_binaries=True,
    name='4GamersMidiaHub', console=False, upx=False,
    icon=str(root / 'packaging/app.ico'), version=str(root / 'packaging/version.txt'))
audio = Analysis([str(root / 'packaging/launch_audio.py')], pathex=[str(root)],
    excludes=['tkinter', 'PyQt6'])
audio_exe = EXE(PYZ(audio.pure), audio.scripts, [], exclude_binaries=True,
    name='4GamersMidiaHub-Audio', console=True, upx=False,
    icon=str(root / 'packaging/app.ico'), version=str(root / 'packaging/version.txt'))
COLLECT(app_exe, audio_exe, app.binaries, app.datas, audio.binaries, audio.datas,
    strip=False, upx=False, name='4GamersMidiaHub-1.0.0')

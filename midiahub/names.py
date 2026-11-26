import re
from pathlib import Path

VIDEO = {'.mp4', '.mov', '.mxf', '.avi', '.mkv', '.mts', '.m2ts'}
AUDIO = {'.wav', '.mp3', '.m4a', '.aac', '.flac', '.aiff', '.ogg'}
PATTERN = re.compile(r'^Take([1-9]\d*)_(?:(Camera[^_-]+)-([^_]+)_)?(Audio[^_-]+)-([^_]+)_(.*)$')


def classify(path):
    p = Path(path)
    item = dict(path=str(path), original=p.stem, extension=p.suffix,
                kind='Vídeo' if p.suffix.lower() in VIDEO else 'Áudio', take=None,
                camera='CameraCanonEosR3', camera_focus='Geral',
                audio='AudioCamera' if p.suffix.lower() in VIDEO else 'AudioMicrofone',
                audio_focus='Geral', ignored=p.name.startswith('AudioRuim-NaoUsar_'))
    match = PATTERN.fullmatch(p.stem)
    if match:
        take, camera, focus, audio, audio_focus, original = match.groups()
        if bool(camera) == (item['kind'] == 'Vídeo'):
            item.update(take=int(take), camera=camera or item['camera'],
                        camera_focus=focus or 'Geral', audio=audio,
                        audio_focus=audio_focus, original=original)
    return item


def valid_component(value):
    if not value or re.search(r'[<>:"/\\|?*\x00-\x1f]', value) or value.endswith((' ', '.')):
        raise ValueError(f'Nome inválido no Windows: {value!r}')
    if value.split('.')[0].upper() in {'CON', 'PRN', 'AUX', 'NUL', *[f'{x}{i}' for x in ('COM', 'LPT') for i in range(1, 10)]}:
        raise ValueError(f'Nome reservado: {value}')


def proposed(item):
    if not isinstance(item['take'], int) or item['take'] < 1:
        raise ValueError('Selecione um take.')
    valid_component(item['original'])
    if re.match(r'^Take\d+_', item['original']):
        raise ValueError('Prefixo ambíguo: revise o sufixo original antes de renomear.')
    fields = ['audio', 'audio_focus']
    if item['kind'] == 'Vídeo':
        fields += ['camera', 'camera_focus']
    for field in fields:
        valid_component(item[field])
        if '_' in item[field] or '-' in item[field]:
            raise ValueError('Use opções sem hífen ou underscore nos campos de classificação.')
    prefix = f"Take{item['take']}_"
    if item['kind'] == 'Vídeo':
        prefix += f"{item['camera']}-{item['camera_focus']}_"
    name = prefix + f"{item['audio']}-{item['audio_focus']}_{item['original']}{item['extension']}"
    valid_component(name)
    return name

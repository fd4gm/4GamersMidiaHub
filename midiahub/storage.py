import hashlib
import json
import os
import shutil
import uuid
from pathlib import Path


def atomic_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temp.open('w', encoding='utf-8') as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


class ProjectStore:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.folder = self.root / '.4gamersmidiahub'
        self.folder.mkdir(exist_ok=True)
        self.path = self.folder / 'project.json'
        self.lock = (self.folder / 'project.lock').open('a+b')
        self.lock.seek(0)
        self.lock.write(b'0')
        self.lock.flush()
        self.lock.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.lock.close()
            raise ValueError('Este projeto já está aberto em outra instância.')
        self.expected = digest(self.path)

    def load(self):
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding='utf-8'))
            except (ValueError, OSError) as exc:
                raise ValueError('Estado ilegível. Preserve o arquivo e recupere project.backup.json antes de continuar.') from exc
            if data.get('schema') != 1:
                raise ValueError('Versão de projeto não suportada.')
            return data
        return dict(schema=1, id=uuid.uuid4().hex,
                    profile='Anúncios' if self.root.name.split('_')[1:2] == ['Ads'] else 'Outros vídeos',
                    takes=[1], media=[], runs=[], history=[], exports=[], stage='Organizar mídias',
                    destinations={'initial': 'CorteAuto', 'Motion': 'ClaudeMotion', 'Cortes': 'MelhoresCortes'})

    def save(self, data):
        if digest(self.path) != self.expected:
            raise ValueError('O estado mudou fora do Hub. Reabra o projeto para evitar sobrescrever alterações.')
        if self.path.exists():
            shutil.copy2(self.path, self.folder / 'project.backup.json')
        atomic_json(self.path, data)
        self.expected = digest(self.path)

    def close(self):
        self.lock.close()

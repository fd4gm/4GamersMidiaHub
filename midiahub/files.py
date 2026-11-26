"""Renomeações em duas fases, com diário recuperável e sem sobrescrita."""
import os
import uuid
from pathlib import Path
from .names import AUDIO, VIDEO, classify, proposed
from .storage import atomic_json


def media_path(root, relative):
    root = Path(root).resolve()
    p = root / relative
    resolved = p.resolve()
    base = (root / 'Midia').resolve()
    if not resolved.is_relative_to(base) or 'proxies' in [s.lower() for s in resolved.relative_to(base).parts] or p.is_symlink():
        raise ValueError(f'Arquivo fora de Midia ou em Proxies: {relative}')
    return p


def available(path):
    stat = path.stat()
    # OFFLINE, RECALL_ON_OPEN e RECALL_ON_DATA_ACCESS: não provocar hidratação.
    if getattr(stat, 'st_file_attributes', 0) & (0x1000 | 0x40000 | 0x400000):
        raise ValueError(f'{path.name}: disponível somente online. Disponibilize localmente no Nextcloud.')
    with path.open('rb') as stream:
        stream.read(1)
    return [stat.st_size, stat.st_mtime_ns, stat.st_ino]


def scan(root, existing):
    root = Path(root)
    result = {m['path'].casefold(): m for m in existing}
    base = root / 'Midia'
    if base.exists():
        for directory, folders, files in os.walk(base, followlinks=False):
            folders[:] = [f for f in folders if f.lower() != 'proxies' and not (Path(directory) / f).is_symlink()]
            for name in files:
                p = Path(directory) / name
                if p.suffix.lower() not in VIDEO | AUDIO or p.is_symlink():
                    continue
                relative = str(p.relative_to(root))
                if relative.casefold() not in result:
                    result[relative.casefold()] = classify(relative)
    return list(result.values())


def plan(root, media):
    operations, targets = [], set()
    for item in media:
        if item['ignored'] or item['take'] is None:
            continue
        source = media_path(root, item['path'])
        target = source.with_name(proposed(item))
        if len(str(target)) > 240 or len(target.name) > 255:
            raise ValueError(f'Caminho muito longo: {target.name}')
        key = str(target).casefold()
        if key in targets:
            raise ValueError(f'Dois arquivos teriam o mesmo nome: {target.name}')
        targets.add(key)
        signature = available(source)
        if source.name != target.name:
            operations.append(dict(source=str(source.relative_to(root)), target=str(target.relative_to(root)),
                                   temp=str(source.with_name('.hub-' + uuid.uuid4().hex + source.suffix).relative_to(root)),
                                   signature=signature, phase='source'))
    sources = {str(Path(root) / op['source']).casefold() for op in operations}
    for op in operations:
        target = Path(root) / op['target']
        siblings = {str(p).casefold() for p in target.parent.iterdir()}
        if str(target).casefold() in siblings - sources:
            raise ValueError(f'Destino já existe: {target.name}')
    return operations


def move_no_replace(source, target):
    if any(p.name.casefold() == target.name.casefold() for p in target.parent.iterdir()):
        raise ValueError(f'Destino ocupado: {target.name}')
    # Windows rename fails if the destination exists, including a concurrent creation.
    if os.name == 'nt':
        os.rename(source, target)
    else:
        os.link(source, target)
        source.unlink()


def execute(root, operations, journal_path, before_state=None):
    journal = dict(status='running', operations=operations)
    if before_state is not None:
        journal['before_state'] = before_state
    atomic_json(journal_path, journal)
    for phase, destination in [('source', 'temp'), ('temp', 'target')]:
        for op in operations:
            source = media_path(root, op[phase])
            if available(source) != op['signature']:
                raise ValueError(f'Arquivo alterado desde a revisão: {source.name}')
            move_no_replace(source, media_path(root, op[destination]))
            op['phase'] = destination
            atomic_json(journal_path, journal)
    journal['status'] = 'renamed'
    atomic_json(journal_path, journal)
    return journal


def rollback(root, journal, journal_path):
    operations = journal['operations']
    # Locate by identity, including a crash between rename and journal write.
    locations = []
    for op in operations:
        matches = []
        for key in ('source', 'temp', 'target'):
            p = media_path(root, op[key])
            if p.exists() and available(p) == op['signature'] and p not in matches:
                matches.append(p)
        if len(matches) != 1:
            raise ValueError('Recuperação bloqueada: arquivo ausente ou alterado. Preserve o diário para revisão.')
        locations.append(matches[0])
    occupied = {str(p).casefold() for p in locations}
    for op in operations:
        p = media_path(root, op['source'])
        if p.exists() and str(p).casefold() not in occupied:
            raise ValueError(f'Recuperação bloqueada: {p.name} está ocupado.')
    journal['status'] = 'rolling_back'
    atomic_json(journal_path, journal)
    for op, current in zip(operations, locations):
        temp = media_path(root, op['temp'])
        if current != temp:
            move_no_replace(current, temp)
        op['phase'] = 'temp'
        atomic_json(journal_path, journal)
    for op in operations:
        move_no_replace(media_path(root, op['temp']), media_path(root, op['source']))
        op['phase'] = 'source'
        atomic_json(journal_path, journal)
    journal['status'] = 'rolled_back'
    atomic_json(journal_path, journal)

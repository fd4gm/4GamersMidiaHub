import uuid
from datetime import datetime, timezone
from pathlib import Path
from .files import available, media_path
from .storage import atomic_json
from .prompt_variables import BUILTINS, validate_template, validate_variables


def prepare(root, state, settings, kind='initial', exports=None, extra=''):
    root = Path(root)
    template = settings['templates'][state['profile'] if kind == 'initial' else kind]
    if not template.strip():
        raise ValueError(f'Configure o prompt de {kind} antes de preparar a solicitação.')
    run_id = datetime.now().strftime('%Y%m%d-%H%M%S-') + uuid.uuid4().hex[:6]
    template_key = state['profile'] if kind == 'initial' else kind
    metadata = settings.get('template_meta', {}).get(template_key, {})
    destination_key = template_key if kind == 'initial' and template_key not in ('Anúncios', 'Outros vídeos') else kind
    custom = settings.get('variables', {})
    validate_variables(custom)
    validate_template(template, set(BUILTINS) | set(custom))
    destination = state['destinations'].get(destination_key, metadata.get('destination', 'ResultadosClaude'))
    path_variables = dict(custom, projeto=root.name, pasta_projeto=str(root), pasta_midia=str(root / 'Midia'))
    validate_template(destination, set(path_variables))
    output = Path(destination.format_map(path_variables))
    output = output if output.is_absolute() else root / output
    # Separate every request to preserve previous outputs.
    output = output / run_id
    manifest_path = root / '.4gamersmidiahub' / 'runs' / (run_id + '.json')
    manifest = []
    if kind == 'initial':
        for item in state['media']:
            if item['take'] is None or item['ignored']:
                continue
            path = media_path(root, item['path'])
            available(path)
            manifest.append({**{key: item[key] for key in ('take', 'kind', 'camera', 'camera_focus', 'audio', 'audio_focus')}, 'path': str(path)})
        if not manifest:
            raise ValueError('Atribua pelo menos uma mídia a um take.')
    else:
        if not exports:
            raise ValueError('Selecione pelo menos uma exportação.')
        for file in exports:
            path = Path(file).resolve()
            available(path)
            manifest.append({'path': str(path)})
    variables = dict(custom, projeto=root.name, pasta_projeto=str(root), pasta_midia=str(root / 'Midia'),
                     pasta_saida=str(output), manifesto=str(manifest_path),
                     arquivos_selecionados='\n'.join(x['path'] for x in manifest), instrucoes_adicionais=extra)
    try:
        prompt = template.format_map(variables)
    except (KeyError, ValueError) as exc:
        raise ValueError(f'Variável inválida no modelo de prompt: {exc}') from exc
    output.mkdir(parents=True, exist_ok=True)
    atomic_json(manifest_path, {'schema': 1, 'project': root.name, 'files': manifest})
    run = dict(id=run_id, kind=kind, status='Prompt preparado', output=str(output.relative_to(root)) if output.is_relative_to(root) else str(output),
               manifest=str(manifest_path.relative_to(root)), prompt=prompt, results=[],
               created=datetime.now(timezone.utc).isoformat(), exports=exports or [])
    run['template_name'] = metadata.get('name', template_key)
    return run

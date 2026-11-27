import json
import os
from pathlib import Path
from .storage import atomic_json

COMMAND = '/edição-cortes-fellipe3:edi--o-cortes-fellipe'
COMMON = '''Use o pyannote para diarização para identificar os falantes para as trocas de câmera, se necessário.

Pasta completa do projeto: "{pasta_projeto}"
Mídias: "{pasta_midia}"
Saída da timeline: "{pasta_saida}"
Manifesto dos arquivos selecionados: "{manifesto}"
Use somente as mídias incluídas no manifesto. Preserve os arquivos de origem.'''
INTRO = COMMAND + ' Vamos trabalhar na pasta "{projeto}", o nome do chat vai ser "Edição - {projeto}"\n\n'
ADS = '''Cada take é um anúncio diferente. Se houver variações da mesma fala, pode fazer uma sequência diferente para cada uma. Identifique o que é erro, o que é apenas leitura do roteiro para decorar e o que é fala de verdade para criar as sequências.

As sequências precisam ser variações completas. Se uma variação alterar certas partes, mas não tiver as demais, complete com falas de outro momento do mesmo take. Não misture takes diferentes para completar um anúncio.

'''


class Settings:
    def __init__(self, path=None):
        self.path = Path(path) if path else Path(os.environ.get('APPDATA', Path.home())) / '4GamersMidiaHub' / 'settings.json'
        self.data = dict(root=r'C:\Users\4Gamers\Nextcloud\4Gamers\Midias\Projetos',
                         cameras=['CameraCanonEosR3', 'CameraCelular'],
                         people=['Rodrigo', 'Marcos', 'Fellipe', 'Geral'],
                         audio=['AudioCamera', 'AudioMicrofone', 'AudioCelular'],
                         recent=[], tray=False,
                         templates={'Anúncios': INTRO + ADS + COMMON, 'Outros vídeos': INTRO + COMMON,
                                    'Motion': '/motion-curtos-fellipe\nProjeto: {projeto}\nArquivos selecionados:\n{arquivos_selecionados}\nSaída: {pasta_saida}\n{instrucoes_adicionais}\nPreserve os arquivos de origem.',
                                    'Cortes': '/melhores-cortes-fellipe:melhores-cortes-fellipe\nProjeto: {projeto}\nArquivos selecionados:\n{arquivos_selecionados}\nSaída: {pasta_saida}\n{instrucoes_adicionais}\nPreserve os arquivos de origem.'})
        if self.path.exists():
            loaded = json.loads(self.path.read_text(encoding='utf-8'))
            self.data.update(loaded)
        self.data.setdefault('sfx_volume', 35)
        self.data.setdefault('template_meta', {})
        self.data.setdefault('variables', {
            'biblioteca': r'C:\Users\4Gamers\Nextcloud\4Gamers\Midias\Biblioteca',
            'exports_gerais': r'C:\Users\4Gamers\Nextcloud\4Gamers\Midias\Exports',
            'ferramentas': r'C:\Users\4Gamers\Nextcloud\4Gamers\Midias\Projetos\_ferramentas'})
        self.data.setdefault('categories', {'editing': 'Edição', 'motion': 'Motion', 'cuts': 'Cortes', 'other': 'Outros'})
        self.data.setdefault('main_tab_order', ['organize', 'prompts'])
        for key in self.data['templates']:
            self.data['template_meta'].setdefault(key, {
                'name': key, 'mode': 'initial' if key in ('Anúncios', 'Outros vídeos') else 'export',
                'destination': {'Anúncios': 'CorteAuto', 'Outros vídeos': 'CorteAuto', 'Motion': 'ClaudeMotion', 'Cortes': 'MelhoresCortes'}.get(key, 'ResultadosClaude')})
            meta = self.data['template_meta'][key]
            category = {'Motion': 'motion', 'Cortes': 'cuts'}.get(key, 'editing' if meta['mode'] == 'initial' else 'other')
            meta.setdefault('category', category if category in self.data['categories'] else next(iter(self.data['categories']), 'other'))

    def save(self):
        atomic_json(self.path, self.data)

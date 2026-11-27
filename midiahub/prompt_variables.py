"""Reusable prompt variables. Runtime values cannot be overridden by preferences."""
import re
from string import Formatter

BUILTINS = {
    'projeto': 'Nome do projeto', 'pasta_projeto': 'Pasta do projeto',
    'pasta_midia': 'Mídias do projeto', 'pasta_saida': 'Saída deste pedido',
    'manifesto': 'Lista das mídias selecionadas',
    'arquivos_selecionados': 'Vídeos ou mídias selecionados',
    'instrucoes_adicionais': 'Instruções do pedido',
}


def validate_variables(values):
    for key, value in values.items():
        if not re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_]*', key):
            raise ValueError('Nome de variável inválido: ' + key + '. Use letras, números e underscore, sem espaços.')
        if key in BUILTINS:
            raise ValueError('Esta variável é preenchida pelo aplicativo e não pode ser substituída: ' + key)
        if not value.strip():
            raise ValueError('Preencha o valor da variável ' + key + '.')


def validate_template(text, names):
    for _, field, spec, conversion in Formatter().parse(text):
        if field is not None and (field not in names or spec or conversion):
            raise ValueError('Variável inválida no prompt: {' + field + '}. Use Inserir variável. Para chaves literais, escreva {{ e }}.')

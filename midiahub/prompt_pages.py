"""Prompt display names are editable; stable keys preserve projects and history."""
import uuid
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit, QComboBox, QPlainTextEdit, QPushButton
from .prompt_variables import BUILTINS


class PromptPage(QWidget):
    remove_requested = pyqtSignal(str)
    def __init__(self, key, text, meta, tabs, categories=None, variables=None):
        super().__init__()
        self.key = key
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.name = QLineEdit(meta['name'])
        self.name.setAccessibleName('Nome da página de prompt')
        self.mode = QComboBox()
        self.mode.addItem('Edição inicial • mídias dos takes', 'initial')
        self.mode.addItem('Depois do render • vídeos exportados', 'export')
        self.mode.setCurrentIndex(0 if meta['mode'] == 'initial' else 1)
        # Existing built-in roles are contracts; renaming does not change their role.
        self.mode.setEnabled(key not in ('Anúncios', 'Outros vídeos', 'Motion', 'Cortes'))
        self.destination = QLineEdit(meta['destination'])
        self.destination.setPlaceholderText('ResultadosClaude ou {exports_gerais}/Motion')
        self.destination.setToolTip('Aceita variáveis de caminhos. Se este projeto já tem um destino em Geral, ele tem prioridade sobre o padrão.')
        self.category = QComboBox()
        self.set_categories(categories or {'other': 'Outros'}, meta.get('category'))
        form.addRow('Nome da página', self.name)
        form.addRow('Categoria', self.category)
        form.addRow('Usar em', self.mode)
        form.addRow('Pasta de saída padrão', self.destination)
        layout.addLayout(form)
        from .organizer import label
        hint = label('Escreva o comando do plugin e as instruções abaixo. Insira variáveis para reutilizar caminhos.\nO tipo de mídia define a ação do card; a categoria serve para organizar os prompts.')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.text = QPlainTextEdit(text)
        self.text.setPlaceholderText('Cole o comando do plugin e escreva as instruções para o Claude…')
        layout.addWidget(self.text)
        insert = QHBoxLayout()
        self.variables = QComboBox()
        self.set_variables(variables or {})
        insert.addWidget(self.variables, 1)
        control = QPushButton('Inserir variável')
        control.clicked.connect(self.insert_variable)
        insert.addWidget(control)
        layout.addLayout(insert)
        remove = QPushButton('Excluir página de prompt')
        remove.setObjectName('danger')
        remove.clicked.connect(lambda: self.remove_requested.emit(self.key))
        layout.addWidget(remove)
        self.name.textChanged.connect(lambda value: tabs.setTabText(tabs.indexOf(self), value.strip() or 'Sem nome'))

    def values(self):
        name = self.name.text().strip()
        destination = self.destination.text().strip()
        if not name or not destination:
            raise ValueError('Preencha o nome e a pasta de saída de cada página de prompt.')
        return self.text.toPlainText(), dict(name=name, mode=self.mode.currentData(), destination=destination, category=self.category.currentData())

    def set_categories(self, categories, selected=None):
        selected = selected or self.category.currentData()
        self.category.clear()
        for key, name in categories.items():
            self.category.addItem(name or 'Sem nome', key)
        index = self.category.findData(selected)
        self.category.setCurrentIndex(max(0, index))

    def set_variables(self, custom):
        selected = self.variables.currentData()
        self.variables.clear()
        for key, value in {**BUILTINS, **custom}.items():
            if key:
                self.variables.addItem('{' + key + '} — ' + value, key)
        self.variables.setCurrentIndex(max(0, self.variables.findData(selected)))

    def insert_variable(self):
        if self.variables.currentData():
            self.text.insertPlainText('{' + self.variables.currentData() + '}')
            self.text.setFocus()


def new_prompt_key():
    return 'custom_' + uuid.uuid4().hex[:12]

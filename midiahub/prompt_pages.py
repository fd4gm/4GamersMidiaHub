"""Prompt display names are editable; stable keys preserve projects and history."""
import uuid
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QFormLayout, QLineEdit, QComboBox, QPlainTextEdit


class PromptPage(QWidget):
    def __init__(self, key, text, meta, tabs):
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
        form.addRow('Nome da página', self.name)
        form.addRow('Usar em', self.mode)
        form.addRow('Pasta de saída padrão', self.destination)
        layout.addLayout(form)
        from .organizer import label
        hint = label('Variáveis: {projeto}, {pasta_projeto}, {pasta_midia}, {pasta_saida},\n{manifesto}, {arquivos_selecionados}, {instrucoes_adicionais}')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.text = QPlainTextEdit(text)
        self.text.setPlaceholderText('Cole o comando do plugin e escreva as instruções para o Claude…')
        layout.addWidget(self.text)
        self.name.textChanged.connect(lambda value: tabs.setTabText(tabs.indexOf(self), value.strip() or 'Sem nome'))

    def values(self):
        name = self.name.text().strip()
        destination = self.destination.text().strip()
        if not name or not destination:
            raise ValueError('Preencha o nome e a pasta de saída de cada página de prompt.')
        return self.text.toPlainText(), dict(name=name, mode=self.mode.currentData(), destination=destination)


def new_prompt_key():
    return 'custom_' + uuid.uuid4().hex[:12]

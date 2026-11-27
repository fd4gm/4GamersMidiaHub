"""Editable categories and reusable values for the settings workspace."""
import uuid
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QHeaderView, QPushButton, QFileDialog, QDialog, QComboBox)
from .organizer import label
from .prompt_variables import validate_variables


class VariablesEditor(QWidget):
    changed = pyqtSignal()

    def __init__(self, values):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.addWidget(label('Caminhos e variáveis reutilizáveis', 'sectionTitle'))
        hint = label('Dê dois cliques em uma célula para editar. Use {nome} no prompt ou no destino de saída.\nExemplo: {biblioteca}. Estes caminhos não movem nem procuram arquivos automaticamente.')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.table = QTableWidget(0, 2)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.table.setHorizontalHeaderLabels(['Nome da variável (sem chaves)', 'Valor / caminho'])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0, 240)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        for key, value in values.items():
            self.add_row(key, value)
        self.table.itemChanged.connect(lambda _: self.changed.emit())
        layout.addWidget(self.table)
        actions = QHBoxLayout()
        for text, callback in [('+ Adicionar variável', lambda: self.add_row()), ('Selecionar pasta…', self.choose_folder), ('Remover variável', self.remove_row)]:
            control = QPushButton(text)
            control.clicked.connect(callback)
            actions.addWidget(control)
        layout.addLayout(actions)

    def add_row(self, key='', value=''):
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(key))
        self.table.setItem(row, 1, QTableWidgetItem(value))
        self.table.setCurrentCell(row, 0)
        self.changed.emit()

    def choose_folder(self):
        row = self.table.currentRow()
        if row < 0:
            self.add_row()
            row = self.table.currentRow()
        path = QFileDialog.getExistingDirectory(self, 'Escolher pasta', self.table.item(row, 1).text())
        if path:
            self.table.item(row, 1).setText(path)

    def remove_row(self):
        if self.table.currentRow() >= 0:
            self.table.removeRow(self.table.currentRow())
            self.changed.emit()

    def values(self, validate=True):
        values = {}
        for row in range(self.table.rowCount()):
            key_item, value_item = self.table.item(row, 0), self.table.item(row, 1)
            key = key_item.text().strip() if key_item else ''
            value = value_item.text().strip() if value_item else ''
            if validate and key in values:
                raise ValueError('Cada variável precisa ter um nome diferente: ' + key)
            values[key] = value
        if validate:
            validate_variables(values)
        return values


class CategoriesEditor(QWidget):
    changed = pyqtSignal()
    reassign_requested = pyqtSignal(str, str)

    def __init__(self, values):
        super().__init__()
        self.prompt_count = lambda key: 0
        layout = QVBoxLayout(self)
        layout.addWidget(label('Categorias dos prompts', 'sectionTitle'))
        hint = label('Edite os nomes abaixo. As mesmas categorias agrupam os cards em Preparar no Claude.\nEscolha a categoria de cada prompt no editor; ela não altera o tipo de mídia usado.')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.table = QTableWidget(0, 1)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.table.setHorizontalHeaderLabels(['Nome da categoria'])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for key, name in values.items():
            self.add_row(key, name)
        self.table.itemChanged.connect(lambda _: self.changed.emit())
        layout.addWidget(self.table)
        add = QPushButton('+ Adicionar categoria')
        add.clicked.connect(lambda: self.add_row('category_' + uuid.uuid4().hex[:12], 'Nova categoria'))
        actions = QHBoxLayout()
        actions.addWidget(add)
        self.remove = QPushButton('Excluir categoria')
        self.remove.setObjectName('danger')
        self.remove.clicked.connect(self.remove_selected)
        actions.addWidget(self.remove)
        layout.addLayout(actions)
        note = label('Exclusões são aplicadas ao salvar. Mantenha pelo menos uma categoria para organizar os prompts.')
        note.setWordWrap(True)
        layout.addWidget(note)
        self.changed.connect(self.update_remove)
        self.table.itemSelectionChanged.connect(self.update_remove)
        self.update_remove()

    def update_remove(self):
        self.remove.setEnabled(self.table.rowCount() > 1 and self.table.currentRow() >= 0)
        self.remove.setToolTip('Adicione outra categoria antes de excluir a última.' if self.table.rowCount() <= 1 else 'Excluir a categoria selecionada, preservando os prompts.')

    def confirm_removal(self, name, count, alternatives):
        dialog = QDialog(self)
        dialog.setWindowTitle('Excluir categoria')
        layout = QVBoxLayout(dialog)
        heading = label(f'Excluir a categoria “{name}”?', 'sectionTitle')
        heading.setWordWrap(True)
        layout.addWidget(heading)
        text = label(f'{count} prompt(s) serão movidos para a categoria escolhida abaixo.' if count else 'Esta categoria não possui prompts.')
        text.setWordWrap(True)
        layout.addWidget(text)
        destination = QComboBox()
        for key, title in alternatives.items():
            destination.addItem(title or 'Sem nome', key)
        if count:
            layout.addWidget(destination)
        else:
            destination.setParent(dialog)
            destination.hide()
        layout.addWidget(label('Nenhum prompt ou arquivo será apagado. A exclusão será aplicada ao salvar.'))
        actions = QHBoxLayout()
        cancel = QPushButton('Cancelar')
        cancel.setDefault(True)
        cancel.clicked.connect(dialog.reject)
        actions.addWidget(cancel)
        confirm = QPushButton('Excluir categoria')
        confirm.setObjectName('danger')
        confirm.clicked.connect(dialog.accept)
        actions.addWidget(confirm)
        layout.addLayout(actions)
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        return accepted, destination.currentData()

    def remove_selected(self):
        row = self.table.currentRow()
        if row < 0 or self.table.rowCount() <= 1:
            return
        item = self.table.item(row, 0)
        key = item.data(Qt.ItemDataRole.UserRole)
        alternatives = {k: name for k, name in self.values(False).items() if k != key}
        accepted, destination = self.confirm_removal(item.text(), self.prompt_count(key), alternatives)
        if not accepted or destination not in alternatives:
            return
        self.reassign_requested.emit(key, destination)
        self.table.removeRow(row)
        self.changed.emit()

    def add_row(self, key, name):
        row = self.table.rowCount()
        self.table.insertRow(row)
        item = QTableWidgetItem(name)
        item.setData(Qt.ItemDataRole.UserRole, key)
        self.table.setItem(row, 0, item)
        self.table.setCurrentCell(row, 0)
        self.changed.emit()

    def values(self, validate=True):
        result = {self.table.item(row, 0).data(Qt.ItemDataRole.UserRole): self.table.item(row, 0).text().strip() for row in range(self.table.rowCount())}
        if validate and (any(not name for name in result.values()) or len({n.casefold() for n in result.values()}) != len(result)):
            raise ValueError('Preencha nomes diferentes para as categorias.')
        return result

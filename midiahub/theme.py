"""Native Qt adaptation of the 4Gamers games visual identity."""
from pathlib import Path
STYLE = '''
QWidget { color: #f4f6ff; font-family: 'Segoe UI'; font-size: 13px; }
QMainWindow, QDialog { background: #0b0e17; }
QWidget#shell { background: qlineargradient(x1:0, y1:0, x2:0.7, y2:1, stop:0 #1e1933, stop:0.3 #0b0e17, stop:1 #0b0e17); }
QLabel { background: transparent; border: none; }
QLabel#brand { font-size: 21px; font-weight: 700; }
QLabel#hero { font-size: 27px; font-weight: 700; }
QLabel#sectionTitle { font-size: 17px; font-weight: 700; }
QLabel#muted, QLabel#fieldLabel { color: #a4aec3; font-size: 12px; }
QLabel#eyebrow { color: #b49aff; font-size: 11px; font-weight: 700; letter-spacing: 2px; }
QLabel#saved { color: #51e6c2; font-size: 12px; }
QLabel#badge { background: #302647; color: #d4c5ff; border-radius: 8px; padding: 6px 10px; font-weight: 600; }
QLabel#preview { color: #9db4c8; font-family: 'Consolas'; font-size: 11px; }
QFrame#panel, QFrame#takeSection { background: #151b2b; border: 1px solid #30394e; border-radius: 18px; }
QFrame#mediaCard { background: #1b2234; border: 1px solid #364056; border-radius: 12px; }
QFrame#mediaCard:hover { border-color: #626080; }
QFrame#footer { background: #151b2b; border: 1px solid #30394e; border-radius: 14px; }
QPushButton { background: #21293c; padding: 10px 15px; border: 1px solid #343e55; border-radius: 10px; font-weight: 600; min-height: 18px; }
QPushButton:hover { background: #2a314a; border-color: #9980ff; }
QPushButton:pressed { background: #37304e; }
QPushButton:focus { border: 1px solid #b49aff; }
QPushButton:disabled { color: #667087; background: #171d2b; border-color: #293044; }
QPushButton#primary { background: #b49aff; color: #211632; border-color: #b49aff; }
QPushButton#primary:hover { background: #c7b2ff; }
QPushButton#primary:disabled { background: #4c4167; color: #a096b5; border-color: #4c4167; }
QPushButton#danger { background: #3a242f; color: #ffb5bc; border-color: #874753; }
QPushButton#danger:hover { background: #4f2e3a; border-color: #ff9ba7; }
QPushButton#ghost { background: transparent; border-color: transparent; color: #b7c0d4; }
QPushButton#ghost:hover { background: #27243c; color: #d4c5ff; border-color: #65528d; }
QPushButton#collapse { background: transparent; border: none; text-align: left; font-size: 17px; padding: 2px; }
QPushButton#collapse:hover { color: #c7b2ff; }
QLineEdit, QComboBox, QPlainTextEdit { background: #0f1421; border: 1px solid #3b455b; border-radius: 9px; padding: 9px 11px; selection-background-color: #66528b; }
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus { border-color: #b49aff; }
QComboBox { padding-right: 25px; min-height: 18px; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox::down-arrow { image: url('__CHEVRON__'); width: 14px; height: 14px; }
QComboBox QAbstractItemView { background: #1b2234; color: #f4f6ff; selection-background-color: #46387e; border: 1px solid #65528d; padding: 4px; }
QLineEdit:disabled, QComboBox:disabled { color: #657087; border-color: #293044; }
QTabWidget::pane { border: none; background: transparent; }
QTabBar { background: #111625; }
QTabBar::tab { background: #111625; color: #a4aec3; border: 1px solid #30394e; border-radius: 10px; margin: 3px; padding: 12px 28px; font-weight: 600; }
QTabBar::tab:selected { background: #2a314a; color: #f4f6ff; border-color: #595372; }
QTabBar::tab:hover { color: #d4c5ff; border-color: #9980ff; }
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 0; }
QScrollBar::handle:vertical { background: #3d465e; border-radius: 4px; min-height: 35px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QGroupBox { background: #151b2b; border: 1px solid #30394e; border-radius: 14px; margin-top: 18px; padding: 16px; }
QGroupBox::title { subcontrol-origin: margin; left: 16px; color: #b49aff; }
QTableWidget { background: #151b2b; border: 1px solid #30394e; gridline-color: #30394e; }
QHeaderView::section { background: #21293c; padding: 10px; border: none; color: #a4aec3; }
QCheckBox { spacing: 9px; padding: 5px; }
QSlider::groove:horizontal { background: #30394e; height: 6px; border-radius: 3px; }
QSlider::sub-page:horizontal { background: #9980ff; border-radius: 3px; }
QSlider::handle:horizontal { background: #d4c5ff; width: 18px; margin: -6px 0; border-radius: 9px; }
QMenu { background: #1b2234; border: 1px solid #3b455b; padding: 6px; }
QMenu::item { padding: 8px 18px; }
QMenu::item:selected { background: #46387e; }
QStatusBar { color: #a4aec3; background: #0b0e17; font-size: 11px; }
QToolTip { background: #2a314a; color: #f4f6ff; border: 1px solid #65528d; padding: 6px; }
'''
STYLE = STYLE.replace('__CHEVRON__', (Path(__file__).parent / 'assets' / 'chevron-down.svg').as_posix())

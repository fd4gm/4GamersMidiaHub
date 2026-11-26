import sys
from PyQt6.QtWidgets import QApplication, QMessageBox
from .ui import MainWindow, STYLE


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('4GamersMidiaHub')
    app.setStyle('Fusion')
    app.setStyleSheet(STYLE)
    try:
        window = MainWindow()
    except Exception as exc:
        QMessageBox.critical(None, 'Não foi possível iniciar', str(exc))
        return 1
    window.show()
    if len(sys.argv) > 1:
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(0, lambda: window.open_project(sys.argv[1]))
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())

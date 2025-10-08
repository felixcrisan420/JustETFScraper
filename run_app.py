import sys
from PyQt5.QtWidgets import QApplication
from gui.just_etf_app import JustETFApp  # adjust path as needed

def main():
    app = QApplication(sys.argv)
    window = JustETFApp()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()

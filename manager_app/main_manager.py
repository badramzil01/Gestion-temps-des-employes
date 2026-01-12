import sys
from PyQt5.QtWidgets import QApplication
from ui.manager_ui import ManagerUI

def main():
    app = QApplication(sys.argv)
    win = ManagerUI()
    win.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()

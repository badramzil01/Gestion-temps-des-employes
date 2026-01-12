import sys
from PyQt5.QtWidgets import QApplication
from ui.employee_ui import EmployeeUI

def main():
    app = QApplication(sys.argv)
    win = EmployeeUI()
    win.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()

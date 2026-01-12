from PyQt5.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem,
    QDialog, QFrame, QComboBox, QPushButton
)
from PyQt5.QtCore import QTimer, Qt, QDate
from firebase.firebase_config import get_db


# =========================
# UTILS
# =========================
def fmt(minutes):
    if minutes >= 60:
        return f"{minutes//60}h {minutes%60}m"
    return f"{minutes} min"


def fixed_item(text):
    item = QTableWidgetItem(str(text))
    item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
    item.setTextAlignment(Qt.AlignCenter)
    return item


def is_late(start):
    return start != "-" and start > "10:00"


# =========================
# INFO BOX
# =========================
def info_box(title, color):
    box = QFrame()
    box.setFixedSize(210, 90)
    box.setStyleSheet(f"""
        QFrame {{
            background-color: {color};
            border-radius: 14px;
        }}
    """)
    layout = QVBoxLayout(box)
    layout.setAlignment(Qt.AlignCenter)

    t = QLabel(title)
    t.setStyleSheet("font-size:12px; opacity:0.8")

    v = QLabel("0")
    v.setStyleSheet("font-size:22px; font-weight:bold")

    layout.addWidget(t)
    layout.addWidget(v)
    return box, v


# =========================
# EMPLOYEE DETAIL (MONTH VIEW)
# =========================
class EmployeeDetailUI(QDialog):
    def __init__(self, emp, all_days):
        super().__init__()

        self.emp = emp
        self.all_days = all_days

        self.setWindowTitle(f"Détails employé – {emp}")
        self.setGeometry(120, 60, 1500, 820)

        # ===== DARK STYLE =====
        self.setStyleSheet("""
            QWidget {
                background-color: #020617;
                color: #e5e7eb;
                font-family: Segoe UI;
            }
            QTableWidget {
                background-color: #020617;
                color: #e5e7eb;
                border: 2px solid #7c3aed;
                gridline-color: #334155;
            }
            QHeaderView::section {
                background-color: #7c3aed;
                color: white;
                padding: 10px;
                font-weight: bold;
            }
            QComboBox {
                background-color: #020617;
                border: 1px solid #7c3aed;
                padding: 6px;
                border-radius: 6px;
            }
            QPushButton {
                background-color: #7c3aed;
                border-radius: 8px;
                padding: 8px 18px;
                font-weight: bold;
            }
        """)

        title = QLabel(f"👤 {emp}")
        title.setStyleSheet("font-size:26px; font-weight:bold")

        # ===== MONTH SELECTOR =====
        self.year_box = QComboBox()
        self.month_box = QComboBox()
        self.refresh_btn = QPushButton("🔄 Actualiser")

        self.refresh_btn.clicked.connect(self.load_data)

        years = sorted({d[:4] for d in all_days})
        for y in years:
            self.year_box.addItem(y)

        today = QDate.currentDate()
        self.year_box.setCurrentText(today.toString("yyyy"))

        for m in range(1, 13):
            self.month_box.addItem(f"{m:02d}")
        self.month_box.setCurrentText(today.toString("MM"))

        filters = QHBoxLayout()
        filters.addWidget(QLabel("Année"))
        filters.addWidget(self.year_box)
        filters.addWidget(QLabel("Mois"))
        filters.addWidget(self.month_box)
        filters.addWidget(self.refresh_btn)
        filters.addStretch()

        # ===== INFO BOXES =====
        b1, self.lbl_present = info_box("PRÉSENCE", "#14532d")
        b2, self.lbl_absent = info_box("ABSENCE", "#7f1d1d")
        b3, self.lbl_pause = info_box("PAUSES", "#92400e")
        b4, self.lbl_late = info_box("RETARDS", "#1e293b")

        stats = QHBoxLayout()
        stats.addStretch()
        stats.addWidget(b1)
        stats.addWidget(b2)
        stats.addWidget(b3)
        stats.addWidget(b4)
        stats.addStretch()

        # ===== TABLE =====
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Date", "Début", "Fin",
            "Présence", "Absence",
            "Pause", "Statut", "Retard"
        ])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(
            self.table.horizontalHeader().Stretch
        )

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addLayout(filters)
        layout.addLayout(stats)
        layout.addWidget(self.table, stretch=1)

        self.load_data()

    def load_data(self):
        prefix = f"{self.year_box.currentText()}-{self.month_box.currentText()}"

        rows = []
        present = absent = pause = late = 0

        for d, info in self.all_days.items():
            if not isinstance(info, dict):
                continue
            if not d.startswith(prefix):
                continue

            rows.append((d, info))
            present += info.get("present_minutes", 0)
            absent += info.get("absent_minutes", 0)
            pause += sum(info.get("pause", {}).values())
            if is_late(info.get("start_time", "-")):
                late += 1

        self.lbl_present.setText(fmt(present))
        self.lbl_absent.setText(fmt(absent))
        self.lbl_pause.setText(fmt(pause))
        self.lbl_late.setText(str(late))

        self.table.setRowCount(len(rows))
        for r, (d, info) in enumerate(sorted(rows)):
            self.table.setItem(r, 0, fixed_item(d))
            self.table.setItem(r, 1, fixed_item(info.get("start_time", "-")))
            self.table.setItem(r, 2, fixed_item(info.get("end_time", "-")))
            self.table.setItem(r, 3, fixed_item(fmt(info.get("present_minutes", 0))))
            self.table.setItem(r, 4, fixed_item(fmt(info.get("absent_minutes", 0))))
            self.table.setItem(r, 5, fixed_item(fmt(sum(info.get("pause", {}).values()))))
            self.table.setItem(r, 6, fixed_item(info.get("status", "Offline")))
            self.table.setItem(r, 7, fixed_item("Oui" if is_late(info.get("start_time", "-")) else "Non"))


# =========================
# MANAGER DASHBOARD (DARK)
# =========================
class ManagerUI(QWidget):
    def __init__(self):
        super().__init__()

        self.db = get_db().child("employees")
        self.today = QDate.currentDate().toString("yyyy-MM-dd")

        self.setWindowTitle("Dashboard Manager")
        self.setGeometry(100, 60, 1500, 820)

        self.setStyleSheet("""
            QWidget {
                background-color: #020617;
                color: #e5e7eb;
                font-family: Segoe UI;
            }
            QTableWidget {
                background-color: #020617;
                color: #e5e7eb;
                border: 2px solid #7c3aed;
                gridline-color: #334155;
            }
            QHeaderView::section {
                background-color: #7c3aed;
                color: white;
                padding: 10px;
                font-weight: bold;
            }
        """)

        title = QLabel("📊 Dashboard Manager")
        title.setStyleSheet("font-size:28px; font-weight:bold")

        header = QHBoxLayout()
        header.addWidget(title)
        header.addStretch()
        header.addWidget(QLabel(f"Aujourd’hui : {self.today}"))

        b1, self.lbl_total = info_box("TOTAL", "#1e293b")
        b2, self.lbl_present = info_box("PRÉSENTS", "#166534")
        b3, self.lbl_absent = info_box("ABSENTS", "#7f1d1d")
        b4, self.lbl_late = info_box("RETARDS", "#92400e")

        stats = QHBoxLayout()
        stats.addStretch()
        stats.addWidget(b1)
        stats.addWidget(b2)
        stats.addWidget(b3)
        stats.addWidget(b4)
        stats.addStretch()

        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Employé", "Début", "Fin",
            "Présence", "Absence",
            "Pause", "Statut", "Online"
        ])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(
            self.table.horizontalHeader().Stretch
        )
        self.table.cellDoubleClicked.connect(self.open_employee)

        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addLayout(stats)
        layout.addWidget(self.table, stretch=1)

        self.timer = QTimer()
        self.timer.timeout.connect(self.load_today)
        self.timer.start(3000)

        self.load_today()

    def load_today(self):
        data = self.db.get()
        if not data:
            return

        total = present = absent = late = 0
        rows = []

        for emp, days in data.items():
            info = days.get(self.today) if isinstance(days, dict) else None
            if not isinstance(info, dict):
                continue

            total += 1
            if info.get("status") == "Present":
                present += 1
            elif info.get("status") == "Absent":
                absent += 1

            if is_late(info.get("start_time", "-")):
                late += 1

            rows.append((emp, info, days))

        self.lbl_total.setText(str(total))
        self.lbl_present.setText(str(present))
        self.lbl_absent.setText(str(absent))
        self.lbl_late.setText(str(late))

        self.table.setRowCount(len(rows))
        for r, (emp, info, all_days) in enumerate(rows):
            self.table.setItem(r, 0, fixed_item(emp))
            self.table.setItem(r, 1, fixed_item(info.get("start_time", "-")))
            self.table.setItem(r, 2, fixed_item(info.get("end_time", "-")))
            self.table.setItem(r, 3, fixed_item(fmt(info.get("present_minutes", 0))))
            self.table.setItem(r, 4, fixed_item(fmt(info.get("absent_minutes", 0))))
            self.table.setItem(r, 5, fixed_item(fmt(sum(info.get("pause", {}).values()))))
            self.table.setItem(r, 6, fixed_item(info.get("status", "Offline")))
            icon = "🟢" if info.get("status") == "Present" else "🔴" if info.get("status") == "Absent" else "⚫"
            self.table.setItem(r, 7, fixed_item(icon))
            self.table.item(r, 0).setData(Qt.UserRole, (emp, all_days))

    def open_employee(self, row, col):
        emp, all_days = self.table.item(row, 0).data(Qt.UserRole)
        EmployeeDetailUI(emp, all_days).exec_()

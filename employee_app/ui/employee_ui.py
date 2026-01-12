import cv2
import socket
import time
from datetime import datetime

from PyQt5.QtWidgets import (
    QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout,
    QComboBox, QFrame
)
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QImage, QPixmap

from firebase.firebase_config import get_db


# =========================
# PRESENCE DETECTOR (PRO & STABLE)
# =========================
class PresenceDetector:
    def __init__(self, absence_delay=10):
        self.face = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        self.last_face_time = time.time()
        self.absence_delay = absence_delay  # secondes

    def detect(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = self.face.detectMultiScale(
            gray,
            scaleFactor=1.2,
            minNeighbors=7,
            minSize=(80, 80)
        )

        if len(faces) > 0:
            self.last_face_time = time.time()
            return "Present", faces

        # ⏱️ ABSENCE
        if time.time() - self.last_face_time >= self.absence_delay:
            return "Absent", []

        return "Present", []


# =========================
# EMPLOYEE UI
# =========================
class EmployeeUI(QWidget):
    def __init__(self):
        super().__init__()

        # =====================
        # DATA
        # =====================
        self.EMP_ID = socket.gethostname()
        self.today = datetime.now().strftime("%Y-%m-%d")

        self.db = (
            get_db()
            .child("employees")
            .child(self.EMP_ID)
            .child(self.today)
        )

        self.cap = None
        self.detector = PresenceDetector(absence_delay=10)

        self.working = False
        self.pause_active = False
        self.pause_type = None
        self.current_status = "Offline"

        self.setWindowTitle(f"Employee Dashboard – {self.EMP_ID}")
        self.setGeometry(150, 80, 1050, 720)

        # =====================
        # STYLE
        # =====================
        self.setStyleSheet("""
            QWidget {
                background-color: #0f172a;
                color: #e5e7eb;
                font-family: Segoe UI;
                font-size: 14px;
            }
            QLabel#title {
                font-size: 20px;
                font-weight: bold;
            }
            QFrame {
                background-color: #020617;
                border-radius: 12px;
                padding: 12px;
            }
            QPushButton {
                border-radius: 8px;
                padding: 10px 16px;
                font-weight: bold;
            }
            QPushButton#start { background-color: #16a34a; }
            QPushButton#finish { background-color: #dc2626; }
            QPushButton.pause { background-color: #334155; }
            QPushButton:hover { opacity: 0.85; }
            QComboBox {
                background-color: #020617;
                padding: 6px;
                border-radius: 6px;
            }
        """)

        # =====================
        # HEADER
        # =====================
        self.lbl_title = QLabel(f"👤 Employé : {self.EMP_ID}")
        self.lbl_title.setObjectName("title")

        self.lbl_date = QLabel(f"📅 {self.today}")
        self.lbl_status = QLabel("⚫ Offline")

        header = QHBoxLayout()
        header.addWidget(self.lbl_title)
        header.addStretch()
        header.addWidget(self.lbl_date)
        header.addWidget(self.lbl_status)

        # =====================
        # CAMERA
        # =====================
        self.camera_label = QLabel("Aucune caméra")
        self.camera_label.setFixedSize(720, 400)
        self.camera_label.setAlignment(Qt.AlignCenter)
        self.camera_label.setStyleSheet("border:2px dashed #334155;")

        cam_card = QFrame()
        cam_layout = QVBoxLayout(cam_card)
        cam_layout.addWidget(self.camera_label)

        # =====================
        # CONTROLS
        # =====================
        self.camera_combo = QComboBox()
        self.refresh_btn = QPushButton("🔄 Caméras")
        self.connect_btn = QPushButton("🎥 Connecter")

        self.start_btn = QPushButton("▶ Démarrer")
        self.start_btn.setObjectName("start")

        self.finish_btn = QPushButton("■ Finir")
        self.finish_btn.setObjectName("finish")

        ctrl = QHBoxLayout()
        ctrl.addWidget(self.camera_combo)
        ctrl.addWidget(self.refresh_btn)
        ctrl.addWidget(self.connect_btn)
        ctrl.addStretch()
        ctrl.addWidget(self.start_btn)
        ctrl.addWidget(self.finish_btn)

        ctrl_card = QFrame()
        ctrl_card.setLayout(ctrl)

        # =====================
        # PAUSES
        # =====================
        pause_layout = QHBoxLayout()
        for name, icon in [
            ("Café", "☕"),
            ("Déjeuner", "🍽️"),
            ("Téléphonique", "📞"),
            ("Autre", "⏸️")
        ]:
            btn = QPushButton(f"{icon} {name}")
            btn.setProperty("class", "pause")
            btn.clicked.connect(lambda _, n=name: self.start_pause(n))
            pause_layout.addWidget(btn)

        self.resume_btn = QPushButton("▶ Reprendre")
        self.resume_btn.clicked.connect(self.stop_pause)
        pause_layout.addWidget(self.resume_btn)

        pause_card = QFrame()
        pause_card.setLayout(pause_layout)

        # =====================
        # MAIN LAYOUT
        # =====================
        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addWidget(cam_card)
        layout.addWidget(ctrl_card)
        layout.addWidget(pause_card)

        # =====================
        # EVENTS
        # =====================
        self.refresh_btn.clicked.connect(self.detect_cameras)
        self.connect_btn.clicked.connect(self.connect_camera)
        self.start_btn.clicked.connect(self.start_work)
        self.finish_btn.clicked.connect(self.finish_work)

        # =====================
        # TIMERS
        # =====================
        self.cam_timer = QTimer()
        self.cam_timer.timeout.connect(self.update_camera)

        self.min_timer = QTimer()
        self.min_timer.timeout.connect(self.save_minute)

        self.detect_cameras()

    # =====================
    # WORKFLOW
    # =====================
    def start_work(self):
        self.working = True
        self.current_status = "Absent"

        self.db.update({
            "start_time": datetime.now().strftime("%H:%M"),
            "status": "Absent"
        })

        self.cam_timer.start(150)
        self.min_timer.start(60000)

    def finish_work(self):
        self.working = False
        self.current_status = "Offline"

        self.db.update({
            "end_time": datetime.now().strftime("%H:%M"),
            "status": "Offline"
        })

        self.cam_timer.stop()
        self.min_timer.stop()
        self.lbl_status.setText("⚫ Offline")

    # =====================
    # CAMERA
    # =====================
    def detect_cameras(self):
        self.camera_combo.clear()
        for i in range(10):
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
            if cap.isOpened():
                self.camera_combo.addItem(f"Caméra {i}", i)
                cap.release()

    def connect_camera(self):
        idx = self.camera_combo.currentData()
        if idx is None:
            return
        if self.cap:
            self.cap.release()
        self.cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)

    def update_camera(self):
        if not self.cap or not self.working:
            return

        ret, frame = self.cap.read()
        if not ret:
            return

        if self.pause_active:
            self.current_status = "Pause"
        else:
            status, faces = self.detector.detect(frame)
            self.current_status = status

            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)

        self.db.update({"status": self.current_status})

        icon = "🟢" if self.current_status == "Present" else "🔴" if self.current_status == "Absent" else "⚫"
        self.lbl_status.setText(f"{icon} {self.current_status}")

        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = frame.shape
        img = QImage(frame.data, w, h, ch * w, QImage.Format_RGB888)
        self.camera_label.setPixmap(QPixmap.fromImage(img))

    # =====================
    # SAVE TIME
    # =====================
    def save_minute(self):
        if not self.working:
            return

        if self.current_status == "Present":
            self.db.child("present_minutes").transaction(lambda x: (x or 0) + 1)

        elif self.current_status == "Absent":
            self.db.child("absent_minutes").transaction(lambda x: (x or 0) + 1)

        elif self.current_status == "Pause":
            self.db.child("pause").child(self.pause_type).transaction(
                lambda x: (x or 0) + 1
            )

    def start_pause(self, p):
        if not self.working:
            return
        self.pause_active = True
        self.pause_type = p

    def stop_pause(self):
        self.pause_active = False
        self.pause_type = None

    def closeEvent(self, event):
        if self.cap:
            self.cap.release()
        event.accept()

import cv2
import time


class PresenceDetector:
    def __init__(self, absence_delay=10):
        self.face = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )

        self.last_face_time = time.time()
        self.absence_delay = absence_delay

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

        # ⏱️ ABSENCE LOGIC
        if time.time() - self.last_face_time >= self.absence_delay:
            return "Absent", []

        return "Present", []

import firebase_admin
from firebase_admin import credentials, db

def init_firebase():
    if not firebase_admin._apps:
        cred = credentials.Certificate("firebase_key.json")
        firebase_admin.initialize_app(cred, {
            "databaseURL": "https://gestion-temps-des-employes-default-rtdb.firebaseio.com/"
        })

def get_db():
    init_firebase()
    return db.reference("/")

import firebase_admin
from firebase_admin import credentials, firestore

cred = credentials.Certificate("firebase_key.json")  # Ensure this file is in backend root
firebase_admin.initialize_app(cred)
db = firestore.client()

def save_bill_to_firebase(bill_data):
    """Save extracted bill data to Firestore"""
    db.collection("bills").add(bill_data)
    return True


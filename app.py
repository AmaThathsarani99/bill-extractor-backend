from flask import Flask, request, jsonify
from flask_cors import CORS
import os
from utils.ocr_extractor import extract_bill_details
from utils.firebase_helper import save_bill_to_firebase

app = Flask(__name__)
CORS(app, origins=["http://localhost:5173"])  # Allow React frontend

# Configuration
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OCR_LOGS'] = 'ocr_logs'
app.config['JSON_AS_ASCII'] = False  # ✅ Allow Sinhala text in JSON

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}

# Ensure folders exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OCR_LOGS'], exist_ok=True)


def allowed_file(filename):
    """Check if file has allowed extension."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def home():
    return jsonify({
        "message": "Welcome to the Sinhala + English Bill OCR API 👋",
        "usage": "POST an image or PDF file to /api/extract",
        "example": {
            "method": "POST",
            "endpoint": "/api/extract",
            "form_field": "bill (PNG/JPG/PDF)"
        }
    })


@app.route('/api/extract', methods=['POST'])
def extract_bill():
    """Main OCR endpoint for images and PDFs."""
    if 'bill' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files['bill']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Invalid file type"}), 400

    # Save uploaded file
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filepath)

    try:
        # Extract text and details
        details = extract_bill_details(filepath)

        # Save OCR raw text
        raw_text_path = os.path.join(app.config['OCR_LOGS'], f"{os.path.splitext(file.filename)[0]}_raw.txt")
        with open(raw_text_path, "w", encoding="utf-8") as f:
            f.write(details.get("Raw Text", ""))
        details['raw_text_file'] = os.path.abspath(raw_text_path)

        # Optional: Save to Firebase
        try:
            save_bill_to_firebase(details)
            details['firebase_status'] = "Saved successfully"
        except Exception as e:
            print(f"⚠️ Firebase save failed: {e}")
            details['firebase_status'] = "Failed to save to Firebase"

        return jsonify(details), 200

    except Exception as e:
        return jsonify({"error": f"OCR processing failed: {str(e)}"}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)





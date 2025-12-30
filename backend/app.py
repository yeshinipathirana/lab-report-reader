from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import re
import cv2
import numpy as np
from PIL import Image
import pytesseract
from werkzeug.utils import secure_filename

# Configure Tesseract path for Windows
if os.name == 'nt':  # Windows
    tesseract_path = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    if os.path.exists(tesseract_path):
        pytesseract.pytesseract.tesseract_cmd = tesseract_path

app = Flask(__name__)
CORS(app)

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_EXT = {"png", "jpg", "jpeg"}

def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT

def preprocess_image(pil_img: Image.Image) -> Image.Image:
    img_cv = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    denoised = cv2.fastNlMeansDenoising(thresh, None, 10, 7, 21)
    return Image.fromarray(denoised)

def extract_medical_values(text: str):
    result = {
        "sugar_level": None,
        "cholesterol_level": None,
        "sugar_unit": None,
        "cholesterol_unit": None
    }

    text = (text or "").upper()

    sugar_patterns = [
        r'(?:GLUCOSE|SUGAR|FBS|FASTING\s*GLUCOSE|RANDOM\s*GLUCOSE|HBA1C|A1C)\s*[:=\-]?\s*(\d+\.?\d*)\s*(MG/DL|MMOL/L|%)?',
        r'(?:BLOOD\s*SUGAR|BS|GLU|FBG)\s*[:=\-]?\s*(\d+\.?\d*)\s*(MG/DL|MMOL/L)?',
    ]

    cholesterol_patterns = [
        r'(?:TOTAL\s*)?(?:CHOLESTEROL|CHOL|TC)\s*[:=\-]?\s*(\d+\.?\d*)\s*(MG/DL|MMOL/L)?',
        r'(?:T\.?CHOLESTEROL|TCHOL)\s*[:=\-]?\s*(\d+\.?\d*)\s*(MG/DL|MMOL/L)?'
    ]

    for pattern in sugar_patterns:
        m = re.search(pattern, text)
        if m:
            result["sugar_level"] = float(m.group(1))
            result["sugar_unit"] = m.group(2) if m.group(2) else "mg/dL"
            break

    for pattern in cholesterol_patterns:
        m = re.search(pattern, text)
        if m:
            result["cholesterol_level"] = float(m.group(1))
            result["cholesterol_unit"] = m.group(2) if m.group(2) else "mg/dL"
            break

    return result

@app.get("/")
def root():
    return jsonify({"message": "Lab Report Reader API", "endpoints": {"/api/health": "GET", "/api/extract": "POST"}})

@app.get("/api/health")
def health():
    return {"ok": True}

@app.post("/api/extract")
def extract():
    if "file" not in request.files:
        return jsonify({"success": False, "error": "No file field found. Use form-data key: file"}), 400

    f = request.files["file"]
    if f.filename == "":
        return jsonify({"success": False, "error": "No file selected"}), 400

    if not allowed_file(f.filename):
        return jsonify({"success": False, "error": "Unsupported file type. Use png/jpg/jpeg"}), 400

    filename = secure_filename(f.filename)
    path = os.path.join(UPLOAD_DIR, filename)
    f.save(path)

    try:
        img = Image.open(path).convert("RGB")
        processed = preprocess_image(img)

        # OCR: you can tune config if needed
        try:
            ocr_text = pytesseract.image_to_string(processed)
        except pytesseract.TesseractNotFoundError:
            return jsonify({
                "success": False, 
                "error": "Tesseract OCR is not installed. Please install from: https://github.com/UB-Mannheim/tesseract/wiki"
            }), 500

        values = extract_medical_values(ocr_text)

        return jsonify({
            "success": True,
            "extracted_values": values,
            "raw_text": ocr_text
        })

    except Exception as e:
        return jsonify({"success": False, "error": f"Error: {str(e)}"}), 500

if __name__ == "__main__":
    # Run: python app.py
    app.run(host="0.0.0.0", port=5000, debug=True)

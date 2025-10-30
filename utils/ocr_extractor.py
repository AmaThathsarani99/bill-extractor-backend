import cv2
import pytesseract
import re
import fitz  # PyMuPDF
from datetime import datetime
import langid
import os

# --------- Tesseract Path (Windows) ---------
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
os.environ["TESSDATA_PREFIX"] = r"C:\Program Files\Tesseract-OCR\tessdata"  # ✅ ensure correct traineddata path


# --------- Image Preprocessing ---------
def preprocess_image(image_path):
    img = cv2.imread(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.convertScaleAbs(gray, alpha=1.3, beta=15)
    gray = cv2.GaussianBlur(gray, (3, 3), 0)
    gray = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 31, 15
    )
    return gray


# --------- OCR Execution ---------
def run_ocr(img, lang='sin+eng'):
    config = '--oem 3 --psm 6'
    text = pytesseract.image_to_string(img, lang=lang, config=config)
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    return text, lines


# --------- Sinhala Unicode Detection ---------
def is_sinhala(text):
    for ch in text:
        if '\u0d80' <= ch <= '\u0dff':
            return True
    return False


# --------- Language Detection ---------
def detect_language(text):
    try:
        if is_sinhala(text):
            return "Sinhala"
        lang, _ = langid.classify(text)
        if lang == "en":
            return "English"
        elif lang == "si":
            return "Sinhala"
        else:
            return lang
    except Exception:
        return "Unknown"


# --------- Extract Invoice Number ---------
def extract_invoice_no(text):
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    candidate_lines = []

    keywords = r'(Invoice|Inv\.?|Bill|Receipt|Invoice No|බිල්පත්|බිල්|ඉන්වොයිස්|පිටපත්)'
    for line in lines:
        if re.search(keywords, line, re.I):
            candidate_lines.append(line)

    pattern = r'\b[A-Za-z0-9]{3,20}(?:[-/][A-Za-z0-9]{1,10})*\b'
    invoice_candidates = []

    for cl in candidate_lines:
        matches = re.findall(pattern, cl)
        for m in matches:
            score = 0
            if re.search(r'[A-Za-z]', m) and re.search(r'\d', m):
                score += 2
            elif re.search(r'\d', m):
                score += 1
            invoice_candidates.append((m, score))

    if invoice_candidates:
        invoice_candidates.sort(key=lambda x: x[1], reverse=True)
        return invoice_candidates[0][0]

    matches = re.findall(pattern, text)
    if matches:
        for m in matches:
            if re.search(r'[A-Za-z]', m) and re.search(r'\d', m):
                return m
        return matches[0]

    return "Not Found"


# --------- Extract Total Amount ---------
def extract_total(text):
    pattern = r'(Total|Grand Total|Amount|Balance|Subtotal|මුළු එකතුව|මුදල|ගණන)\s*[:\-]?\s*([\d,]+\.?\d{0,2})'
    matches = re.findall(pattern, text, re.I)
    if matches:
        return matches[-1][1]

    amounts = re.findall(r'([\d,]+\.\d{2})', text)
    if amounts:
        return max(amounts, key=lambda x: float(x.replace(",", "")))

    return "Not Found"


# --------- Extract Date ---------
def extract_date(text):
    patterns = [
        r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b',
        r'\b(\d{4}[/-]\d{1,2}[/-]\d{1,2})\b',
        r'\b(\d{1,2}\s+[A-Za-z]{3,}\s+\d{2,4})\b',
        r'(දිනය[:\-]?\s*\d{1,2}[/-]\d{1,2}[/-]\d{2,4})'
    ]

    for p in patterns:
        matches = re.findall(p, text)
        if matches:
            for m in matches:
                clean = re.sub(r'[^0-9/.-]', '', m)
                try:
                    return datetime.strptime(clean.replace("-", "/"), '%d/%m/%Y').strftime('%Y-%m-%d')
                except:
                    try:
                        return datetime.strptime(clean, '%Y-%m-%d').strftime('%Y-%m-%d')
                    except:
                        return m
    return "Not Found"


# --------- PDF to Text (no Poppler) ---------
def extract_text_from_pdf(pdf_path):
    """Extract text directly from PDF using PyMuPDF."""
    text = ""
    try:
        with fitz.open(pdf_path) as pdf:
            for page in pdf:
                text += page.get_text("text") + "\n"
    except Exception as e:
        print(f"PDF extraction error: {e}")
    return text


# --------- Main Extraction ---------
def extract_bill_details(file_path, lang='sin+eng'):
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        print("📄 Processing PDF file...")
        full_text = extract_text_from_pdf(file_path)
    else:
        img = preprocess_image(file_path)
        full_text, _ = run_ocr(img, lang=lang)

    detected_lang = detect_language(full_text)
    invoice_no = extract_invoice_no(full_text)
    total_amount = extract_total(full_text)
    bill_date = extract_date(full_text)

    return {
        "Invoice Number": invoice_no,
        "Total Amount": total_amount,
        "Date": bill_date,
        "Detected Language": detected_lang,
        "Raw Text": full_text.strip()
    }


















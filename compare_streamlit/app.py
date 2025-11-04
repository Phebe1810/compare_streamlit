import streamlit as st
import tempfile
import os
import requests
from PyPDF2 import PdfReader
from docx import Document
from fpdf import FPDF

st.set_page_config(page_title="AI PDF/DOC Comparator", layout="wide")

# ===============================
# 🔑 CONFIG: Your OCR API Key
# ===============================
OCR_API_KEY = st.secrets["K83544100088957"]  # Replace with your key from ocr.space
OCR_API_URL = "https://api.ocr.space/parse/image"

# ===============================
# 📄 TEXT EXTRACTION HELPERS
# ===============================

def extract_text_from_pdf(pdf_file):
    reader = PdfReader(pdf_file)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text.strip()

def extract_text_from_docx(docx_file):
    doc = Document(docx_file)
    return "\n".join([p.text for p in doc.paragraphs])

def ocr_image_pdf(file_path):
    """Upload PDF to OCR.space API and return extracted text"""
    with open(file_path, 'rb') as f:
        payload = {
            'apikey': OCR_API_KEY,
            'language': 'eng',
            'OCREngine': 2
        }
        r = requests.post(OCR_API_URL, files={'file': f}, data=payload)
    result = r.json()
    if result.get("IsErroredOnProcessing"):
        return "[OCR Error] " + result.get("ErrorMessage", ["Unknown error"])[0]
    text = ""
    for parsed in result.get("ParsedResults", []):
        text += parsed.get("ParsedText", "")
    return text.strip()

def extract_text(file, is_image_based=False):
    suffix = os.path.splitext(file.name)[1].lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(file.read())
        tmp_path = tmp.name
    if suffix == ".pdf":
        return ocr_image_pdf(tmp_path) if is_image_based else extract_text_from_pdf(tmp_path)
    elif suffix in [".doc", ".docx"]:
        return extract_text_from_docx(tmp_path)
    return ""

# ===============================
# 🧠 TEXT COMPARISON
# ===============================

def compare_texts(text1, text2):
    t1, t2 = set(text1.split()), set(text2.split())
    missing = t1 - t2
    extra = t2 - t1
    mismatched = {w for w in t1 if w.lower() not in [x.lower() for x in t2]}
    return missing, extra, mismatched

# ===============================
# 🖥️ STREAMLIT UI
# ===============================

st.title("🧩 AI PDF/DOC Comparator (with Cloud OCR)")
st.write("Compare a text-based file with an image-based (scanned) PDF using OCR.Space API.")

col1, col2 = st.columns(2)

with col1:
    file1 = st.file_uploader("📄 Upload Text-Based File", type=["pdf", "docx"])
with col2:
    file2 = st.file_uploader("🖼️ Upload Image-Based File", type=["pdf", "docx"])

if st.button("🔍 Compare Files"):
    if not file1 or not file2:
        st.warning("Please upload both files!")
    else:
        with st.spinner("Extracting and comparing text... please wait ⏳"):
            text1 = extract_text(file1, is_image_based=False)
            text2 = extract_text(file2, is_image_based=True)

            missing, extra, mismatched = compare_texts(text1, text2)

        st.success("✅ Comparison complete!")

        st.subheader("🧾 Differences")
        st.markdown(f"**Missing in Image File:** {', '.join(list(missing)[:50])}")
        st.markdown(f"**Extra in Image File:** {', '.join(list(extra)[:50])}")
        st.markdown(f"**Mismatched Words:** {', '.join(list(mismatched)[:50])}")

        # Create downloadable PDF report
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=12)
        pdf.cell(200, 10, txt="Comparison Report", ln=True, align='C')
        pdf.multi_cell(0, 10, txt=f"\nMissing:\n{', '.join(missing)}")
        pdf.multi_cell(0, 10, txt=f"\nExtra:\n{', '.join(extra)}")
        pdf.multi_cell(0, 10, txt=f"\nMismatched:\n{', '.join(mismatched)}")

        output_path = "comparison_report.pdf"
        pdf.output(output_path)

        with open(output_path, "rb") as f:
            st.download_button(
                label="📥 Download Report as PDF",
                data=f,
                file_name="comparison_report.pdf",
                mime="application/pdf"
            )

st.markdown("---")
st.caption("Built with ❤️ using Streamlit + OCR.Space API")
import streamlit as st
import pandas as pd
import re
import docx
import PyPDF2
from sbert_ranker import SbertRanker

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="SBERT Resume Ranker",
    page_icon="🎯",
    layout="wide"
)

st.markdown("<h1 style='text-align:center'>🎯 SBERT Resume Ranker</h1>", unsafe_allow_html=True)

# ---------------- FILE READERS ----------------
def extract_text_from_pdf(file):
    reader = PyPDF2.PdfReader(file)
    text = ""
    for page in reader.pages:
        if page.extract_text():
            text += page.extract_text() + "\n"
    return text

def extract_text_from_docx(file):
    doc = docx.Document(file)
    text = []
    for p in doc.paragraphs:
        if p.text.strip():
            text.append(p.text)
    return "\n".join(text)

def extract_text(file):
    if file.type == "application/pdf":
        return extract_text_from_pdf(file)
    elif file.type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        return extract_text_from_docx(file)
    return ""

# ---------------- RESUME PARSER ----------------
def parse_resume_text(text):
    if not text.strip():
        return {"name": "Unknown", "skills": [], "experience": [], "resume_text": ""}

    # Name
    name_match = re.search(r'^([A-Z][a-z]+(?:\s[A-Z][a-z]+){0,2})', text)
    name = name_match.group(1) if name_match else "Unknown"

    # Skills section
    skills = []
    skills_block = re.search(
        r'(Skills|Skill Highlights|Technical Skills)(.*?)(Experience|Education|$)',
        text, re.I | re.S
    )
    if skills_block:
        skills = re.split(r'[•,\n]', skills_block.group(2))
        skills = [s.strip() for s in skills if len(s.strip()) > 2][:15]

    # Experience section
    experience = []
    exp_block = re.search(
        r'(Experience|Work Experience|Professional Experience)(.*?)(Education|Skills|$)',
        text, re.I | re.S
    )
    if exp_block:
        lines = exp_block.group(2).split("\n")
        experience = [l.strip() for l in lines if len(l.strip()) > 10][:5]

    # SBERT input (IMPORTANT)
    sbert_text = f"""
    Name: {name}
    Skills: {' '.join(skills)}
    Experience: {' '.join(experience)}
    {text}
    """

    return {
        "name": name,
        "skills": skills,
        "experience": experience,
        "resume_text": sbert_text[:3500]
    }

# ---------------- INIT SBERT ----------------
if "ranker" not in st.session_state:
    st.session_state.ranker = SbertRanker()

# ---------------- UI ----------------
uploaded_files = st.file_uploader(
    "📁 Upload Resumes (PDF / DOCX)",
    type=["pdf", "docx"],
    accept_multiple_files=True
)

job_desc = st.text_area("📋 Job Description", height=150)

if st.button("🚀 Rank Resumes", use_container_width=True):

    if not uploaded_files or not job_desc.strip():
        st.warning("Upload resumes and enter job description")
        st.stop()

    profiles = []

    for file in uploaded_files:
        text = extract_text(file)
        parsed = parse_resume_text(text)
        parsed["filename"] = file.name
        profiles.append(parsed)

    ranked = st.session_state.ranker.rank_resumes(profiles, job_desc)

    # ---------------- DISPLAY ----------------
    table = []
    for i, p in enumerate(ranked, 1):
        table.append({
            "Rank": i,
            "Name": p["name"],
            "Score (%)": f"{p['sbert_score']:.1f}",
            "Skills": ", ".join(p["skills"][:5]),
            "Experience": " | ".join(p["experience"][:2]),
            "File": p["filename"]
        })

    df = pd.DataFrame(table)
    st.dataframe(df, use_container_width=True)

    # ---------------- DOWNLOAD ----------------
    csv = df.to_csv(index=False)
    st.download_button(
        "💾 Download Results CSV",
        csv,
        "resume_ranking.csv",
        "text/csv"
    )

import streamlit as st
import pandas as pd

from parsing.file_readers import get_resume_lines
from parsing.rule_parser import build_profile_from_lines


def calculate_score(profile, required_skills, min_exp_jobs, degree_req):
    """Calculate candidate score based on parsed profile."""
    score = 0

    # Skills match (40%)
    profile_skills_text = " ".join(profile.get("skills", [])).lower()
    matched = 0
    for skill in required_skills:
        if skill and skill in profile_skills_text:
            matched += 1
    if required_skills:
        skills_score = (matched / len(required_skills)) * 40
    else:
        skills_score = 20
    score += min(40, skills_score)

    # Experience (30%) – use number of experience lines
    exp_count = len(profile.get("experience", []))
    # If exp_count >= min_exp_jobs → close to full points
    if min_exp_jobs > 0:
        exp_score = min(30, (exp_count / min_exp_jobs) * 30)
    else:
        exp_score = min(30, (exp_count / 5.0) * 30)
    score += exp_score

    # Education (20%)
    edu_text = " ".join(profile.get("education", [])).lower()
    edu_score = 0
    if "master" in edu_text or "msc" in edu_text:
        edu_score = 20
    elif "bachelor" in edu_text or "bsc" in edu_text or "bs " in edu_text:
        edu_score = 15
    elif "high school" in edu_text:
        edu_score = 8
    score += min(20, edu_score)

    # Completeness (10%)
    if profile.get("name", "").strip():
        score += 5
    if profile.get("email"):
        score += 5

    return round(score, 1)


# ==================== STREAMLIT UI ====================

st.set_page_config(page_title="Resume Analyzer", page_icon="📄", layout="wide")

st.title("📄 Resume Parser & Analyzer")
st.markdown("Upload multiple resumes → parse sections (skills, experience, education) → **rank candidates**.")


# ---- Job requirement input ----
st.subheader("🎯 Job Requirements (for scoring)")
col1, col2 = st.columns(2)

with col1:
    required_skills_input = st.text_input(
        "Required skills (comma separated)",
        "python, javascript, html, css"
    )
    required_skills = [s.strip().lower() for s in required_skills_input.split(",") if s.strip()]

with col2:
    min_exp_jobs = st.slider("Target minimum experience entries", 0, 15, 5)


# ---- Sidebar: file upload ----
st.sidebar.header("📁 Upload Resumes")
uploaded_files = st.sidebar.file_uploader(
    "Choose PDF or DOCX files",
    type=["pdf", "docx"],
    accept_multiple_files=True
)

if uploaded_files:
    st.sidebar.success(f"{len(uploaded_files)} file(s) selected")

    if st.sidebar.button("🚀 Analyze & Rank", type="primary"):
        profiles = []
        with st.spinner("Processing resumes..."):
            for file in uploaded_files:
                try:
                    lines = get_resume_lines(file)
                    profile = build_profile_from_lines(lines)
                    profile["file_name"] = file.name
                    profile["raw_lines"] = len(lines)
                    profiles.append(profile)
                except Exception as e:
                    st.error(f"Error processing {file.name}: {e}")

        # compute scores
        for p in profiles:
            p["score"] = calculate_score(p, required_skills, min_exp_jobs, degree_req="None")

        # sort by score descending
        profiles.sort(key=lambda x: x["score"], reverse=True)
        st.session_state.profiles = profiles

        st.success("Analysis complete!")


# ---- Show results ----
if "profiles" in st.session_state:
    profiles = st.session_state.profiles

    st.subheader("🏆 Ranked Candidates")

    # summary table
    rows = []
    for idx, p in enumerate(profiles, start=1):
        rows.append({
            "Rank": idx,
            "Score": f"{p['score']}%",
            "File": p.get("file_name", ""),
            "Name": p.get("name", "")[:40],
            "Email": p.get("email", "") or "Not found",
            "Skills lines": len(p.get("skills", [])),
            "Experience lines": len(p.get("experience", [])),
            "Education lines": len(p.get("education", [])),
        })

    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True)

    st.subheader("📋 Detailed Profiles")

    for idx, p in enumerate(profiles, start=1):
        with st.expander(f"#{idx} {p.get('file_name', '')}  —  Score: {p['score']}%"):
            c1, c2, c3 = st.columns(3)
            with c1:
                st.markdown("**Basic Info**")
                st.write("Name:", p.get("name", ""))
                st.write("Email:", p.get("email", "") or "Not found")
                st.write("Phone:", p.get("phone", "") or "Not found")
                st.write("Total lines parsed:", p.get("raw_lines", 0))

            with c2:
                st.markdown("**Skills / Expertise**")
                if p.get("skills"):
                    for line in p["skills"]:
                        st.write("•", line)
                else:
                    st.info("No skills detected")

            with c3:
                st.markdown("**Experience**")
                if p.get("experience"):
                    for line in p["experience"]:
                        st.write("•", line)
                else:
                    st.info("No experience detected")

            st.markdown("**Education**")
            if p.get("education"):
                for line in p["education"]:
                    st.write("•", line)
            else:
                st.info("No education detected")

            if p.get("projects"):
                st.markdown("**Projects**")
                for line in p["projects"]:
                    st.write("•", line)

st.sidebar.markdown("---")
st.sidebar.caption("Streamlit resume analyzer using rule‑based + line classification.")

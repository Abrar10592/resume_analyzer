import streamlit as st
import torch
from sentence_transformers import SentenceTransformer, util

class SbertRanker:
    def __init__(self, model_name="all-MiniLM-L6-v2"):
        st.info(f"🔄 Loading SBERT model: {model_name}")
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = SentenceTransformer(model_name).to(self.device)
        st.success("✅ SBERT model loaded")

    def preprocess(self, text: str) -> str:
        text = text.replace("\n", " ").strip()
        return text[:3500]

    def rank_resumes(self, profiles, job_desc):
        if not profiles or not job_desc:
            return []

        jd = self.preprocess(job_desc)
        resume_texts = [self.preprocess(p["resume_text"]) for p in profiles]

        with torch.no_grad():
            jd_emb = self.model.encode(jd, convert_to_tensor=True, device=self.device)
            res_emb = self.model.encode(resume_texts, convert_to_tensor=True, device=self.device)

        scores = util.cos_sim(jd_emb, res_emb)[0].cpu().numpy()

        for i, p in enumerate(profiles):
            p["sbert_score"] = max(0, min(100, (scores[i] + 1) * 50))

        return sorted(profiles, key=lambda x: x["sbert_score"], reverse=True)

import spacy
import re
from typing import Dict, List

nlp = spacy.load("en_core_web_sm")

SECTION_KEYWORDS = {
    "skills": ["skills", "abilities", "proficient", "expertise", "knowledge", "competencies"],
    "experience": ["experience", "work", "job", "position", "employment", "intern", "bartender", "waiter", "engineer"],
    "education": ["education", "degree", "bachelor", "master", "university", "school", "college"],
    "projects": ["projects", "portfolio", "behance", "github"]
}

def classify_with_nlp(line: str) -> str:
    """Use spaCy for better classification"""
    doc = nlp(line.lower())
    
    # Check keywords
    line_lower = line.lower()
    for category, keywords in SECTION_KEYWORDS.items():
        if any(keyword in line_lower for keyword in keywords):
            return category
    
    # NLP entity hints
    for ent in doc.ents:
        if ent.label_ in ["ORG", "PERSON"]:
            return "experience"
        if ent.label_ in ["DATE", "CARDINAL"] and "20" in ent.text:
            return "experience"
    
    # Fallback to length/content patterns
    words = line.split()
    if len(words) > 3 and any(word.isupper() for word in words[:2]):
        return "skills"  # Title case skills list
    return "other"

def build_profile_from_lines(lines: List[str]) -> Dict:
    """AI-powered profile extraction"""
    profile = {
        "file_name": "",
        "name": lines[0] if lines else "",
        "email": "",
        "phone": "",
        "skills": [],
        "experience": [],
        "education": [],
        "projects": [],
        "other": [],
        "raw_lines": len(lines)
    }
    
    current_category = "other"
    
    for line in lines:
        # Extract contacts
        if not profile["email"]:
            import re
            email_match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-z]{2,}", line)
            if email_match:
                profile["email"] = email_match.group()
        
        if not profile["phone"]:
            phone_match = re.search(r"1\s*970\s*333-3833|[\d\-\s\(\)]{10,}", line)
            if phone_match:
                profile["phone"] = phone_match.group()
        
        # Classify line
        category = classify_with_nlp(line)
        if category != current_category and category != "other":
            current_category = category
        
        # Assign to category
        if category == "skills" or current_category == "skills":
            profile["skills"].append(line.strip())
        elif category == "experience" or current_category == "experience":
            profile["experience"].append(line.strip())
        elif category == "education" or current_category == "education":
            profile["education"].append(line.strip())
        elif category == "projects":
            profile["projects"].append(line.strip())
        else:
            profile["other"].append(line.strip())
    
    return profile

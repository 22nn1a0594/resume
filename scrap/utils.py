# utils.py (or add to existing if created earlier)
import os
import re
import PyPDF2
import docx
from keybert import KeyBERT
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from difflib import SequenceMatcher
import docx2txt
from sklearn.feature_extraction.text import TfidfVectorizer

kw_model = KeyBERT()
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

def read_resume_file(file):
    ext = os.path.splitext(file.name)[1].lower()
    text = ""
    if ext == ".pdf":
        pdf_reader = PyPDF2.PdfReader(file)
        for page in pdf_reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text
    elif ext == ".docx":
        doc = docx.Document(file)
        text = "\n".join([para.text for para in doc.paragraphs])
    elif ext == ".txt":
        text = file.read().decode('utf-8')
    return text.lower()

def extract_keywords_from_jd(jd_text, top_n=15):
    tfidf = TfidfVectorizer(stop_words='english', max_features=top_n)
    tfidf_matrix = tfidf.fit_transform([jd_text])
    keywords = tfidf.get_feature_names_out()
    return list(keywords)
def extract_keywords(text, top_n=10):
    keywords = kw_model.extract_keywords(
        text,
        keyphrase_ngram_range=(1, 2),
        stop_words='english',
        top_n=top_n
    )
    return [kw for kw, _ in keywords]

def get_similarity(resume_text, jd_text):
    if not resume_text.strip() or not jd_text.strip():
        return 0.0
    resume_emb = embedding_model.encode(resume_text)
    jd_emb = embedding_model.encode(jd_text)
    sim = cosine_similarity([resume_emb], [jd_emb])[0][0]
    return round(sim * 100, 2)

def process_resume_against_job(resume_text, job):
    jd_text = job.get('description', '')
    jd_keywords = extract_keywords(jd_text)
    resume_keywords = extract_keywords(resume_text)

    # Basic experience detection (simplified for demo)
    resume_exp = 0
    exp_match = re.search(r'(\d+)\s*(?:\+)?\s*(?:years?|yrs?)\s*(?:of)?\s*experience', resume_text)
    if exp_match:
        resume_exp = int(exp_match.group(1))

    jd_exp_required = 0
    jd_exp_match = re.search(r'(\d+)\s*(?:\+)?\s*(?:years?|yrs?)\s*(?:of)?\s*experience', jd_text)
    if jd_exp_match:
        jd_exp_required = int(jd_exp_match.group(1))

    score = get_similarity(resume_text, jd_text)

    grammar_score = 85  # Placeholder
    format_score = 80   # Placeholder

    suggestions = suggest_improvements(
        resume_text=resume_text,
        jd_text=jd_text,
        jd_keywords=jd_keywords,
        resume_keywords=resume_keywords,
        resume_exp=resume_exp,
        jd_exp_required=jd_exp_required,
        grammar_score=grammar_score,
        format_score=format_score,
    )

    return score, suggestions
def extract_apply_link(description):
    """
    Extracts the link following the keyword 'Apply:' (case-insensitive).
    If not found, falls back to the last HTTP/HTTPS link in the description.
    """
    apply_match = re.search(r'Apply:\s*(https?://[^\s]+)', description, re.IGNORECASE)
    if apply_match:
        return apply_match.group(1)

    # Fallback: Try to find the last link in case 'Apply:' is missing
    all_links = re.findall(r'(https?://[^\s]+)', description)
    return all_links[-1] if all_links else None


def suggest_improvements(resume_text, jd_text, jd_keywords, resume_keywords, resume_exp, jd_exp_required, grammar_score, format_score):
    suggestions = []

    # 1. Keyword Suggestions
    missing_keywords = [kw for kw in jd_keywords if kw.lower() not in resume_text.lower()]
    if missing_keywords:
        suggestions.append(f"Add missing keywords: {', '.join(missing_keywords[:10])}")

    # 2. Experience Suggestions
    if jd_exp_required > resume_exp:
        suggestions.append(f"You have {resume_exp} years of experience, but the job requires {jd_exp_required}. Consider elaborating on any relevant freelance, internship, or academic projects.")

    # 3. Education Suggestions
    if not re.search(r"\b(bachelor|master|b\.tech|bsc|msc|mca|b\.e)\b", resume_text.lower()):
        suggestions.append("Add your education qualification. Mention degree like B.Tech, B.Sc, M.Tech if applicable.")

    # 4. Grammar Suggestions
    if grammar_score < 80:
        suggestions.append("Improve grammar and sentence structure. Use tools like Grammarly or Hemingway.")

    # 5. Format Suggestions
    if format_score < 80:
        suggestions.append("Improve formatting: Add bullet points, dates for jobs, links to GitHub/LinkedIn, and use consistent section headings.")

    # 6. Resume Length
    word_count = len(resume_text.split())
    if word_count < 100:
        suggestions.append("Your resume seems too short. Try expanding on skills, achievements, and projects.")
    elif word_count > 800:
        suggestions.append("Resume is lengthy. Focus on concise points under each job entry.")

    return suggestions

def extract_text_and_email(file_path):
    text = ""
    if file_path.endswith('.pdf'):
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text
    elif file_path.endswith('.docx'):
        text = docx2txt.process(file_path)

    # Extract email using regex
    email_match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-z]{2,}", text)
    email = email_match.group(0) if email_match else None

    return text, email

def calculate_ats_score(text,keywords):
    # Keyword match logic (acts like an ML model)
    score = sum([1 for kw in keywords if kw.lower() in text.lower()])
    return (score / len(keywords))*100

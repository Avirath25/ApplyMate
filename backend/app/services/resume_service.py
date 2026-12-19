import io
import re
from typing import Any, Dict, List

from docx import Document as DocxDocument
from pypdf import PdfReader

PROGRAMMING_LANGUAGES = [
    "Python", "Java", "C++", "C", "JavaScript", "TypeScript", "Go", "Rust", "Kotlin", "Swift", "SQL",
]
FRAMEWORKS = [
    "React", "Angular", "Vue", "Next.js", "Node.js", "Express", "FastAPI", "Django", "Flask",
    "Spring Boot", "Tailwind", "TensorFlow", "PyTorch",
]
DATABASES_AND_TOOLS = [
    "MongoDB", "PostgreSQL", "MySQL", "Redis", "Docker", "Kubernetes", "AWS", "GCP", "Azure",
    "Git", "Linux", "Selenium", "Playwright", "REST API", "GraphQL", "Pandas", "NumPy",
]

COMMON_SKILLS = PROGRAMMING_LANGUAGES + FRAMEWORKS + DATABASES_AND_TOOLS + [
    "HTML", "CSS", "Machine Learning", "Deep Learning",
]


def extract_text_from_bytes(content: bytes, filename: str) -> str:
    lower = filename.lower()
    try:
        if lower.endswith(".pdf"):
            reader = PdfReader(io.BytesIO(content))
            return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
        if lower.endswith(".docx"):
            doc = DocxDocument(io.BytesIO(content))
            return "\n".join(p.text for p in doc.paragraphs if p.text).strip()
        if lower.endswith(".txt"):
            return content.decode("utf-8", errors="ignore").strip()
    except Exception:
        return ""
    return ""


def parse_resume_text(text: str) -> Dict[str, Any]:
    """Extract structured candidate fields from resume text for user verification."""
    if not text:
        return {
            "name": None,
            "email": None,
            "phone": None,
            "date_of_birth": None,
            "city": None,
            "usn": None,
            "college_name": None,
            "degree": None,
            "branch": None,
            "graduation_year": None,
            "cgpa": None,
            "tenth_marks": None,
            "twelfth_marks": None,
            "linkedin_url": None,
            "github_url": None,
            "skills": [],
            "programming_languages": [],
            "frameworks": [],
            "databases": [],
            "projects": [],
            "certifications": [],
            "education_hints": [],
            "raw_preview": "",
        }

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    first_line = lines[0] if lines else None
    name_guess = first_line if (first_line and len(first_line.split()) <= 5 and "@" not in first_line) else None

    email_match = re.search(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", text)
    phone_match = re.search(r"(\+?\d{1,3}[\s-]?)?(\d{10}|\d{5}[\s-]\d{5})", text)
    dob_match = re.search(r"(?:dob|date\s*of\s*birth|born)\s*[:\-]?\s*(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}|\d{4}[/\-]\d{1,2}[/\-]\d{1,2})", text, re.IGNORECASE)
    usn_match = re.search(r"(?:usn|reg(?:istration)?\s*(?:no|number|id)|roll\s*(?:no|number))\s*[:\-]?\s*([A-Z0-9]{6,15})", text, re.IGNORECASE)
    cgpa_match = re.search(r"(?:cgpa|gpa)\s*[:\-]?\s*(\d(?:\.\d{1,2})?)(?:\s*/\s*10)?", text, re.IGNORECASE)
    grad_match = re.search(r"(?:graduation|passing\s*year|batch|20\d{2}\s*[-–]\s*(20\d{2}))|\b(202[4-9]|2030)\b", text, re.IGNORECASE)
    tenth_match = re.search(r"(?:10th|tenth|sslc|ssc)[^\n]{0,50}?(\d{2}(?:\.\d{1,2})?\s*%|\d\.\d{1,2})", text, re.IGNORECASE)
    twelfth_match = re.search(r"(?:12th|twelfth|puc|pu|hsc|diploma)[^\n]{0,50}?(\d{2}(?:\.\d{1,2})?\s*%?)", text, re.IGNORECASE)

    degree_match = re.search(r"\b(B\.?E\.?|B\.?Tech|M\.?Tech|MCA|BCA|B\.?Sc|M\.?Sc|MBA)\b", text, re.IGNORECASE)
    branch_match = re.search(
        r"\b(Computer Science(?: and Engineering)?|Information Science(?: and Engineering)?|Electronics and Communication|CSE|ISE|ECE|EEE|AI/?ML|Data Science|Mechanical Engineering)\b",
        text,
        re.IGNORECASE,
    )
    college_line = next(
        (ln for ln in lines if any(k in ln.lower() for k in ["college", "institute of technology", "university"])),
        None,
    )

    linkedin_match = re.search(r"https?://(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+/?", text, re.IGNORECASE)
    github_match = re.search(r"https?://(?:www\.)?github\.com/[A-Za-z0-9_-]+/?", text, re.IGNORECASE)

    found_skills: List[str] = []
    lower_text = text.lower()
    for skill in COMMON_SKILLS:
        pattern = r"\b" + re.escape(skill.lower()) + r"\b"
        if re.search(pattern, lower_text):
            found_skills.append(skill)

    found_langs = [s for s in found_skills if s in PROGRAMMING_LANGUAGES]
    found_frameworks = [s for s in found_skills if s in FRAMEWORKS]
    found_databases = [s for s in found_skills if s in DATABASES_AND_TOOLS]

    # Extract Projects and Certifications sections if present
    projects: List[Dict[str, Any]] = []
    certifications: List[Dict[str, str]] = []
    section = None
    for ln in lines:
        low = ln.lower().strip(": ")
        if low in {"projects", "academic projects", "personal projects", "key projects"}:
            section = "projects"
            continue
        if low in {"certifications", "certificates", "licenses & certifications"}:
            section = "certifications"
            continue
        if low in {"education", "skills", "technical skills", "experience", "internships", "achievements", "summary", "objective"}:
            section = None
            continue

        if section == "projects" and len(projects) <= 5:
            clean_ln = ln.lstrip("•-*▪● ").strip()
            if not clean_ln:
                continue
            tech_match = re.match(r"^(?:technologies|tech\s*stack|tools|stack|built\s*with)\s*[:\-]\s*(.+)$", clean_ln, re.IGNORECASE)
            if tech_match and projects:
                stack = [t.strip() for t in tech_match.group(1).split(",") if t.strip()]
                projects[-1]["tech_stack"].extend(stack)
                continue
            # If it's a bulleted sentence / description for the current project
            is_bullet_desc = ln.startswith(("•", "-", "*", "▪", "●")) or clean_ln.endswith(".") or len(clean_ln) > 95
            if is_bullet_desc and projects:
                prev_desc = projects[-1]["description"]
                projects[-1]["description"] = f"{prev_desc} {clean_ln}".strip() if prev_desc else clean_ln
                continue
            if len(projects) < 5 and len(clean_ln) >= 4:
                projects.append({
                    "title": clean_ln[:100],
                    "tech_stack": [],
                    "description": "",
                })
        elif section == "certifications" and len(certifications) < 5:
            clean_ln = ln.lstrip("•-* ").strip()
            if len(clean_ln) >= 4:
                parts = re.split(r"\s*[-–|]\s*", clean_ln, maxsplit=1)
                certifications.append({"name": parts[0][:100], "issuer": parts[1][:80] if len(parts) > 1 else "Verified"})

    edu_hints = [
        ln for ln in lines
        if any(k in ln.lower() for k in ["b.e", "b.tech", "bachelor", "master", "cgpa", "university", "college", "10th", "12th", "puc", "sslc"])
    ][:5]

    grad_year = None
    if grad_match:
        grad_str = grad_match.group(1) or grad_match.group(2)
        if grad_str and grad_str.isdigit():
            grad_year = int(grad_str)

    return {
        "name": name_guess,
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0).strip() if phone_match else None,
        "date_of_birth": dob_match.group(1) if dob_match else None,
        "city": None,
        "usn": usn_match.group(1).upper() if usn_match else None,
        "college_name": college_line[:120] if college_line else None,
        "degree": degree_match.group(1) if degree_match else None,
        "branch": branch_match.group(1) if branch_match else None,
        "graduation_year": grad_year,
        "cgpa": float(cgpa_match.group(1)) if cgpa_match else None,
        "tenth_marks": tenth_match.group(1).replace("%", "").strip() if tenth_match else None,
        "twelfth_marks": float(twelfth_match.group(1).replace("%", "").strip()) if twelfth_match and twelfth_match.group(1).replace("%", "").replace(".", "", 1).strip().isdigit() else None,
        "linkedin_url": linkedin_match.group(0) if linkedin_match else None,
        "github_url": github_match.group(0) if github_match else None,
        "skills": found_skills,
        "programming_languages": found_langs,
        "frameworks": found_frameworks,
        "databases": found_databases,
        "projects": projects,
        "certifications": certifications,
        "education_hints": edu_hints,
        "raw_preview": text[:1000],
    }

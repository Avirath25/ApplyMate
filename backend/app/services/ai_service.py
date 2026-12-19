import json
import re
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings
from app.services.autofill_service import flatten_profile_for_autofill
from app.services.profile_service import calculate_profile_completion
from app.services.resume_service import COMMON_SKILLS


async def call_configured_llm(system_prompt: str, user_prompt: str) -> Optional[str]:
    """Optional external LLM call when AI_PROVIDER is configured; returns None otherwise."""
    settings = get_settings()
    provider = (settings.AI_PROVIDER or "none").lower()

    if provider == "openai" and settings.OPENAI_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                    json={
                        "model": settings.OPENAI_MODEL,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": 0.2,
                    },
                )
                if resp.status_code == 200:
                    return resp.json()["choices"][0]["message"]["content"]
        except Exception:
            return None

    if provider == "gemini" and settings.GEMINI_API_KEY:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    url,
                    json={
                        "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
                    },
                )
                if resp.status_code == 200:
                    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            return None

    return None


def extract_opportunity_details(url: str, page_title: str, text: str) -> Dict[str, Any]:
    """Rule-based + pattern extraction of job/placement opportunity details."""
    lower = text.lower()
    cgpa_match = re.search(r"(?:cgpa|gpa)\s*(?:>=|>|above|min(?:imum)?|of)?\s*[:\-]?\s*(\d(?:\.\d{1,2})?)", lower)
    backlog_match = re.search(r"(no\s+active\s+backlogs|0\s+backlogs|zero\s+backlogs|max(?:imum)?\s*(\d+)\s*backlogs)", lower)
    grad_year_match = re.search(r"\b(202[4-9]|2030)\b", text)
    salary_match = re.search(r"(\d+(?:\.\d+)?\s*(?:LPA|lpa|CTC|ctc|per\s*month|/month|INR|₹))", text)

    found_skills = [
        skill for skill in COMMON_SKILLS
        if re.search(r"\b" + re.escape(skill.lower()) + r"\b", lower)
    ]

    branches = []
    for br in ["CSE", "ISE", "ECE", "EEE", "ME", "AI/ML", "Data Science", "Computer Science", "Information Science"]:
        if re.search(r"\b" + re.escape(br.lower()) + r"\b", lower):
            branches.append(br)

    company_guess = page_title.split("-")[0].split("|")[0].strip() if page_title else "Opportunity"
    if len(company_guess) > 60:
        company_guess = company_guess[:60]

    max_backlogs = None
    if backlog_match:
        if "no " in backlog_match.group(0) or "0 " in backlog_match.group(0) or "zero" in backlog_match.group(0):
            max_backlogs = 0
        elif backlog_match.group(2):
            max_backlogs = int(backlog_match.group(2))

    return {
        "company_name": company_guess or "Unknown Company",
        "job_title": page_title[:100] if page_title else "Placement Opportunity",
        "application_url": url,
        "min_cgpa": float(cgpa_match.group(1)) if cgpa_match else None,
        "max_backlogs": max_backlogs,
        "graduation_year": int(grad_year_match.group(1)) if grad_year_match else None,
        "eligible_branches": branches,
        "required_skills": found_skills[:12],
        "salary_stipend": salary_match.group(1) if salary_match else None,
        "job_description": text[:1500].strip(),
    }


def check_student_eligibility(opportunity: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, Any]:
    """Compare opportunity requirements against student profile without fabricating or guessing."""
    academic = profile.get("academic", {})
    reasons: List[str] = []
    missing_info: List[str] = []
    not_eligible_reasons: List[str] = []

    min_cgpa = opportunity.get("min_cgpa")
    if min_cgpa is not None:
        student_cgpa = academic.get("cgpa")
        if student_cgpa is None:
            missing_info.append(f"CGPA is required (minimum {min_cgpa}), but not saved in your profile.")
        elif float(student_cgpa) < float(min_cgpa):
            not_eligible_reasons.append(f"Your CGPA ({student_cgpa}) is below the minimum requirement ({min_cgpa}).")
        else:
            reasons.append(f"CGPA requirement met ({student_cgpa} >= {min_cgpa}).")

    max_backlogs = opportunity.get("max_backlogs")
    if max_backlogs is not None:
        active_backlogs = academic.get("active_backlogs")
        if active_backlogs is None:
            missing_info.append("Active backlogs count is not saved in your profile.")
        elif int(active_backlogs) > int(max_backlogs):
            not_eligible_reasons.append(f"Active backlogs ({active_backlogs}) exceed allowed maximum ({max_backlogs}).")
        else:
            reasons.append(f"Backlog requirement met ({active_backlogs} <= {max_backlogs}).")

    req_year = opportunity.get("graduation_year")
    if req_year is not None:
        student_year = academic.get("graduation_year")
        if student_year is None:
            missing_info.append(f"Graduation year ({req_year}) could not be verified — missing in profile.")
        elif int(student_year) != int(req_year):
            not_eligible_reasons.append(f"Target batch is {req_year}, but your graduation year is {student_year}.")
        else:
            reasons.append(f"Graduation year matches ({student_year}).")

    if not_eligible_reasons:
        status = "Not eligible"
        reasons = not_eligible_reasons + reasons
    elif missing_info and not reasons:
        status = "Insufficient information"
        reasons = missing_info
    elif missing_info:
        status = "Possibly eligible"
        reasons = reasons + missing_info
    elif not reasons:
        status = "Insufficient information"
        reasons = ["No explicit eligibility criteria (CGPA/backlogs/batch) were detected in this opportunity."]
    else:
        status = "Eligible"

    return {
        "status": status,
        "reasons": reasons,
        "missing_info": missing_info,
    }


REQUEST_FIELD_PATTERNS = [
    ("full_name", "Name", [r"\bname\b", r"\bfull\s*name\b"]),
    ("usn", "USN", [r"\busn\b", r"\buniversity\s*seat\b", r"\breg(?:istration)?\s*(?:no|number|id)\b", r"\broll\s*no\b"]),
    ("email", "Email", [r"\be-?mail\b"]),
    ("primary_mobile", "Mobile Number", [r"\bmobile\b", r"\bphone\b", r"\bcontact\b"]),
    ("branch", "Branch", [r"\bbranch\b", r"\bdepartment\b", r"\bstream\b"]),
    ("college_name", "College", [r"\bcollege\b", r"\binstitution\b"]),
    ("cgpa", "CGPA", [r"\bcgpa\b", r"\bgpa\b"]),
    ("percentage", "Percentage", [r"\bpercentage\b"]),
    ("graduation_year", "Graduation Year", [r"\bgraduation\s*year\b", r"\bpassing\s*year\b", r"\bbatch\b"]),
    ("active_backlogs", "Active Backlogs", [r"\bbacklog\b"]),
    ("skills", "Skills", [r"\bskills\b"]),
    ("linkedin_url", "LinkedIn Profile", [r"\blinkedin\b"]),
    ("github_url", "GitHub Profile", [r"\bgithub\b"]),
    ("resume", "Resume", [r"\bresume\b", r"\bcv\b"]),
]


def analyze_placement_message(message_text: str) -> Dict[str, Any]:
    lower = message_text.lower()
    requested = []
    for key, label, patterns in REQUEST_FIELD_PATTERNS:
        if any(re.search(pat, lower) for pat in patterns):
            requested.append({"key": key, "label": label})

    links = re.findall(r"https?://[^\s<>\"']+", message_text)
    cgpa_match = re.search(r"(?:cgpa|gpa)\s*(?:above|>=|>|min(?:imum)?|of)?\s*(\d(?:\.\d{1,2})?)", lower)
    no_backlogs = bool(re.search(r"(no\s+active\s+backlogs|0\s+backlogs|zero\s+backlogs)", lower))
    deadline_match = re.search(r"(?:deadline|last\s*date|submit\s*by|before)\s*[:\-]?\s*([A-Za-z0-9,\s/\-]+)", message_text, re.IGNORECASE)

    return {
        "requested_fields": requested,
        "links": links,
        "min_cgpa": float(cgpa_match.group(1)) if cgpa_match else None,
        "max_backlogs": 0 if no_backlogs else None,
        "deadline_hint": deadline_match.group(1).strip()[:60] if deadline_match else None,
    }


def generate_message_response(
    requested_fields: List[Dict[str, str]],
    profile: Dict[str, Any],
    default_resume: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    flat = flatten_profile_for_autofill(profile, default_resume)
    lines: List[str] = []
    missing: List[str] = []

    for item in requested_fields:
        key = item["key"]
        label = item["label"]
        val = flat.get(key)
        if val is None or (isinstance(val, str) and not val.strip()):
            lines.append(f"{label}: Information not available in your profile.")
            missing.append(label)
        else:
            if key == "resume" and default_resume:
                lines.append(f"{label}: {default_resume.get('original_filename')} ({default_resume.get('label', 'Resume')})")
            else:
                lines.append(f"{label}: {val}")

    return {
        "response_text": "\n".join(lines),
        "missing_fields": missing,
    }


async def answer_student_assistant(
    question: str,
    profile: Dict[str, Any],
    default_resume: Optional[Dict[str, Any]],
    applications_count: int,
    resumes_count: int,
    projects: Optional[List[Dict[str, Any]]] = None,
    certifications: Optional[List[Dict[str, Any]]] = None,
    applications: Optional[List[Dict[str, Any]]] = None,
    inbox_opportunities: Optional[List[Dict[str, Any]]] = None,
) -> str:
    q = question.lower().strip()
    flat = flatten_profile_for_autofill(profile, default_resume)
    projects = projects or []
    certifications = certifications or []
    applications = applications or []
    inbox_opportunities = inbox_opportunities or []

    if any(k in q for k in ["project", "projet", "projets", "projects"]):
        if not projects:
            return "You haven't added any projects to your profile yet. Add them under My Profile → Skills & Experience."
        lines = ["Your Saved Projects:"]
        for i, p in enumerate(projects, 1):
            tech = ", ".join(p.get("tech_stack") or [])
            desc = p.get("description") or ""
            lines.append(f"{i}. {p.get('title')}" + (f" ({tech})" if tech else "") + (f" — {desc}" if desc else ""))
        return "\n".join(lines)

    if any(k in q for k in ["certif", "certificate", "certification"]):
        if not certifications:
            return "You haven't added any certifications yet."
        return "Your Certifications:\n" + "\n".join(
            f"• {c.get('name')} — {c.get('issuer')}" for c in certifications
        )

    if any(k in q for k in ["10th", "12th", "pu", "puc", "sslc", "marks", "percentage"]):
        parts = []
        if flat.get("tenth_marks") is not None:
            parts.append(f"10th Marks: {flat['tenth_marks']}%")
        if flat.get("twelfth_marks") is not None:
            parts.append(f"12th / PU Marks: {flat['twelfth_marks']}%")
        if flat.get("cgpa") is not None:
            parts.append(f"Degree CGPA: {flat['cgpa']}")
        if flat.get("percentage") is not None:
            parts.append(f"Degree Percentage: {flat['percentage']}%")
        return "\n".join(parts) if parts else "No 10th, 12th/PU, or degree marks saved yet."

    if any(k in q for k in ["cgpa", "gpa"]):
        val = flat.get("cgpa")
        return f"Your saved CGPA is {val}." if val is not None else "CGPA is not saved in your profile yet."

    if "usn" in q or "registration" in q or "roll" in q:
        val = flat.get("usn")
        return f"Your saved USN is {val}." if val else "USN is not saved in your profile yet."

    if "graduation" in q or "passing year" in q or "batch" in q:
        val = flat.get("graduation_year")
        return f"Your graduation year is {val}." if val else "Graduation year is not saved in your profile yet."

    if any(k in q for k in ["skill", "tech", "language", "framework", "stack"]):
        val = flat.get("skills")
        return f"Your saved skills: {val}." if val else "You haven't added technical skills to your profile yet."

    if any(k in q for k in ["linkedin", "github", "portfolio", "leetcode", "hackerrank", "link"]):
        links = [
            f"{lbl}: {flat[k]}"
            for k, lbl in [
                ("linkedin_url", "LinkedIn"),
                ("github_url", "GitHub"),
                ("portfolio_url", "Portfolio"),
                ("leetcode_url", "LeetCode"),
                ("hackerrank_url", "HackerRank"),
            ]
            if flat.get(k)
        ]
        return "Your Online Profiles:\n" + "\n".join(links) if links else "No online profile links saved yet."

    if any(k in q for k in ["email", "phone", "mobile", "contact", "address", "dob", "birth"]):
        parts = [
            f"{lbl}: {flat[k]}"
            for k, lbl in [
                ("full_name", "Name"),
                ("email", "Email"),
                ("primary_mobile", "Mobile"),
                ("date_of_birth", "DOB"),
                ("city", "City"),
                ("current_address", "Address"),
            ]
            if flat.get(k)
        ]
        return "Your Contact Details:\n" + "\n".join(parts) if parts else "No contact details saved yet."

    if any(k in q for k in ["application", "applied", "tracker", "interview", "deadline"]):
        if not applications:
            return "You haven't tracked any applications yet. Use Smart Placement Inbox or My Applications to track one."
        lines = [f"You have {len(applications)} tracked application(s):"]
        for a in applications[:8]:
            dl = f" (Deadline: {a['deadline']})" if a.get("deadline") else ""
            lines.append(f"• {a.get('company_name')} — {a.get('job_title')} [{a.get('status')}]{dl}")
        return "\n".join(lines)

    if any(k in q for k in ["eligib", "inbox", "opportunit", "company", "companies"]):
        if not inbox_opportunities:
            return "Your Smart Placement Inbox has no saved opportunities yet. Paste or share one to check eligibility!"
        lines = [f"Smart Placement Inbox ({len(inbox_opportunities)} opportunity(ies)):"]
        for o in inbox_opportunities[:8]:
            st = (o.get("eligibility_result") or {}).get("status", "Unknown")
            lines.append(f"• {o.get('company_name')} — {o.get('job_title')}: {st}")
        return "\n".join(lines)

    if "resume" in q:
        if default_resume:
            return f"Your default resume is '{default_resume.get('original_filename')}' (Label: {default_resume.get('label')})."
        return "You haven't uploaded any resume yet. Go to Resume & Documents to upload one."

    if "missing" in q or "completion" in q or "complete" in q:
        comp = calculate_profile_completion(profile, projects_count=len(projects), resumes_count=resumes_count)
        missing_labels = [m["label"] for m in comp["missing_fields"]]
        if not missing_labels:
            return f"Your profile is {comp['completion_percentage']}% complete with all key fields filled!"
        return (
            f"Your profile is {comp['completion_percentage']}% complete. "
            f"Missing details: {', '.join(missing_labels[:8])}."
        )

    if "academic" in q:
        parts = []
        for k, lbl in [("college_name", "College"), ("degree", "Degree"), ("branch", "Branch"), ("usn", "USN"), ("cgpa", "CGPA"), ("graduation_year", "Graduation Year")]:
            if flat.get(k) is not None:
                parts.append(f"{lbl}: {flat[k]}")
        return "Academic Details:\n" + "\n".join(parts) if parts else "No academic details saved yet."

    if any(k in q for k in ["prepare", "placement info", "summary", "everything", "full profile", "about me"]):
        fields = [
            {"key": "full_name", "label": "Name"},
            {"key": "usn", "label": "USN"},
            {"key": "email", "label": "Email"},
            {"key": "primary_mobile", "label": "Mobile"},
            {"key": "branch", "label": "Branch"},
            {"key": "cgpa", "label": "CGPA"},
            {"key": "graduation_year", "label": "Graduation Year"},
        ]
        gen = generate_message_response(fields, profile, default_resume)
        return "Here is your placement summary:\n" + gen["response_text"]

    # Check if user pasted a placement message directly into the AI assistant
    analysis = analyze_placement_message(question)
    if analysis["requested_fields"]:
        gen = generate_message_response(analysis["requested_fields"], profile, default_resume)
        return f"I detected a request for details. Here is your prepared response:\n\n{gen['response_text']}"

    # Optional external LLM if configured
    llm_reply = await call_configured_llm(
        "You are ApplyMate, a helpful student placement assistant. Answer concisely using ONLY the provided student profile.",
        f"Student profile: {json.dumps(flat, default=str)}\nProjects: {json.dumps(projects, default=str)}\nApplications tracked: {applications_count}\nQuestion: {question}",
    )
    if llm_reply:
        return llm_reply

    return (
        "I can answer questions about your CGPA, USN, 10th/12th marks, skills, projects, certifications, "
        "default resume, online links, tracked applications, and Smart Placement Inbox eligibility — "
        "or you can paste a placement message here and I will prepare a reply!"
    )

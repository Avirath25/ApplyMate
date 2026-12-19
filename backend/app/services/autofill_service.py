import re
from typing import Any, Dict, List, Optional, Tuple

HIGH_IMPACT_KEYS = {"cgpa", "percentage", "date_of_birth", "active_backlogs", "tenth_marks", "twelfth_marks"}

# Ordered mapping rules: (profile_key, [regex_patterns])
FIELD_RULES: List[Tuple[str, List[str]]] = [
    ("first_name", [r"\bfirst\s*name\b", r"\bfname\b", r"\bgiven\s*name\b"]),
    ("middle_name", [r"\bmiddle\s*name\b", r"\bmname\b"]),
    ("last_name", [r"\blast\s*name\b", r"\blname\b", r"\bsurname\b", r"\bfamily\s*name\b"]),
    ("full_name", [r"\bfull\s*name\b", r"\bcandidate\s*name\b", r"\bapplicant\s*name\b", r"\bstudent\s*name\b", r"^name$"]),
    ("alternate_email", [r"\balternate\s*e-?mail\b", r"\bsecondary\s*e-?mail\b", r"\bpersonal\s*e-?mail\b"]),
    ("email", [r"\be-?mail\b", r"\bemail\s*address\b", r"\bmail\s*id\b"]),
    ("alternate_mobile", [r"\balternate\s*(mobile|phone|contact)\b", r"\bsecondary\s*(mobile|phone)\b"]),
    ("primary_mobile", [r"\bmobile\b", r"\bphone\b", r"\bcontact\s*(no|number)?\b", r"\bwhatsapp\s*(no|number)?\b"]),
    ("date_of_birth", [r"\bdate\s*of\s*birth\b", r"\bdob\b", r"\bbirth\s*date\b"]),
    ("gender", [r"\bgender\b", r"\bsex\b"]),
    ("usn", [r"\busn\b", r"\buniversity\s*seat\b", r"\breg(istration)?\s*(no|number|id)\b", r"\broll\s*(no|number)\b", r"\bstudent\s*id\b"]),
    ("college_name", [r"\bcollege\b", r"\binstitution\b", r"\binstitute\b", r"\bcampus\b"]),
    ("university_name", [r"\buniversity\b"]),
    ("degree", [r"\bdegree\b", r"\bqualification\b"]),
    ("course", [r"\bcourse\b", r"\bprogram\b"]),
    ("branch", [r"\bbranch\b", r"\bdepartment\b", r"\bstream\b", r"\bspecialization\b", r"\bdiscipline\b"]),
    ("current_semester", [r"\bsemester\b", r"\bsem\b"]),
    ("graduation_year", [r"\bgraduation\s*(year|passing)?\b", r"\bpassing\s*year\b", r"\byear\s*of\s*passing\b", r"\bpassout\b"]),
    ("cgpa", [r"\bcgpa\b", r"\baggregate\s*cgpa\b", r"\bcurrent\s*academic\s*score\b", r"\bgpa\b"]),
    ("percentage", [r"\bdegree\s*percentage\b", r"\baggregate\s*percentage\b", r"\boverall\s*percentage\b"]),
    ("active_backlogs", [r"\bactive\s*backlog\b", r"\bcurrent\s*backlog\b", r"\bbacklogs\b", r"\barrear\b"]),
    ("tenth_marks", [r"\b10th\b", r"\btenth\b", r"\bssc\b", r"\bsslc\b", r"\bmatriculation\b", r"\bclass\s*x\b"]),
    ("twelfth_marks", [r"\b12th\b", r"\btwelfth\b", r"\bpu\b", r"\bpuc\b", r"\bpre[\s\-]?university\b", r"\bhsc\b", r"\bclass\s*xii\b", r"\bdiploma\b"]),
    ("linkedin_url", [r"\blinkedin\b"]),
    ("github_url", [r"\bgithub\b"]),
    ("portfolio_url", [r"\bportfolio\b", r"\bwebsite\b", r"\bpersonal\s*site\b"]),
    ("leetcode_url", [r"\bleetcode\b"]),
    ("hackerrank_url", [r"\bhackerrank\b"]),
    ("city", [r"\bcity\b", r"\btown\b", r"\blocation\b"]),
    ("state", [r"\bstate\b", r"\bprovince\b"]),
    ("country", [r"\bcountry\b"]),
    ("pin_code", [r"\bpin\s*code\b", r"\bpostal\s*code\b", r"\bzip\s*code\b"]),
    ("current_address", [r"\bcurrent\s*address\b", r"\baddress\b"]),
    ("permanent_address", [r"\bpermanent\s*address\b"]),
    ("skills", [r"\bskills\b", r"\btechnical\s*skills\b", r"\bprogramming\s*languages\b"]),
    ("resume", [r"\bresume\b", r"\bcv\b", r"\bcurriculum\s*vitae\b"]),
]


def flatten_profile_for_autofill(
    profile: Dict[str, Any],
    default_resume: Optional[Dict[str, Any]] = None,
    academic_records: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    personal = profile.get("personal", {})
    academic = profile.get("academic", {})
    prev = profile.get("previous_education", {})
    prof = profile.get("professional", {})
    online = profile.get("online_profiles", {})

    tenth_val = (prev.get("tenth") or {}).get("percentage_or_cgpa")
    twelfth_val = (prev.get("twelfth") or {}).get("percentage")

    if academic_records:
        for rec in academic_records:
            lvl = (rec.get("level") or "").lower()
            if not tenth_val and any(k in lvl for k in ["10th", "tenth", "sslc", "ssc"]):
                tenth_val = rec.get("score")
            if twelfth_val is None and any(k in lvl for k in ["12th", "twelfth", "pu", "puc", "hsc", "diploma"]):
                twelfth_val = rec.get("score")

    all_skills: List[str] = []
    for key in ["technical_skills", "programming_languages", "frameworks", "databases", "tools"]:
        for s in prof.get(key, []):
            if s not in all_skills:
                all_skills.append(s)

    return {
        "full_name": personal.get("full_name"),
        "first_name": personal.get("first_name"),
        "middle_name": personal.get("middle_name"),
        "last_name": personal.get("last_name"),
        "date_of_birth": personal.get("date_of_birth"),
        "gender": personal.get("gender"),
        "email": personal.get("email"),
        "alternate_email": personal.get("alternate_email"),
        "primary_mobile": personal.get("primary_mobile"),
        "alternate_mobile": personal.get("alternate_mobile"),
        "current_address": personal.get("current_address"),
        "permanent_address": personal.get("permanent_address"),
        "city": personal.get("city"),
        "state": personal.get("state"),
        "country": personal.get("country"),
        "pin_code": personal.get("pin_code"),
        "usn": academic.get("usn"),
        "college_name": academic.get("college_name"),
        "university_name": academic.get("university_name"),
        "degree": academic.get("degree"),
        "course": academic.get("course"),
        "branch": academic.get("branch"),
        "current_semester": academic.get("current_semester"),
        "graduation_year": academic.get("graduation_year"),
        "cgpa": academic.get("cgpa"),
        "percentage": academic.get("percentage"),
        "active_backlogs": academic.get("active_backlogs"),
        "tenth_marks": tenth_val,
        "twelfth_marks": twelfth_val,
        "skills": ", ".join(all_skills) if all_skills else None,
        "linkedin_url": online.get("linkedin_url"),
        "github_url": online.get("github_url"),
        "portfolio_url": online.get("portfolio_url"),
        "hackerrank_url": online.get("hackerrank_url"),
        "leetcode_url": online.get("leetcode_url"),
        "resume": default_resume.get("original_filename") if default_resume else None,
        "resume_id": str(default_resume.get("_id")) if default_resume and default_resume.get("_id") else None,
    }


def match_form_fields(fields: List[Dict[str, Any]], flat_profile: Dict[str, Any]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for field in fields:
        input_type = (field.get("input_type") or "text").lower()
        text_candidates = [
            field.get("label") or "",
            field.get("aria_label") or "",
            field.get("placeholder") or "",
            field.get("name") or "",
            field.get("nearby_text") or "",
        ]
        combined = " ".join(t.strip() for t in text_candidates if t and t.strip()).lower()

        if input_type == "file" or any(re.search(p, combined) for p in [r"\bresume\b", r"\bcv\b"]):
            matched_key = "resume"
            confidence = "high"
        else:
            matched_key = None
            confidence = "none"
            for key, patterns in FIELD_RULES:
                if any(re.search(pat, combined) for pat in patterns):
                    matched_key = key
                    confidence = "high" if field.get("label") or field.get("aria_label") else "medium"
                    break

        if not matched_key:
            results.append(
                {
                    "field_id": field.get("field_id"),
                    "label": field.get("label") or field.get("placeholder") or field.get("name") or "Unknown field",
                    "matched_profile_key": None,
                    "value": None,
                    "confidence": "none",
                    "status": "unrecognized",
                    "requires_confirmation": True,
                }
            )
            continue

        val = flat_profile.get(matched_key)
        if val is None or (isinstance(val, str) and not val.strip()):
            results.append(
                {
                    "field_id": field.get("field_id"),
                    "label": field.get("label") or field.get("placeholder") or field.get("name"),
                    "matched_profile_key": matched_key,
                    "value": None,
                    "confidence": confidence,
                    "status": "missing_in_profile",
                    "requires_confirmation": True,
                }
            )
        else:
            results.append(
                {
                    "field_id": field.get("field_id"),
                    "label": field.get("label") or field.get("placeholder") or field.get("name"),
                    "matched_profile_key": matched_key,
                    "value": str(val),
                    "confidence": confidence,
                    "status": "matched",
                    "requires_confirmation": matched_key in HIGH_IMPACT_KEYS or confidence != "high",
                }
            )

    return results

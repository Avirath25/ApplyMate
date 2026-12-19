from typing import Any, Dict, List


def deep_merge(base: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively merge partial updates into base dict without overwriting unrelated keys."""
    result = dict(base)
    for key, value in updates.items():
        if value is None:
            continue
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def _has_value(val: Any) -> bool:
    if val is None:
        return False
    if isinstance(val, str):
        return bool(val.strip())
    if isinstance(val, (list, dict)):
        return len(val) > 0
    return True


def calculate_profile_completion(
    profile: Dict[str, Any],
    projects_count: int = 0,
    resumes_count: int = 0,
) -> Dict[str, Any]:
    """Calculate profile completion percentage and list missing important placement fields."""
    personal = profile.get("personal", {})
    academic = profile.get("academic", {})
    prev = profile.get("previous_education", {})
    prof = profile.get("professional", {})
    online = profile.get("online_profiles", {})
    prefs = profile.get("preferences", {})

    checks: List[tuple[str, str, str, bool]] = [
        # (section, field_key, label, is_present)
        ("Personal", "full_name", "Full Name", _has_value(personal.get("full_name"))),
        ("Personal", "email", "Email Address", _has_value(personal.get("email"))),
        ("Personal", "primary_mobile", "Mobile Number", _has_value(personal.get("primary_mobile"))),
        ("Personal", "date_of_birth", "Date of Birth", _has_value(personal.get("date_of_birth"))),
        ("Personal", "city", "City / Address", _has_value(personal.get("city")) or _has_value(personal.get("current_address"))),
        ("Academic", "usn", "USN / Registration ID", _has_value(academic.get("usn"))),
        ("Academic", "college_name", "College Name", _has_value(academic.get("college_name"))),
        ("Academic", "degree", "Degree", _has_value(academic.get("degree"))),
        ("Academic", "branch", "Branch / Department", _has_value(academic.get("branch"))),
        ("Academic", "graduation_year", "Graduation Year", _has_value(academic.get("graduation_year"))),
        ("Academic", "cgpa", "CGPA", _has_value(academic.get("cgpa"))),
        ("Academic", "active_backlogs", "Active Backlogs", academic.get("active_backlogs") is not None),
        ("Previous Education", "tenth", "10th Standard Marks", _has_value((prev.get("tenth") or {}).get("percentage_or_cgpa"))),
        ("Previous Education", "twelfth", "12th / PUC / Diploma Marks", _has_value((prev.get("twelfth") or {}).get("percentage"))),
        (
            "Professional",
            "skills",
            "Technical Skills",
            _has_value(prof.get("technical_skills")) or _has_value(prof.get("programming_languages")),
        ),
        ("Professional", "projects", "Projects", projects_count > 0),
        ("Online Profiles", "linkedin_url", "LinkedIn URL", _has_value(online.get("linkedin_url"))),
        ("Online Profiles", "github_url", "GitHub URL", _has_value(online.get("github_url"))),
        ("Preferences", "preferred_roles", "Preferred Job Roles", _has_value(prefs.get("preferred_roles"))),
        ("Documents", "resume", "Uploaded Resume", resumes_count > 0),
    ]

    completed = sum(1 for _, _, _, ok in checks if ok)
    total = len(checks)
    missing = [
        {"section": sec, "field": key, "label": label}
        for sec, key, label, ok in checks
        if not ok
    ]

    section_totals: Dict[str, int] = {}
    section_done: Dict[str, int] = {}
    for sec, _, _, ok in checks:
        section_totals[sec] = section_totals.get(sec, 0) + 1
        section_done[sec] = section_done.get(sec, 0) + (1 if ok else 0)

    section_scores = {
        sec: round((section_done[sec] / section_totals[sec]) * 100)
        for sec in section_totals
    }

    return {
        "completion_percentage": round((completed / total) * 100) if total else 0,
        "completed_count": completed,
        "total_count": total,
        "missing_fields": missing,
        "section_scores": section_scores,
        "updated_at": profile.get("updated_at"),
    }

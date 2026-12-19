from typing import Any, Dict, List


def evaluate_placement_eligibility(opportunity: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compare extracted opportunity criteria against the student's saved profile.
    Returns one of:
      - 'Eligible'
      - 'Possibly Eligible'
      - 'Not Eligible'
      - 'Insufficient Information'
    with a detailed per-criterion breakdown. Never modifies student academic data.
    """
    academic = profile.get("academic", {})
    prof = profile.get("professional", {})

    breakdown: List[Dict[str, Any]] = []
    has_failure = False
    has_missing = False
    has_pass = False

    # 1. Branch check
    req_branches: List[str] = opportunity.get("eligible_branches") or []
    if req_branches:
        student_branch = (academic.get("branch") or "").strip()
        if not student_branch:
            has_missing = True
            breakdown.append({
                "criterion": "Branch",
                "required": ", ".join(req_branches),
                "student_value": None,
                "result": "Missing",
                "explanation": f"Eligible branches: {', '.join(req_branches)}. Your branch is not saved in your profile.",
            })
        else:
            sb_lower = student_branch.lower()
            matched = any(
                b.lower() in sb_lower or sb_lower in b.lower()
                for b in req_branches
            )
            if matched:
                has_pass = True
                breakdown.append({
                    "criterion": "Branch",
                    "required": ", ".join(req_branches),
                    "student_value": student_branch,
                    "result": "Eligible",
                    "explanation": f"Branch: {student_branch} – Eligible.",
                })
            else:
                has_failure = True
                breakdown.append({
                    "criterion": "Branch",
                    "required": ", ".join(req_branches),
                    "student_value": student_branch,
                    "result": "Not Eligible",
                    "explanation": f"Branch: {student_branch} is not in eligible branches ({', '.join(req_branches)}).",
                })

    # 2. CGPA check
    min_cgpa = opportunity.get("minimum_cgpa")
    if min_cgpa is not None:
        student_cgpa = academic.get("cgpa")
        if student_cgpa is None:
            has_missing = True
            breakdown.append({
                "criterion": "CGPA",
                "required": str(min_cgpa),
                "student_value": None,
                "result": "Missing",
                "explanation": f"Minimum CGPA {min_cgpa} required. Your CGPA is missing in your profile.",
            })
        elif float(student_cgpa) >= float(min_cgpa):
            has_pass = True
            breakdown.append({
                "criterion": "CGPA",
                "required": str(min_cgpa),
                "student_value": str(student_cgpa),
                "result": "Eligible",
                "explanation": f"CGPA: {student_cgpa} against {min_cgpa} – Eligible.",
            })
        else:
            has_failure = True
            breakdown.append({
                "criterion": "CGPA",
                "required": str(min_cgpa),
                "student_value": str(student_cgpa),
                "result": "Not Eligible",
                "explanation": f"CGPA: {student_cgpa} is below minimum {min_cgpa} – Not Eligible.",
            })

    # 3. Active Backlogs check
    max_backlogs = opportunity.get("active_backlogs_allowed")
    if max_backlogs is not None:
        student_backlogs = academic.get("active_backlogs")
        if student_backlogs is None:
            has_missing = True
            breakdown.append({
                "criterion": "Active Backlogs",
                "required": f"<= {max_backlogs}",
                "student_value": None,
                "result": "Missing",
                "explanation": f"Maximum {max_backlogs} active backlogs allowed. Backlogs count missing in profile.",
            })
        elif int(student_backlogs) <= int(max_backlogs):
            has_pass = True
            breakdown.append({
                "criterion": "Active Backlogs",
                "required": f"<= {max_backlogs}",
                "student_value": str(student_backlogs),
                "result": "Eligible",
                "explanation": f"Backlogs: {student_backlogs} against maximum {max_backlogs} – Eligible.",
            })
        else:
            has_failure = True
            breakdown.append({
                "criterion": "Active Backlogs",
                "required": f"<= {max_backlogs}",
                "student_value": str(student_backlogs),
                "result": "Not Eligible",
                "explanation": f"Backlogs: {student_backlogs} exceeds maximum {max_backlogs} – Not Eligible.",
            })

    # 4. Graduation Year check
    grad_years: List[int] = opportunity.get("graduation_years") or []
    if grad_years:
        student_year = academic.get("graduation_year")
        if student_year is None:
            has_missing = True
            breakdown.append({
                "criterion": "Graduation Year",
                "required": ", ".join(map(str, grad_years)),
                "student_value": None,
                "result": "Missing",
                "explanation": f"Target graduation year(s): {', '.join(map(str, grad_years))}. Missing in your profile.",
            })
        elif int(student_year) in [int(y) for y in grad_years]:
            has_pass = True
            breakdown.append({
                "criterion": "Graduation Year",
                "required": ", ".join(map(str, grad_years)),
                "student_value": str(student_year),
                "result": "Eligible",
                "explanation": f"Graduation year: {student_year} – Eligible.",
            })
        else:
            has_failure = True
            breakdown.append({
                "criterion": "Graduation Year",
                "required": ", ".join(map(str, grad_years)),
                "student_value": str(student_year),
                "result": "Not Eligible",
                "explanation": f"Graduation year: {student_year} does not match {', '.join(map(str, grad_years))}.",
            })

    # 5. Skills match (informational)
    req_skills: List[str] = opportunity.get("required_skills") or []
    if req_skills:
        student_skills = {
            s.lower()
            for k in ["technical_skills", "programming_languages", "frameworks", "databases", "tools"]
            for s in prof.get(k, [])
        }
        matched_skills = [s for s in req_skills if s.lower() in student_skills]
        breakdown.append({
            "criterion": "Skills Match",
            "required": ", ".join(req_skills),
            "student_value": ", ".join(matched_skills) if matched_skills else "None matched",
            "result": "Info",
            "explanation": f"Matched {len(matched_skills)} of {len(req_skills)} listed skills.",
        })

    if has_failure:
        status = "Not Eligible"
        summary = "One or more eligibility criteria are not satisfied based on your saved profile."
    elif has_missing and has_pass:
        status = "Possibly Eligible"
        summary = "Some criteria are satisfied, but some required profile details are missing."
    elif has_missing or not (has_pass or has_failure):
        status = "Insufficient Information"
        summary = "Not enough criteria or profile details are available to make a reliable assessment."
    else:
        status = "Eligible"
        summary = "Eligible based on available information."

    return {
        "status": status,
        "summary": summary,
        "breakdown": breakdown,
    }

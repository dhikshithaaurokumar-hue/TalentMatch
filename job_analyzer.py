
import re
from resume_parser import SKILL_VOCABULARY


def analyze_job(text: str) -> dict:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Job description cannot be empty.")

    required_skills = set()
    preferred_skills = set()
    detected_skills = set()

    preferred_markers = (
        "nice to have",
        "preferred",
        "good to have",
        "bonus",
        "optional",
        "desirable"
    )

    required_markers = (
        "required",
        "must have",
        "mandatory",
        "essential"
    )

    section = "required"

    for line in text.splitlines():
        line_lower = line.lower().strip()

        if not line_lower:
            continue

        has_preferred = any(
            marker in line_lower for marker in preferred_markers
        )
        has_required = any(
            marker in line_lower for marker in required_markers
        )

        if has_preferred and not has_required:
            section = "preferred"
        elif has_required:
            section = "required"

        found = set()

        for skill in SKILL_VOCABULARY:
            pattern = (
                r"(?<!\w)"
                + re.escape(skill.lower())
                + r"(?!\w)"
            )

            if re.search(pattern, line_lower):
                found.add(skill)

        detected_skills.update(found)

        if section == "preferred":
            preferred_skills.update(found)
        else:
            required_skills.update(found)

    preferred_skills -= required_skills

    experience_patterns = [
        r"(?:minimum|min\.?)\s*(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)",
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?experience"
    ]

    min_experience = 0.0

    for pattern in experience_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            min_experience = float(match.group(1))
            break

    warnings = []

    if not required_skills:
        warnings.append("No required skills detected.")

    if not preferred_skills:
        warnings.append("No preferred skills detected.")

    warnings.extend([
        "Skill categories are inferred from section headings and wording.",
        "Recruiter must verify required and preferred skills.",
        "Experience extraction uses simple text patterns."
    ])

    return {
        "required_skills": sorted(required_skills),
        "preferred_skills": sorted(preferred_skills),
        "detected_skills": sorted(detected_skills),
        "min_experience_years": min_experience,
        "raw_text": text,
        "analysis_warnings": warnings
    }

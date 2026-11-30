
import os
import re
import hashlib
from datetime import datetime

import fitz  # PyMuPDF
from docx import Document


# --------------------------------------------------
# SKILL VOCABULARY
# --------------------------------------------------

SKILL_KEYWORDS = [
    "python", "java", "c", "c++", "c#", "javascript",
    "typescript", "html", "css", "react", "angular",
    "node.js", "express", "flask", "django", "fastapi",
    "sql", "mysql", "postgresql", "mongodb", "sqlite",
    "pandas", "numpy", "scikit-learn", "tensorflow",
    "pytorch", "machine learning", "deep learning",
    "data analysis", "data science", "nlp",
    "natural language processing", "computer vision",
    "power bi", "tableau", "excel", "git", "github",
    "docker", "kubernetes", "aws", "azure", "gcp",
    "rest api", "graphql", "linux", "streamlit",
    "matplotlib", "seaborn", "opencv", "langchain",
    "communication", "leadership", "problem solving",
    "agile", "scrum"
]

SKILL_KEYWORDS = sorted(
    set(SKILL_KEYWORDS),
    key=len,
    reverse=True
)
# Backward compatibility for other modules
SKILL_VOCABULARY = SKILL_KEYWORDS


# --------------------------------------------------
# SECTION HEADINGS
# --------------------------------------------------

SECTION_ALIASES = {
    "projects": [
        "projects",
        "personal projects",
        "academic projects",
        "key projects",
        "project experience"
    ],
    "certifications": [
        "certifications",
        "certificates",
        "licenses and certifications"
    ],
    "education": [
        "education",
        "academic background",
        "educational qualifications"
    ],
    "experience": [
        "experience",
        "work experience",
        "professional experience",
        "employment history",
        "internship experience"
    ]
}


# --------------------------------------------------
# TEXT EXTRACTION
# --------------------------------------------------

def extract_text(file_path):
    """
    Extract text from PDF, DOCX and TXT resumes.
    """

    extension = os.path.splitext(file_path)[1].lower()

    try:
        if extension == ".pdf":
            text_parts = []

            with fitz.open(file_path) as pdf:
                for page in pdf:
                    text_parts.append(page.get_text("text"))

            return "\n".join(text_parts)

        elif extension == ".docx":
            document = Document(file_path)

            paragraphs = [
                paragraph.text
                for paragraph in document.paragraphs
            ]

            # Also extract text from tables.
            for table in document.tables:
                for row in table.rows:
                    paragraphs.append(
                        " ".join(cell.text for cell in row.cells)
                    )

            return "\n".join(paragraphs)

        elif extension == ".txt":
            with open(
                file_path,
                "r",
                encoding="utf-8",
                errors="ignore"
            ) as file:
                return file.read()

        else:
            raise ValueError(
                "Unsupported file format. Upload PDF, DOCX or TXT."
            )

    except Exception as error:
        raise RuntimeError(
            f"Could not extract resume text: {error}"
        ) from error


# --------------------------------------------------
# TEXT NORMALIZATION
# --------------------------------------------------

def normalise_lines(text):
    """
    Clean extracted text while preserving line boundaries.
    """

    text = text.replace("\r", "\n")
    text = text.replace("\xa0", " ")

    lines = []

    for line in text.split("\n"):
        line = re.sub(r"\s+", " ", line).strip()

        if line:
            lines.append(line)

    return lines


def normalise_text(text):
    return re.sub(r"\s+", " ", text).strip()


# --------------------------------------------------
# SKILL EXTRACTION
# --------------------------------------------------

def extract_skills(text):
    """
    Find skills using word-boundary-aware matching.
    """

    text_lower = text.lower()
    found_skills = set()

    for skill in SKILL_KEYWORDS:
        pattern = r"(?<!\w)" + re.escape(skill.lower()) + r"(?!\w)"

        if re.search(pattern, text_lower):
            found_skills.add(skill)

    return sorted(found_skills)


# --------------------------------------------------
# EXPERIENCE EXTRACTION
# --------------------------------------------------


def extract_experience(text):
    """
    Extract stated experience first.
    If unavailable, estimate experience from employment dates.
    """

    patterns = [
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+(?:of\s+)?(?:[a-zA-Z]+\s+){0,3}experience",
        r"experience\s*[:\-]\s*(\d+(?:\.\d+)?)\s*\+?\s*years?",
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+in\s+(?:the\s+)?(?:software|IT|technology|industry)"
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE
        )

        if match:
            return {
                "years": float(match.group(1)),
                "source": "explicit_statement",
                "confidence": "medium"
            }

    # Estimate using employment date ranges.
    date_pattern = (
        r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
        r"\.?\s+(\d{4})\s*[-–to]+\s*"
        r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
        r"\.?\s+(\d{4})|"
        r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
        r"\.?\s+(\d{4})\s*[-–to]+\s*(Present|Current)"
    )

    month_map = {
        "jan": 1, "feb": 2, "mar": 3,
        "apr": 4, "may": 5, "jun": 6,
        "jul": 7, "aug": 8, "sep": 9,
        "oct": 10, "nov": 11, "dec": 12
    }

    durations = []

    for match in re.finditer(
        date_pattern,
        text,
        flags=re.IGNORECASE
    ):
        groups = match.groups()

        if groups[0] and groups[1] and groups[2] and groups[3]:
            start_month = month_map[groups[0][:3].lower()]
            start_year = int(groups[1])
            end_month = month_map[groups[2][:3].lower()]
            end_year = int(groups[3])

        elif groups[4] and groups[5]:
            start_month = month_map[groups[4][:3].lower()]
            start_year = int(groups[5])
            now = datetime.now()
            end_month = now.month
            end_year = now.year

        else:
            continue

        months = (
            (end_year - start_year) * 12
            + end_month - start_month
        )

        if months > 0:
            durations.append(months)

    if durations:
        estimated_months = max(durations)

        return {
            "years": round(estimated_months / 12, 1),
            "source": "date_range_estimate",
            "confidence": "low"
        }

    return {
        "years": 0.0,
        "source": "not_found",
        "confidence": "low"
    }


# --------------------------------------------------
# EDUCATION EXTRACTION
# --------------------------------------------------

def extract_education(text):
    """
    Identify common education qualifications.
    """

    education_keywords = [
        "ph.d",
        "phd",
        "doctorate",
        "master of technology",
        "m.tech",
        "master of science",
        "m.sc",
        "mba",
        "bachelor of technology",
        "b.tech",
        "b.e.",
        "bachelor of engineering",
        "bachelor of science",
        "b.sc",
        "bachelor of computer applications",
        "bca",
        "master of computer applications",
        "mca",
        "diploma",
        "higher secondary",
        "12th",
        "10th"
    ]

    text_lower = text.lower()
    found = []

    for qualification in education_keywords:
        if qualification in text_lower:
            found.append(qualification.upper())

    return list(dict.fromkeys(found))


def extract_education_details(lines):
    """
    Extract lines belonging to an education section.
    """

    return extract_section_items(lines, "education")


# --------------------------------------------------
# SECTION EXTRACTION
# --------------------------------------------------

def identify_section_heading(line):
    """
    Return a section name if the line is a recognized heading.
    """

    cleaned = re.sub(
        r"[^a-zA-Z0-9 ]",
        "",
        line.lower()
    ).strip()

    for section, aliases in SECTION_ALIASES.items():
        for alias in aliases:
            if cleaned == alias:
                return section

    return None


def extract_section_items(lines, section_name):
    """
    Extract content below a section heading until another
    recognized section heading appears.
    """

    items = []
    inside_section = False

    for line in lines:
        heading = identify_section_heading(line)

        if heading:
            if heading == section_name:
                inside_section = True
                continue

            if inside_section:
                break

        if inside_section:
            cleaned = re.sub(
                r"^[\s•\-*▪◦]+",
                "",
                line
            ).strip()

            if cleaned:
                items.append(cleaned)

    return items


# --------------------------------------------------
# PROJECT EXTRACTION
# --------------------------------------------------

def looks_like_project_description(line):
    """
    Identify likely project-description lines.
    """

    lower = line.lower().strip()

    description_starters = (
        "built ",
        "developed ",
        "created ",
        "implemented ",
        "designed ",
        "worked on ",
        "used ",
        "using ",
        "responsible for ",
        "the project ",
        "this project ",
        "technologies used"
    )

    if lower.startswith(description_starters):
        return True

    # Bulleted lines are more likely to be descriptions.
    if re.match(r"^[•\-*▪◦]", line):
        return True

    return False


def extract_projects(lines):
    """
    Combine project titles with their following descriptions.

    This is a heuristic parser. Resume layouts differ, so
    recruiters should verify extracted project details.
    """

    entries = extract_section_items(lines, "projects")
    projects = []
    current_project = None

    for entry in entries:
        cleaned = re.sub(
            r"^[\s•\-*▪◦]+",
            "",
            entry
        ).strip()

        if not cleaned:
            continue

        technologies = extract_skills(cleaned)
        is_description = looks_like_project_description(entry)

        if current_project is None:
            current_project = {
                "name": cleaned[:120],
                "description": "",
                "technologies": technologies
            }

        elif is_description:
            if current_project["description"]:
                current_project["description"] += " "

            current_project["description"] += cleaned

            current_project["technologies"] = sorted(
                set(current_project["technologies"])
                | set(technologies)
            )

        else:
            projects.append(current_project)

            current_project = {
                "name": cleaned[:120],
                "description": "",
                "technologies": technologies
            }

    if current_project:
        projects.append(current_project)

    return projects


# --------------------------------------------------
# CERTIFICATION EXTRACTION
# --------------------------------------------------

def extract_certifications(lines):
    return extract_section_items(
        lines,
        "certifications"
    )


# --------------------------------------------------
# CANDIDATE ID GENERATION
# --------------------------------------------------

def generate_candidate_id(file_path):
    """
    Generate a stable anonymous ID from the file contents.
    """

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(
            lambda: file.read(8192),
            b""
        ):
            sha256.update(chunk)

    return "CAND_" + sha256.hexdigest()[:12].upper()


# --------------------------------------------------
# EXTRACTION COVERAGE
# --------------------------------------------------

def calculate_extraction_coverage(
    skills,
    experience,
    education,
    projects
):
    """
    Measure how many of the four basic profile fields
    contain extracted information. This is not an accuracy score.
    """

    checks = [
        bool(skills),
        experience["years"] > 0,
        bool(education),
        bool(projects)
    ]

    return round(
        sum(checks) / len(checks),
        2
    )


# --------------------------------------------------
# MAIN RESUME PARSER
# --------------------------------------------------

def parse_resume(file_path):
    """
    Parse a resume and return structured candidate information.
    """

    if not os.path.isfile(file_path):
        raise FileNotFoundError(
            f"Resume file not found: {file_path}"
        )

    raw_text = extract_text(file_path)

    if not raw_text.strip():
        raise ValueError(
            "No readable text found. This may be a scanned PDF. "
            "OCR is not supported by this parser."
        )

    lines = normalise_lines(raw_text)
    cleaned_text = normalise_text(raw_text)

    skills = extract_skills(cleaned_text)
    experience = extract_experience(cleaned_text)
    education = extract_education(cleaned_text)

    education_details = extract_education_details(lines)
    projects = extract_projects(lines)
    certifications = extract_certifications(lines)

    coverage = calculate_extraction_coverage(
        skills,
        experience,
        education,
        projects
    )

    warnings = []

    if not skills:
        warnings.append("No recognized skills found.")

    if experience["source"] == "not_found":
        warnings.append("Work experience could not be identified.")

    if not education:
        warnings.append("Education qualification could not be identified.")

    if not projects:
        warnings.append("No project section or project details found.")

    if not education_details and education:
        warnings.append(
            "Education keywords were found, but education section "
            "details could not be extracted."
        )

    candidate = {
        "candidate_id": generate_candidate_id(file_path),
        "skills": skills,
        "experience_years": experience["years"],
        "experience_source": experience["source"],
        "experience_confidence": experience["confidence"],
        "education": education,
        "education_details": education_details,
        "projects": projects,
        "certifications": certifications,
        "extraction_coverage": coverage,
        "extraction_warnings": warnings,
        "raw_text": cleaned_text
    }

    return candidate


# --------------------------------------------------
# BACKWARD-COMPATIBILITY ALIAS
# --------------------------------------------------

def parse_resume_file(file_path):
    """
    Compatibility alias for code that calls parse_resume_file().
    """

    return parse_resume(file_path)

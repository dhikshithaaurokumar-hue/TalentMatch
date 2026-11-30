
import os
import re


# --------------------------------------------------
# GEMINI CONFIGURATION
# --------------------------------------------------

GEMINI_MODEL = "gemini-2.0-flash"


def _gemini_generate(prompt: str):
    """
    Generate text using Gemini.

    Requires GOOGLE_API_KEY environment variable.

    Returns:
        Generated text if successful.
        None if API key is missing or an error occurs.
    """

    api_key = os.getenv("GOOGLE_API_KEY")

    if not api_key:
        return None

    try:
        from google import genai

        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt
        )

        if response and response.text:
            return response.text.strip()

        return None

    except Exception as error:
        # Keep the application running if Gemini is unavailable.
        print(f"Gemini generation unavailable: {error}")
        return None


# --------------------------------------------------
# TEXT CLEANING
# --------------------------------------------------

def _clean_list_items(text):
    """
    Convert generated numbered or bulleted text into a list.
    """

    items = []

    for line in text.splitlines():
        cleaned = line.strip()

        if not cleaned:
            continue

        cleaned = re.sub(
            r"^\s*(?:\d+[\.\)]|[-*•])\s*",
            "",
            cleaned
        ).strip()

        if cleaned:
            items.append(cleaned)

    return items


# --------------------------------------------------
# INTERVIEW QUESTION GENERATION
# --------------------------------------------------

def generate_interview_questions(candidate: dict, job_text: str):
    """
    Generate fair, job-related interview questions.

    Uses Gemini when available.
    Provides deterministic fallback questions otherwise.
    """

    matched_skills = candidate.get(
        "matched_required_skills",
        candidate.get("matched_skills", [])
    )

    preferred_skills = candidate.get(
        "matched_preferred_skills",
        []
    )

    missing_skills = candidate.get(
        "missing_required_skills",
        candidate.get("missing_skills", [])
    )

    experience = candidate.get(
        "experience_years",
        0
    )

    candidate_id = candidate.get(
        "candidate_id",
        "Candidate"
    )

    prompt = f"""
You are an interview preparation assistant supporting a human recruiter.

Create exactly 6 structured, fair and job-related interview questions.

Candidate reference:
{candidate_id}

Candidate's matched required skills:
{matched_skills}

Candidate's matched preferred skills:
{preferred_skills}

Skills not identified in the resume:
{missing_skills}

Reported experience:
{experience} years

Job description:
{job_text}

Instructions:
1. Ask technical and practical questions related to the job.
2. Use the candidate's matched skills to create practical questions.
3. Include questions that allow the candidate to demonstrate their knowledge.
4. Treat missing resume skills as topics to clarify, not proof that the candidate lacks those skills.
5. Do not assume that extracted resume information is accurate.
6. Do not ask about age, gender, religion, caste, disability,
   ethnicity, family status, marital status or other protected traits.
7. Do not make hiring decisions or recommendations.
8. Return exactly 6 numbered questions.
9. Keep questions clear, professional and suitable for a human interviewer.
"""

    answer = _gemini_generate(prompt)

    if answer:
        questions = _clean_list_items(answer)

        if len(questions) >= 3:
            return questions[:6]

    # --------------------------------------------------
    # FALLBACK QUESTIONS
    # --------------------------------------------------

    questions = []

    for skill in matched_skills[:3]:
        questions.append(
            f"Can you explain a practical project where you used {skill}?"
        )

    for skill in missing_skills[:2]:
        questions.append(
            f"Can you describe your experience with {skill}, "
            "or how you would approach learning and using it?"
        )

    questions.append(
        "Describe how you approach debugging a technical problem "
        "in a project."
    )

    questions.append(
        "How do you test and verify that a technical solution "
        "works correctly?"
    )

    questions.append(
        "Describe how you learn a new technology required for a project."
    )

    # Remove duplicate questions and return at most six.
    unique_questions = list(dict.fromkeys(questions))

    return unique_questions[:6]


# --------------------------------------------------
# SHORTLIST EMAIL DRAFTING
# --------------------------------------------------

def draft_shortlist_email(candidate_ids, role):
    """
    Draft an internal recruiter email for candidate review.

    This function does not send emails.
    Human approval is required before sending.
    """

    if not candidate_ids:
        names = "- [Add candidate names]"
    else:
        names = "\n".join(
            f"- {candidate}"
            for candidate in candidate_ids
        )

    prompt = f"""
Draft a concise and professional internal recruiter email.

Position:
{role}

Candidates for human review:
{names}

Requirements:
1. Include a clear subject line.
2. Ask recruiters to review the listed candidates.
3. State that AI-generated matching results are preliminary.
4. Ask recruiters to verify resume details and job requirements.
5. Do not claim that candidates are selected or rejected.
6. Do not make unsupported claims about candidate abilities.
7. Include a human review and approval reminder.
8. Do not send the email. Only draft it.
"""

    answer = _gemini_generate(prompt)

    if answer:
        return answer

    return f"""Subject: Candidate shortlist for {role}

Hi team,

Please review the following candidates for the {role} position:

{names}

The TalentMatch results are AI-generated preliminary recommendations.
Please verify the extracted resume information and assess each candidate
against the job requirements.

All interview and hiring decisions must be made through the normal
human review process.

Please review and approve this draft before sending.

Regards,
Recruitment Team
"""


# --------------------------------------------------
# CANDIDATE MATCH SUMMARY
# --------------------------------------------------

def generate_candidate_summary(candidate: dict):
    """
    Generate a concise evidence-based candidate summary.

    Does not make hiring decisions.
    """

    candidate_id = candidate.get(
        "candidate_id",
        "Unknown"
    )

    score = candidate.get("score", 0)

    matched = candidate.get(
        "matched_required_skills",
        candidate.get("matched_skills", [])
    )

    missing = candidate.get(
        "missing_required_skills",
        candidate.get("missing_skills", [])
    )

    preferred = candidate.get(
        "matched_preferred_skills",
        []
    )

    experience = candidate.get(
        "experience_years",
        0
    )

    explanation = candidate.get(
        "explanation",
        ""
    )

    warnings = candidate.get(
        "extraction_warnings",
        []
    )

    prompt = f"""
Create a short factual candidate profile summary for a human recruiter.

Candidate ID: {candidate_id}
Matching score: {score}
Matched required skills: {matched}
Missing required skills: {missing}
Matched preferred skills: {preferred}
Reported experience: {experience} years
Matching explanation: {explanation}
Resume extraction warnings: {warnings}

Instructions:
- Use only the information supplied.
- Clearly distinguish extracted information from verified information.
- Do not infer personality, age, gender, ethnicity or other protected traits.
- Do not recommend hiring or rejection.
- Mention information that needs recruiter verification.
- Keep the summary concise.
"""

    answer = _gemini_generate(prompt)

    if answer:
        return answer

    return f"""Candidate reference: {candidate_id}

Matching score: {score}/100

Matched required skills: {", ".join(matched) if matched else "None identified"}

Missing required skills: {", ".join(missing) if missing else "None identified"}

Matched preferred skills: {", ".join(preferred) if preferred else "None identified"}

Reported experience: {experience} years

Matching evidence:
{explanation}

Recruiter verification:
{", ".join(warnings) if warnings else "Verify all extracted resume details and job requirements."}

This is an AI-generated summary, not a hiring decision.
"""

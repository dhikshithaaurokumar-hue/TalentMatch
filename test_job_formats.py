from job_analyzer import analyze_job

job_descriptions = [
    """
    Required Skills:
    Python
    SQL
    Django

    Nice to Have:
    AWS
    Docker

    Minimum 2 years of experience.
    """,
    """
    Required skills: Python, SQL, Django.
    Nice to have: AWS, Docker.
    Minimum 2 years of experience.
    """
]

for number, description in enumerate(job_descriptions, 1):
    result = analyze_job(description)

    print(f"\nTEST {number}")
    print("Required:", result["required_skills"])
    print("Preferred:", result["preferred_skills"])
    print("Experience:", result["min_experience_years"])

from job_analyzer import analyze_job
from matching_engine import rank_candidates

job_text = """
Python Developer
Required skills: Python, SQL, Django.
Nice to have: AWS, Docker.
Minimum 2 years of experience.
"""

job_profile = analyze_job(job_text)

candidates = [
    {
        "candidate_id": "CAND_001",
        "skills": ["python", "sql", "django", "aws"],
        "experience_years": 3,
        "raw_text": "Python developer with SQL, Django and AWS experience."
    },
    {
        "candidate_id": "CAND_002",
        "skills": ["python", "sql"],
        "experience_years": 1,
        "raw_text": "Junior Python developer with SQL knowledge."
    }
]

print("\nJOB PROFILE:")
print(job_profile)

print("\nRANKED CANDIDATES:")

results = rank_candidates(candidates, job_text, job_profile)

for candidate in results:
    print("\nRank:", candidate["rank"])
    print("Candidate:", candidate["candidate_id"])
    print("Score:", candidate["score"])
    print("Matched:", candidate["matched_skills"])
    print("Preferred:", candidate["matched_preferred_skills"])
    print("Explanation:", candidate["explanation"])
    print("-" * 40)

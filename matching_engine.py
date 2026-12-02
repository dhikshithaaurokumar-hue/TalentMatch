
from functools import lru_cache


# --------------------------------------------------
# SEMANTIC MODEL
# --------------------------------------------------

@lru_cache(maxsize=1)
def _load_embedding_model():
    """Load the embedding model once and reuse it."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("all-MiniLM-L6-v2")


def _semantic_similarities(resume_texts, job_text):
    """
    Calculate semantic similarity for all candidates.

    Sentence Transformers is preferred.
    TF-IDF is used as a fallback.
    """
    if not resume_texts:
        return []

    documents = [
        str(text or "") for text in resume_texts
    ]

    try:
        from sklearn.metrics.pairwise import cosine_similarity

        model = _load_embedding_model()

        embeddings = model.encode(
            documents + [str(job_text or "")],
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

        job_vector = embeddings[-1].reshape(1, -1)
        resume_vectors = embeddings[:-1]

        similarities = cosine_similarity(
            resume_vectors,
            job_vector
        ).flatten()

        return [
            max(0.0, min(1.0, float(value)))
            for value in similarities
        ]

    except Exception as embedding_error:
        print(
            "Sentence Transformer unavailable; "
            f"using TF-IDF fallback: {embedding_error}"
        )

        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.metrics.pairwise import cosine_similarity

            matrix = TfidfVectorizer(
                stop_words="english"
            ).fit_transform(documents + [str(job_text or "")])

            similarities = cosine_similarity(
                matrix[:-1],
                matrix[-1:]
            ).flatten()

            return [
                max(0.0, min(1.0, float(value)))
                for value in similarities
            ]

        except Exception as fallback_error:
            print(f"TF-IDF fallback failed: {fallback_error}")
            return [0.0] * len(documents)


# --------------------------------------------------
# CANDIDATE RANKING
# --------------------------------------------------

def rank_candidates(candidates, job_text, job_profile):
    """
    Rank candidates using transparent matching signals.

    Score components:
    - Required skills: 60%
    - Preferred skills: 10%
    - Experience: 15%
    - Semantic similarity: 15%

    If no preferred skills are detected, their weight is
    transferred to required skills.

    This score is an assistance signal, not a hiring decision.
    """

    if not candidates:
        return []

    if not isinstance(job_profile, dict):
        raise ValueError("Job profile must be a dictionary.")

    required = set(job_profile.get("required_skills", []))
    preferred = set(job_profile.get("preferred_skills", []))
    min_exp = float(job_profile.get("min_experience_years", 0) or 0)

    # Do not count a skill in both categories.
    preferred -= required

    resume_texts = [
        candidate.get("raw_text", "")
        for candidate in candidates
    ]

    semantic_scores = _semantic_similarities(
        resume_texts,
        job_text
    )

    results = []

    for index, candidate in enumerate(candidates):
        skills = set(candidate.get("skills", []) or [])

        matched_required = sorted(required & skills)
        missing_required = sorted(required - skills)

        matched_preferred = sorted(preferred & skills)
        missing_preferred = sorted(preferred - skills)

        # Required skill score.
        required_score = (
            len(matched_required) / len(required)
            if required else 0.0
        )

        # Preferred skills are supplementary, not mandatory.
        preferred_score = (
            len(matched_preferred) / len(preferred)
            if preferred else 0.0
        )

        # Experience is shown as a comparison signal.
        experience = float(
            candidate.get("experience_years", 0) or 0
        )

        experience_score = (
            min(experience / min_exp, 1.0)
            if min_exp > 0 else 1.0
        )

        semantic_score = semantic_scores[index]

        # Transfer the preferred-skills weight when none exist.
        required_weight = 0.70 if not preferred else 0.60
        preferred_weight = 0.0 if not preferred else 0.10

        score = 100 * (
            required_weight * required_score
            + preferred_weight * preferred_score
            + 0.15 * experience_score
            + 0.15 * semantic_score
        )

        score = round(max(0.0, min(100.0, score)), 1)

        meets_experience = (
            experience >= min_exp if min_exp > 0 else True
        )

        experience_note = (
            "Meets detected minimum experience"
            if meets_experience
            else "Below detected minimum experience"
        )

        explanation = (
            f"{len(matched_required)} of {len(required)} required skills matched. "
            f"{len(matched_preferred)} of {len(preferred)} preferred skills matched. "
            f"{experience_note}. "
            f"Semantic similarity: {semantic_score:.2f}. "
            "Resume details and job requirements need recruiter verification."
        )

        results.append({
            "candidate_id": candidate.get("candidate_id", "Unknown"),

            # Keep full skills for pipeline storage.
            "skills": sorted(skills),

            # Existing app-compatible fields.
            "score": score,
            "matched_skills": matched_required,
            "missing_skills": missing_required,
            "experience_years": experience,
            "explanation": explanation,

            # More detailed evidence.
            "matched_required_skills": matched_required,
            "missing_required_skills": missing_required,
            "matched_preferred_skills": matched_preferred,
            "missing_preferred_skills": missing_preferred,
            "semantic_similarity": round(semantic_score, 3),
            "meets_minimum_experience": meets_experience,

            "score_breakdown": {
                "required_skills": round(required_score * 100, 1),
                "preferred_skills": round(preferred_score * 100, 1),
                "experience": round(experience_score * 100, 1),
                "semantic_similarity": round(semantic_score * 100, 1),
            },
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    for index, item in enumerate(results, start=1):
        item["rank"] = index

    return results

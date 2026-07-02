from __future__ import annotations

import time
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ai_engine.pipeline import (
    calculate_cosine_similarity,
    calculate_skill_gaps,
    extract_skills,
    extract_text,
    generate_semantic_vector,
)


SAMPLE_PDF = ROOT / "tests" / "fixtures" / "sample_cv.pdf"


def main() -> None:
    start = time.perf_counter()

    extracted_text = extract_text(str(SAMPLE_PDF))
    extraction_elapsed = time.perf_counter() - start
    assert extracted_text.index("Projects") < extracted_text.index("Skills")

    skills = extract_skills(extracted_text)
    known_sentence_skills = extract_skills(
        "Developed applications using React.js and FastAPI."
    )
    go_sentence_skills = extract_skills(
        "I go to meetings daily. I build backend microservices in Go."
    )

    vector = generate_semantic_vector(extracted_text)
    repeat_vector = generate_semantic_vector(extracted_text)
    job_text = (
        "Backend developer role using Python, FastAPI, MySQL, Docker, REST API, "
        "JWT authentication, and React dashboards."
    )
    job_vector = generate_semantic_vector(job_text)
    unrelated_vector = generate_semantic_vector(
        "Graphic design portfolio focused on typography and print layout."
    )

    self_similarity = calculate_cosine_similarity(vector, repeat_vector)
    job_similarity = calculate_cosine_similarity(vector, job_vector)
    unrelated_similarity = calculate_cosine_similarity(vector, unrelated_vector)
    gaps = calculate_skill_gaps(
        ["Docker", "Python", "React.js", "Kubernetes"], skills
    )

    elapsed = time.perf_counter() - start

    assert extraction_elapsed < 0.05, f"PDF extraction took {extraction_elapsed:.3f}s"
    assert "React.js" in skills
    assert "FastAPI" in skills
    assert known_sentence_skills == ["FastAPI", "React.js"]
    assert go_sentence_skills == ["Go"]
    assert len(vector) == 384
    assert vector == repeat_vector
    assert self_similarity == 100.0
    assert job_similarity > unrelated_similarity
    assert gaps == ["Docker", "Kubernetes"]
    assert elapsed < 10, f"Full pipeline took {elapsed:.3f}s"

    print("extracted_text_preview:", extracted_text[:240].replace("\n", " "))
    print("skills:", skills)
    print("known_sentence_skills:", known_sentence_skills)
    print("go_sentence_skills:", go_sentence_skills)
    print("vector_dimensions:", len(vector))
    print("self_similarity:", self_similarity)
    print("job_similarity:", job_similarity)
    print("unrelated_similarity:", unrelated_similarity)
    print("skill_gaps:", gaps)
    print("pdf_extraction_seconds:", round(extraction_elapsed, 4))
    print("full_pipeline_seconds:", round(elapsed, 4))


if __name__ == "__main__":
    main()

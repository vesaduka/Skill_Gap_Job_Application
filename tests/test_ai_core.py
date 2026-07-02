from __future__ import annotations

from ai_engine.pipeline import (
    calculate_cosine_similarity,
    calculate_skill_gaps,
    extract_skills,
    extract_text,
    generate_semantic_vector,
)


def test_ai_pipeline_core_functions():
    text = extract_text("tests/fixtures/sample_cv.pdf")
    assert "FastAPI" in text
    assert text.index("Projects") < text.index("Skills")

    skills = extract_skills("Developed applications using React.js and FastAPI.")
    assert skills == ["FastAPI", "React.js"]
    assert extract_skills("I go daily. I write backend services in Go.") == ["Go"]
    project_skills = extract_skills(
        "Projects: Built analytics dashboards with TypeScript, Next.js, PostgreSQL, "
        "Redis, Docker, Kubernetes, REST APIs, TensorFlow, and AWS."
    )
    assert {
        "AWS",
        "Docker",
        "Kubernetes",
        "Next.js",
        "PostgreSQL",
        "Redis",
        "REST API",
        "TensorFlow",
        "TypeScript",
    }.issubset(set(project_skills))

    vector = generate_semantic_vector("Python FastAPI backend developer")
    assert len(vector) == 384
    assert calculate_cosine_similarity(vector, vector) == 100.0
    assert calculate_skill_gaps(["Docker", "Python"], ["python"]) == ["Docker"]
    assert calculate_skill_gaps(["React", "Node"], ["React.js", "Node.js"]) == []

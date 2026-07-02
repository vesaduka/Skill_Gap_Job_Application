from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Iterable

import fitz
import numpy as np
import spacy
from scipy.spatial.distance import cosine
from sentence_transformers import SentenceTransformer
from spacy.language import Language
from spacy.pipeline import EntityRuler


SKILL_PATTERNS = [
    ".NET",
    "AI",
    "AWS",
    "Azure",
    "Alembic",
    "Angular",
    "Apache Kafka",
    "Artificial Intelligence",
    "Azure DevOps",
    "BERT",
    "Bootstrap",
    "C",
    "C#",
    "C++",
    "CSS",
    "CI/CD",
    "Django",
    "Docker",
    "Express.js",
    "FastAPI",
    "Flask",
    "GCP",
    "Git",
    "GitHub",
    "GitLab",
    "GraphQL",
    "HTML",
    "Java",
    "JavaScript",
    "Jenkins",
    "JWT",
    "Keras",
    "Kubernetes",
    "LangChain",
    "LlamaIndex",
    "Linux",
    "LLM",
    "Machine Learning",
    "MongoDB",
    "MySQL",
    "Next.js",
    "Node.js",
    "NumPy",
    "OpenAI API",
    "Oracle",
    "PHP",
    "Pandas",
    "PostgreSQL",
    "Power BI",
    "Prompt Engineering",
    "PyMuPDF",
    "PyTorch",
    "Python",
    "REST API",
    "React.js",
    "React",
    "Recharts",
    "Redis",
    "Ruby",
    "Rust",
    "SQL",
    "SQLAlchemy",
    "SQLite",
    "SciPy",
    "Sentence-Transformers",
    "Spring Boot",
    "Swift",
    "Tableau",
    "TensorFlow",
    "Terraform",
    "TypeScript",
    "Vue.js",
    "bcrypt",
    "Data Preprocessing",
    "English",
    "Evaluation Metrics",
    "FAISS",
    "Fine-tuning",
    "German",
    "Generative AI",
    "Italian",
    "ML",
    "Pinecone",
    "RAG",
    "Vector Databases",
    "scikit-learn",
    "spaCy",
]

SKILL_ALIASES = {
    "ai": "Artificial Intelligence",
    "amazon web services": "AWS",
    "asp.net": ".NET",
    "azure devops": "Azure DevOps",
    "ci cd": "CI/CD",
    "cicd": "CI/CD",
    "dotnet": ".NET",
    "express": "Express.js",
    "golang": "Go",
    "google cloud": "GCP",
    "genai": "Generative AI",
    "generative ai": "Generative AI",
    "js": "JavaScript",
    "llama index": "LlamaIndex",
    "llamaindex": "LlamaIndex",
    "llm": "LLM",
    "llms": "LLM",
    "machine learning": "Machine Learning",
    "ml": "Machine Learning",
    "next": "Next.js",
    "node": "Node.js",
    "nodejs": "Node.js",
    "openai": "OpenAI API",
    "azure openai": "OpenAI API",
    "postgres": "PostgreSQL",
    "rag": "RAG",
    "react": "React.js",
    "react js": "React.js",
    "react.js": "React.js",
    "rest": "REST API",
    "rest api": "REST API",
    "sentence transformers": "Sentence-Transformers",
    "sklearn": "scikit-learn",
    "spacy": "spaCy",
    "vue": "Vue.js",
    "vue js": "Vue.js",
}


@lru_cache(maxsize=1)
def _load_nlp() -> Language:
    nlp = spacy.load("en_core_web_sm")
    if "skill_entity_ruler" not in nlp.pipe_names:
        ruler = nlp.add_pipe(
            "entity_ruler",
            before="ner",
            name="skill_entity_ruler",
            config={"phrase_matcher_attr": "LOWER"},
        )
        _add_skill_patterns(ruler)
    return nlp


def _add_skill_patterns(ruler: EntityRuler) -> None:
    patterns = []
    for skill in SKILL_PATTERNS:
        patterns.append({"label": "SKILL", "pattern": skill, "id": skill})
    patterns.append(
        {
            "label": "SKILL",
            "pattern": [{"LOWER": "rest"}, {"LOWER": "api"}],
            "id": "REST API",
        }
    )
    patterns.append(
        {
            "label": "SKILL",
            "pattern": [{"LOWER": "rest"}, {"LOWER": "apis"}],
            "id": "REST API",
        }
    )
    patterns.append(
        {
            "label": "SKILL",
            "pattern": [{"LOWER": "node"}, {"TEXT": "."}, {"LOWER": "js"}],
            "id": "Node.js",
        }
    )
    patterns.append(
        {
            "label": "SKILL",
            "pattern": [{"LOWER": "react"}, {"TEXT": "."}, {"LOWER": "js"}],
            "id": "React.js",
        }
    )
    patterns.append(
        {
            "label": "SKILL",
            "pattern": [{"LOWER": "vue"}, {"TEXT": "."}, {"LOWER": "js"}],
            "id": "Vue.js",
        }
    )
    patterns.append(
        {
            "label": "SKILL",
            "pattern": [{"LOWER": "next"}, {"TEXT": "."}, {"LOWER": "js"}],
            "id": "Next.js",
        }
    )
    ruler.add_patterns(patterns)


@lru_cache(maxsize=1)
def _load_embedding_model() -> SentenceTransformer:
    return SentenceTransformer("all-MiniLM-L6-v2")


def extract_text(pdf_path: str) -> str:
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")
    if path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported")

    blocks_by_page: list[str] = []
    with fitz.open(path) as document:
        for page in document:
            blocks = [
                block
                for block in page.get_text("blocks")
                if len(block) >= 5 and block[4].strip()
            ]
            blocks.sort(key=lambda block: (round(block[0] / 100), block[1], block[0]))
            blocks_by_page.extend(block[4].strip() for block in blocks)

    text = "\n".join(blocks_by_page).strip()
    if len(text) < 20:
        raise ValueError(
            "Extracted text is too short. Scanned/image-only PDFs are outside the current thesis scope."
        )
    return text


def extract_skills(text: str) -> list[str]:
    nlp = _load_nlp()
    doc = nlp(text)
    skills: dict[str, str] = {}

    for ent in doc.ents:
        if ent.label_ == "SKILL":
            canonical = ent.ent_id_ or ent.text
            canonical = _canonical_skill(canonical)
            skills[_normalize_skill(canonical)] = canonical

    for token in doc:
        if token.text == "Go" and _is_go_programming_context(token):
            skills["go"] = "Go"
        if token.text == "R" and _is_r_programming_context(token):
            skills["r"] = "R"

    return sorted(skills.values(), key=str.lower)


def _is_go_programming_context(token: spacy.tokens.Token) -> bool:
    context = token.doc[max(0, token.i - 5) : min(len(token.doc), token.i + 6)]
    context_terms = {
        "programming",
        "language",
        "developer",
        "backend",
        "microservices",
        "golang",
        "api",
        "apis",
    }
    return any(term.lower_ in context_terms for term in context)


def _is_r_programming_context(token: spacy.tokens.Token) -> bool:
    context = token.doc[max(0, token.i - 5) : min(len(token.doc), token.i + 6)]
    context_terms = {
        "analytics",
        "data",
        "developer",
        "language",
        "programming",
        "statistics",
        "visualization",
    }
    return any(term.lower_ in context_terms for term in context)


def generate_semantic_vector(text: str) -> list[float]:
    if not text.strip():
        raise ValueError("Cannot generate a semantic vector for empty text")
    model = _load_embedding_model()
    vector = model.encode([text], normalize_embeddings=False)[0].tolist()
    if len(vector) != 384:
        raise ValueError(f"Expected a 384-dimensional vector, got {len(vector)}")
    return vector


def calculate_cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    a = np.asarray(vec_a, dtype=np.float32)
    b = np.asarray(vec_b, dtype=np.float32)
    if a.shape != b.shape:
        raise ValueError(f"Vector dimensions differ: {a.shape} != {b.shape}")
    if not np.any(a) or not np.any(b):
        raise ValueError("Cosine similarity is undefined for zero vectors")
    similarity = 1 - cosine(a, b)
    return round(float(similarity * 100), 2)


def calculate_skill_gaps(
    required_skills: Iterable[str], candidate_skills: Iterable[str]
) -> list[str]:
    candidate_lookup = {_normalize_skill(_canonical_skill(skill)) for skill in candidate_skills}
    gaps = {
        skill.strip()
        for skill in required_skills
        if skill.strip() and _normalize_skill(_canonical_skill(skill)) not in candidate_lookup
    }
    return sorted(gaps, key=str.lower)


def _canonical_skill(skill: str) -> str:
    normalized = _normalize_skill(skill).replace("/", " ")
    return SKILL_ALIASES.get(normalized, skill.strip())


def _normalize_skill(skill: str) -> str:
    return " ".join(skill.casefold().strip().split())

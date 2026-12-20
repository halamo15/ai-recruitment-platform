"""Evaluation service.

MOCK mode: deterministic keyword-overlap scoring so the UiPath side can be
developed and tested end-to-end without an OpenAI key.
RAG mode: placeholder - will hold chunking + embeddings + ChromaDB + LLM grading.
"""
import re

from app.core.config import settings
from app.schemas.evaluation import CandidateEvaluationItem

_STOPWORDS = {
    "the", "and", "for", "with", "you", "are", "our", "will", "have", "has",
    "that", "this", "from", "your", "all", "any", "can", "a", "of", "to", "in",
    "on", "or", "an", "is", "as", "by", "at", "be", "we", "it",
}


def _keywords(text: str) -> set[str]:
    words = re.findall(r"[A-Za-z][A-Za-z+#.\-]{2,}", text.lower())
    return {w for w in words if w not in _STOPWORDS}


def _guess_name(cv_text: str, filename: str) -> str:
    first_line = cv_text.strip().splitlines()[0].strip() if cv_text.strip() else ""
    if 2 <= len(first_line) <= 40:
        return first_line
    return filename.rsplit(".", 1)[0]


def _mock_evaluate(jd_text: str, cv_text: str, filename: str) -> CandidateEvaluationItem:
    jd_kw, cv_kw = _keywords(jd_text), _keywords(cv_text)
    matched = jd_kw & cv_kw
    score = round(100 * len(matched) / len(jd_kw)) if jd_kw else 0
    status = "Pass" if score >= settings.pass_threshold else "Fail"
    top = ", ".join(sorted(matched)[:8]) or "none"
    if status == "Pass":
        summary = f"Candidate matches {score}% of the job keywords (e.g. {top})."
        task = (
            "Technical task: build a small automation/API solution relevant to the "
            "role, push it to a Git repo, and include a short README (48h deadline)."
        )
    else:
        summary = f"Profile covers only {score}% of the core requirements."
        task = None
    return CandidateEvaluationItem(
        filename=filename,
        candidate_name=_guess_name(cv_text, filename),
        match_score=score,
        status=status,
        summary=summary,
        technical_task=task,
    )


def evaluate_candidates(
    jd_text: str, cvs: list[tuple[str, str]]
) -> list[CandidateEvaluationItem]:
    if settings.evaluation_mode.upper() == "RAG":
        raise NotImplementedError("RAG mode is the next step (ChromaDB + gpt-4o-mini)")
    return [_mock_evaluate(jd_text, text, name) for name, text in cvs]

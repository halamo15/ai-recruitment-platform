from typing import Literal, Optional

from pydantic import BaseModel, Field


class CandidateEvaluationItem(BaseModel):
    filename: str
    candidate_name: Optional[str] = None
    match_score: int = Field(ge=0, le=100)
    status: Literal["Pass", "Fail"]
    summary: str
    technical_task: Optional[str] = None


class ProcessCandidatesResponse(BaseModel):
    job_description_filename: str
    threshold: int
    total_candidates: int
    results: list[CandidateEvaluationItem]

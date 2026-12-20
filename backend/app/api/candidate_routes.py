from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.config import settings
from app.schemas.evaluation import ProcessCandidatesResponse
from app.services import pdf_parser, rag_service

router = APIRouter(prefix="/api/v1", tags=["candidates"])


async def _read_pdf(upload: UploadFile) -> bytes:
    data = await upload.read()
    if not data:
        raise HTTPException(400, f"File '{upload.filename}' is empty")
    if len(data) > settings.max_file_size_mb * 1024 * 1024:
        raise HTTPException(400, f"File '{upload.filename}' exceeds size limit")
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, f"File '{upload.filename}' is not a PDF")
    return data


@router.post("/process-candidates", response_model=ProcessCandidatesResponse)
async def process_candidates(
    job_description: UploadFile = File(...),
    cvs: list[UploadFile] = File(...),
):
    if not cvs:
        raise HTTPException(400, "At least one CV is required")

    try:
        jd_text = pdf_parser.extract_text(await _read_pdf(job_description))
        cv_texts = [
            (cv.filename or "cv.pdf", pdf_parser.extract_text(await _read_pdf(cv)))
            for cv in cvs
        ]
    except pdf_parser.PDFParseError as exc:
        raise HTTPException(422, str(exc)) from exc

    results = rag_service.evaluate_candidates(jd_text, cv_texts)
    return ProcessCandidatesResponse(
        job_description_filename=job_description.filename or "job_description.pdf",
        threshold=settings.pass_threshold,
        total_candidates=len(results),
        results=results,
    )

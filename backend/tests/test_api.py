import io

from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

from app.main import app

client = TestClient(app)


def make_pdf(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    y = 800
    for line in lines:
        c.drawString(50, y, line)
        y -= 20
    c.save()
    return buf.getvalue()


JD = make_pdf(["Job: RPA Developer", "Python UiPath REFramework Orchestrator automation API"])
GOOD_CV = make_pdf(["Hala Elshafey", "Python UiPath REFramework Orchestrator automation API developer"])
BAD_CV = make_pdf(["John Baker", "Pastry chef with bread and cake experience"])


def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_pass_and_fail():
    r = client.post(
        "/api/v1/process-candidates",
        files=[
            ("job_description", ("jd.pdf", JD, "application/pdf")),
            ("cvs", ("good.pdf", GOOD_CV, "application/pdf")),
            ("cvs", ("bad.pdf", BAD_CV, "application/pdf")),
        ],
    )
    assert r.status_code == 200, r.text
    body = r.json()
    by_name = {x["filename"]: x for x in body["results"]}
    assert by_name["good.pdf"]["status"] == "Pass"
    assert by_name["good.pdf"]["technical_task"]
    assert by_name["bad.pdf"]["status"] == "Fail"
    assert by_name["bad.pdf"]["technical_task"] is None


def test_not_a_pdf_returns_400():
    r = client.post(
        "/api/v1/process-candidates",
        files=[
            ("job_description", ("jd.pdf", JD, "application/pdf")),
            ("cvs", ("fake.pdf", b"hello", "application/pdf")),
        ],
    )
    assert r.status_code == 400

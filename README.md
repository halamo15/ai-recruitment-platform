# AI Recruitment Platform

CV screening powered by RAG (backend) and orchestrated by UiPath REFramework (robot).

```
.
├─ backend/   FastAPI service: PDF parsing, evaluation (MOCK now, RAG next), Pydantic contracts
└─ uipath/    Dispatcher + Performer (REFramework), modular workflows, Config.xlsx
```

## Run the backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
# http://localhost:8000/docs
pytest
```

## UiPath
See [uipath/docs/modules.md](uipath/docs/modules.md) for module contracts and Studio wiring.

## Roadmap
- [x] Backend skeleton + MOCK evaluation
- [x] UiPath module contracts + Config
- [ ] Build XAML modules in Studio
- [ ] RAG mode (ChromaDB + gpt-4o-mini)
- [ ] Dispatcher (HR mailbox)

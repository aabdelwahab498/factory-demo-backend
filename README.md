# Universal AI Software Factory — Control Plane Backend (lightweight)

Single-file FastAPI service implementing the `LOVABLE_FACTORY_API_CONTRACT`
endpoints so the published Lovable console runs against a real API.
Dependencies: fastapi + uvicorn only. In-memory state, seeded sample projects.

## Run locally
```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
# check: curl http://localhost:8000/health
```

## Deploy options
- **Docker (VPS):** `docker build -t factory-api . && docker run -d -p 8000:8000 factory-api`
- **Render/Railway/Fly free tier:** point the service at this folder; start command
  `uvicorn main:app --host 0.0.0.0 --port $PORT`.

## Connect the Lovable frontend
Set the frontend env var to the deployed API base URL and republish:
```
VITE_FACTORY_API_URL=https://<your-api-domain>
```

# AI Echoes Studio

FastAPI application for publishing verified government-scheme information.

## Run locally

```bash
cd backend
python -m uvicorn main:app --reload
```

Open `http://127.0.0.1:8000`.

## Deploy to Render

1. Push this repository to GitHub.
2. In Render, choose **New > Blueprint** and select the repository.
3. Render reads `render.yaml` and creates a free web service.
4. Set these environment variables in Render:
   - `ADMIN_USERNAME`: your admin login username
   - `ADMIN_PASSWORD`: a strong admin password
   - `ANTHROPIC_API_KEY`: optional; use this for AI-generated multilingual drafts
   - `SECRET_KEY`: Render may generate this automatically

Render will run:

```text
pip install -r backend/requirements.txt
cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT
```

## Storage note

This project currently uses SQLite. On Render's free web tier, the local database and uploaded media are ephemeral: they can be deleted when the service restarts or redeploys. Add a persistent disk or migrate to a hosted PostgreSQL database before storing important production data.

# AI Echoes Studio

FastAPI application for publishing verified government-scheme information.

## Run locally

```bash
cd backend
python -m uvicorn main:app --reload
```

Open `http://127.0.0.1:8000`. Local development uses SQLite unless `DATABASE_URL` is set.

## Deploy to Render

1. Push this repository to GitHub.
2. In Render, choose **New > Blueprint** and select the repository.
3. Render creates the PostgreSQL database and web service from `render.yaml`.
4. Set these environment variables in Render:
   - `ADMIN_USERNAME`: your admin login username
   - `ADMIN_PASSWORD`: a strong admin password
   - `ANTHROPIC_API_KEY`: optional; use this for AI-generated multilingual drafts
   - `SECRET_KEY`: Render may generate this automatically
   - `DATABASE_URL`: automatically supplied from the Render PostgreSQL database

Render runs:

```text
pip install -r backend/requirements.txt
cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT
```

## Persistent storage

When `DATABASE_URL` is set, the app stores users, requests, guides, and content in PostgreSQL. Without `DATABASE_URL`, it uses local SQLite at `backend/echoes.db` for development.

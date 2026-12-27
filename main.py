import os
import secrets
from datetime import date

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Form
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

load_dotenv()

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "change-me")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")

app = FastAPI(title="AI ECHOES Content Studio")
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY)
templates = Jinja2Templates(directory="templates")

DISCLAIMER_EN = (
    "AI ECHOES is an independent information channel, not a government "
    "website or authority. Rules can change; verify details with the "
    "official department or portal before applying."
)
DISCLAIMER_HI = (
    "AI ECHOES एक स्वतंत्र सूचना चैनल है, सरकारी वेबसाइट या प्राधिकरण नहीं। "
    "नियम बदल सकते हैं; आवेदन से पहले संबंधित विभाग या आधिकारिक पोर्टल से जानकारी की पुष्टि करें।"
)

# In-memory store for now. We will move this to a database in the next step.
SCHEMES = []


def is_logged_in(request: Request) -> bool:
    return request.session.get("user") == ADMIN_USERNAME


def generate_drafts(s: dict) -> dict:
    """Placeholder generator. Replace the body with a real AI call later.
    It only uses facts you typed in; it never invents details."""
    name = s["name"]
    hi_script = (
        f"योजना: {name}\n"
        f"विभाग: {s['department']}\n"
        f"कौन आवेदन कर सकता है: {s['eligibility']}\n"
        f"क्या लाभ मिलेगा: {s['benefit']}\n"
        f"आवेदन कैसे करें: {s['process']}\n"
        f"ज़रूरी दस्तावेज़: {s['documents']}\n"
        f"अंतिम तिथि: {s['deadline'] or 'पुष्टि नहीं हुई'}\n"
        f"आधिकारिक लिंक: {s['source_url']}\n\n"
        f"{DISCLAIMER_HI}"
    )
    en_script = (
        f"Scheme: {name}\n"
        f"Department: {s['department']}\n"
        f"Who can apply: {s['eligibility']}\n"
        f"What you get: {s['benefit']}\n"
        f"How to apply: {s['process']}\n"
        f"Documents needed: {s['documents']}\n"
        f"Last date: {s['deadline'] or 'not confirmed'}\n"
        f"Official link: {s['source_url']}\n\n"
        f"{DISCLAIMER_EN}"
    )
    post = (
        f"{name} - key facts\n"
        f"Eligibility: {s['eligibility']}\n"
        f"Benefit: {s['benefit']}\n"
        f"Apply: {s['source_url']}\n"
        f"Checked on {s['date_checked']}. Verify with the official portal."
    )
    checklist = [
        "Source URL is an official government site",
        "Eligibility matches the official text in meaning",
        "Benefit amount and limits checked individually",
        "Deadline and application link checked and still open",
        "Documents list separates mandatory from commonly requested",
        "Language reviewed by a native speaker",
        "Disclaimer and source link are visible",
    ]
    return {
        "hi_script": hi_script,
        "en_script": en_script,
        "post": post,
        "checklist": checklist,
    }


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    if not is_logged_in(request):
        return RedirectResponse("/login", status_code=303)
    return RedirectResponse("/dashboard", status_code=303)


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html", {"error": None})


@app.post("/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    ok_user = secrets.compare_digest(username, ADMIN_USERNAME)
    ok_pass = secrets.compare_digest(password, ADMIN_PASSWORD)
    if ok_user and ok_pass:
        request.session["user"] = ADMIN_USERNAME
        return RedirectResponse("/dashboard", status_code=303)
    return templates.TemplateResponse(
        request, "login.html", {"error": "Wrong username or password"}, status_code=401
    )


@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    if not is_logged_in(request):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(
        request, "dashboard.html", {"schemes": SCHEMES, "user": ADMIN_USERNAME}
    )


@app.get("/scheme/new", response_class=HTMLResponse)
def scheme_form(request: Request):
    if not is_logged_in(request):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(
        request, "scheme_form.html", {"today": date.today().isoformat()}
    )


@app.post("/scheme/new")
def scheme_create(
    request: Request,
    name: str = Form(...),
    department: str = Form(...),
    level: str = Form(...),
    source_url: str = Form(...),
    date_checked: str = Form(...),
    eligibility: str = Form(...),
    benefit: str = Form(...),
    process: str = Form(...),
    documents: str = Form(""),
    deadline: str = Form(""),
):
    if not is_logged_in(request):
        return RedirectResponse("/login", status_code=303)
    scheme = {
        "id": len(SCHEMES) + 1,
        "name": name,
        "department": department,
        "level": level,
        "source_url": source_url,
        "date_checked": date_checked,
        "eligibility": eligibility,
        "benefit": benefit,
        "process": process,
        "documents": documents,
        "deadline": deadline,
        "status": "Draft - needs verification",
    }
    scheme["drafts"] = generate_drafts(scheme)
    SCHEMES.append(scheme)
    return RedirectResponse(f"/scheme/{scheme['id']}", status_code=303)


@app.get("/scheme/{scheme_id}", response_class=HTMLResponse)
def scheme_view(request: Request, scheme_id: int):
    if not is_logged_in(request):
        return RedirectResponse("/login", status_code=303)
    scheme = next((s for s in SCHEMES if s["id"] == scheme_id), None)
    if not scheme:
        return RedirectResponse("/dashboard", status_code=303)
    return templates.TemplateResponse(request, "result.html", {"s": scheme})


@app.post("/scheme/{scheme_id}/verify")
def scheme_verify(request: Request, scheme_id: int):
    if not is_logged_in(request):
        return RedirectResponse("/login", status_code=303)
    for s in SCHEMES:
        if s["id"] == scheme_id:
            s["status"] = f"Verified by {ADMIN_USERNAME} on {date.today().isoformat()}"
    return RedirectResponse(f"/scheme/{scheme_id}", status_code=303)

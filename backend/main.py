import json
import os
import re
import secrets
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import RedirectResponse, HTMLResponse, FileResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

load_dotenv()

import ai
import db
import publish
from data import STATES, UNION_TERRITORIES, DEPARTMENTS, SCHEMES, DISTRICTS, FEE_RUPEES, GUIDE_PERCENT

BASE = os.path.dirname(os.path.abspath(__file__))
MEDIA_DIR = os.path.join(BASE, "media")
os.makedirs(MEDIA_DIR, exist_ok=True)

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "change-me")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")

CHECKS = [
    ("chk_sources", "I compared every fact with the official sources on the scheme page"),
    ("chk_numbers", "Amounts, percentages and dates match the sources exactly"),
    ("chk_language", "A fluent reader checked the language and the meaning"),
    ("chk_visuals", "The poster and video show the right names, numbers and dates"),
    ("chk_notconfirmed", "Nothing listed as 'not confirmed' is stated as fact"),
]


@asynccontextmanager
async def lifespan(app):
    db.init()
    # The admin account always follows the values in .env
    row = db.one("select id from users where username=?", (ADMIN_USERNAME,))
    if row:
        db.run("update users set pw_hash=?, role='admin' where id=?", (db.hash_pw(ADMIN_PASSWORD), row["id"]))
    else:
        db.run("insert into users(username,pw_hash,role,created_at) values(?,?,?,?)",
               (ADMIN_USERNAME, db.hash_pw(ADMIN_PASSWORD), "admin", db.now()))
    yield


app = FastAPI(title="AI ECHOES", lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY)
templates = Jinja2Templates(directory="templates")


# ---------------- helpers ----------------

def slugify(name: str) -> str:
    return name.lower().replace("&", "and").replace(" ", "-")


def current_user(request: Request):
    uid = request.session.get("uid")
    if not uid:
        return None
    row = db.one("select id, username, role, full_name, phone, district, approved from users where id=?", (uid,))
    return dict(row) if row else None


def render(request: Request, name: str, status_code: int = 200, **ctx):
    ctx["user"] = current_user(request)
    ctx["flash"] = request.session.pop("flash", None)
    return templates.TemplateResponse(request, name, ctx, status_code=status_code)


def flash(request: Request, msg: str):
    request.session["flash"] = msg


STAFF = ("admin", "editor")
HOME = {"admin": "/studio", "editor": "/studio", "applicant": "/my", "guide": "/guide"}


def staff_user(request: Request):
    u = current_user(request)
    return u if u and u["role"] in STAFF else None


def role_user(request: Request, role: str):
    u = current_user(request)
    return u if u and u["role"] == role else None


def item_view(row):
    d = dict(row)
    for k in ("poster_points", "slides", "hashtags", "post_log"):
        d[k] = json.loads(d.get(k) or "[]")
    return d


def get_item(item_id: int, user):
    row = db.one(
        "select items.*, users.username as author from items "
        "join users on users.id = items.created_by where items.id=?", (item_id,))
    if not row:
        return None
    if user["role"] != "admin" and row["created_by"] != user["id"]:
        return None
    return item_view(row)


def full_text(item: dict, scheme: dict) -> str:
    parts = [item["post_text"].strip()]
    if item["hashtags"]:
        parts.append(" ".join(item["hashtags"]))
    parts.append((item["disclaimer"] or ai.DISCLAIMER_EN).strip())
    parts.append("Official portal: " + scheme["apply_url"])
    parts.append("Checked: " + scheme["last_checked"])
    return "\n\n".join(p for p in parts if p)


# ---------------- public pages ----------------

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    states = [{"name": n, "slug": slugify(n), "live": n in DEPARTMENTS} for n in STATES]
    uts = [{"name": n, "slug": slugify(n), "live": n in DEPARTMENTS} for n in UNION_TERRITORIES]
    return render(request, "home.html", states=states, uts=uts)


def find_state(slug: str):
    for name in STATES + UNION_TERRITORIES:
        if slugify(name) == slug:
            return name
    return None


@app.get("/state/{slug}", response_class=HTMLResponse)
def state_page(request: Request, slug: str):
    state = find_state(slug)
    if not state:
        return RedirectResponse("/", status_code=303)
    depts = []
    for d in DEPARTMENTS.get(state, []):
        n = sum(1 for s in SCHEMES.values() if s["state"] == state and d in s["departments"])
        depts.append({"name": d, "slug": slugify(d), "count": n})
    return render(request, "state.html", state=state, state_slug=slug, departments=depts)


@app.get("/state/{slug}/{dept_slug}", response_class=HTMLResponse)
def department_page(request: Request, slug: str, dept_slug: str):
    state = find_state(slug)
    if not state:
        return RedirectResponse("/", status_code=303)
    dept = next((d for d in DEPARTMENTS.get(state, []) if slugify(d) == dept_slug), None)
    if not dept:
        return RedirectResponse(f"/state/{slug}", status_code=303)
    schemes = [{"slug": k, **v} for k, v in SCHEMES.items()
               if v["state"] == state and dept in v["departments"]]
    return render(request, "department.html", state=state, state_slug=slug, dept=dept, schemes=schemes)


@app.get("/schemes/{slug}", response_class=HTMLResponse)
def scheme_page(request: Request, slug: str):
    s = SCHEMES.get(slug)
    if not s:
        return RedirectResponse("/", status_code=303)
    return render(request, "scheme.html", s=s, slug=slug, state_slug=slugify(s["state"]),
                  langs=ai.LANGUAGES, fee=FEE_RUPEES)


# ---------------- login ----------------

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return render(request, "login.html", error=None)


@app.post("/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    row = db.one("select * from users where username=?", (username.strip(),))
    if row and db.check_pw(password, row["pw_hash"]):
        request.session["uid"] = row["id"]
        return RedirectResponse(HOME.get(row["role"], "/"), status_code=303)
    return templates.TemplateResponse(
        request, "login.html", {"error": "Wrong username or password", "user": None, "flash": None},
        status_code=401)


@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=303)


# ---------------- studio (editors and admins) ----------------

@app.get("/studio", response_class=HTMLResponse)
def studio(request: Request):
    u = staff_user(request)
    if not u:
        return RedirectResponse("/login", status_code=303)
    sql = ("select items.*, users.username as author from items "
           "join users on users.id = items.created_by ")
    if u["role"] == "admin":
        rows = db.q(sql + "order by items.id desc")
    else:
        rows = db.q(sql + "where items.created_by=? order by items.id desc", (u["id"],))
    return render(request, "studio.html", items=[dict(r) for r in rows],
                  schemes=SCHEMES, langs=ai.LANGUAGES)


@app.post("/studio/new")
def studio_new(request: Request, scheme_slug: str = Form(...), language: str = Form("en")):
    u = staff_user(request)
    if not u:
        return RedirectResponse("/login", status_code=303)
    if scheme_slug not in SCHEMES or language not in ai.LANGUAGES:
        return RedirectResponse("/studio", status_code=303)
    new_id = db.run(
        "insert into items(scheme_slug,language,created_by,status,created_at,updated_at) values(?,?,?,?,?,?)",
        (scheme_slug, language, u["id"], "draft", db.now(), db.now()))
    return RedirectResponse(f"/studio/{new_id}", status_code=303)


@app.get("/studio/{item_id}", response_class=HTMLResponse)
def studio_item(request: Request, item_id: int):
    u = staff_user(request)
    if not u:
        return RedirectResponse("/login", status_code=303)
    item = get_item(item_id, u)
    if not item:
        return RedirectResponse("/studio", status_code=303)
    scheme = SCHEMES[item["scheme_slug"]]
    can_edit = item["status"] in ("draft", "rejected")
    js = {"id": item_id, "rtl": item["language"] in ai.RTL, "scheme": scheme["name"],
          "source": scheme["apply_url"], "checked": scheme["last_checked"], "canEdit": can_edit}
    return render(request, "studio_item.html", item=item, scheme=scheme, can_edit=can_edit,
                  langs=ai.LANGUAGES, checks=CHECKS, platforms=publish.PLATFORMS, js=js,
                  preview_text=full_text(item, scheme))


@app.post("/studio/{item_id}/generate")
def studio_generate(request: Request, item_id: int, language: str = Form(...)):
    u = staff_user(request)
    if not u:
        return RedirectResponse("/login", status_code=303)
    item = get_item(item_id, u)
    if not item or item["status"] not in ("draft", "rejected") or language not in ai.LANGUAGES:
        return RedirectResponse("/studio", status_code=303)
    try:
        out = ai.generate(SCHEMES[item["scheme_slug"]], language)
    except Exception as e:
        flash(request, f"Could not write the draft: {str(e)[:300]}")
        return RedirectResponse(f"/studio/{item_id}", status_code=303)
    db.run(
        "update items set language=?, post_text=?, poster_title=?, poster_points=?, slides=?, "
        "hashtags=?, disclaimer=?, updated_at=? where id=?",
        (language, out["post_text"], out["poster_title"],
         json.dumps(out["poster_points"], ensure_ascii=False),
         json.dumps(out["slides"], ensure_ascii=False),
         json.dumps(out["hashtags"], ensure_ascii=False),
         out["disclaimer"], db.now(), item_id))
    flash(request, "Draft written. Read every line against the sources before you continue.")
    return RedirectResponse(f"/studio/{item_id}", status_code=303)


@app.post("/studio/{item_id}/save")
def studio_save(request: Request, item_id: int,
                post_text: str = Form(""), poster_title: str = Form(""),
                poster_points: str = Form(""), slides: str = Form(""),
                hashtags: str = Form(""), disclaimer: str = Form("")):
    u = staff_user(request)
    if not u:
        return RedirectResponse("/login", status_code=303)
    item = get_item(item_id, u)
    if not item or item["status"] not in ("draft", "rejected"):
        return RedirectResponse("/studio", status_code=303)
    points = [l.strip() for l in poster_points.splitlines() if l.strip()]
    slide_list = []
    for l in slides.splitlines():
        if l.strip():
            t, _, b = l.partition("|")
            slide_list.append({"title": t.strip(), "text": b.strip()})
    tags = hashtags.split()
    db.run(
        "update items set post_text=?, poster_title=?, poster_points=?, slides=?, hashtags=?, "
        "disclaimer=?, updated_at=? where id=?",
        (post_text.strip(), poster_title.strip(), json.dumps(points, ensure_ascii=False),
         json.dumps(slide_list, ensure_ascii=False), json.dumps(tags, ensure_ascii=False),
         disclaimer.strip(), db.now(), item_id))
    flash(request, "Saved.")
    return RedirectResponse(f"/studio/{item_id}", status_code=303)


@app.post("/studio/{item_id}/media")
async def studio_media(request: Request, item_id: int, kind: str = Form(...),
                       file: UploadFile = File(...)):
    u = staff_user(request)
    if not u:
        return JSONResponse({"ok": False, "error": "Not logged in"}, status_code=401)
    item = get_item(item_id, u)
    if not item or item["status"] not in ("draft", "rejected"):
        return JSONResponse({"ok": False, "error": "Not allowed"}, status_code=403)
    ext = os.path.splitext(file.filename or "")[1].lower().lstrip(".")
    if kind == "image" and ext != "png":
        return JSONResponse({"ok": False, "error": "Image must be PNG"}, status_code=400)
    if kind == "video" and ext not in ("mp4", "webm"):
        return JSONResponse({"ok": False, "error": "Video must be MP4 or WebM"}, status_code=400)
    if kind not in ("image", "video"):
        return JSONResponse({"ok": False, "error": "Bad kind"}, status_code=400)
    name = f"{item_id}_{kind}_{secrets.token_hex(4)}.{ext}"
    with open(os.path.join(MEDIA_DIR, name), "wb") as f:
        f.write(await file.read())
    col = "image_file" if kind == "image" else "video_file"
    db.run(f"update items set {col}=?, updated_at=? where id=?", (name, db.now(), item_id))
    return JSONResponse({"ok": True, "url": f"/media/{name}"})


@app.get("/media/{name}")
def media(request: Request, name: str):
    if not staff_user(request):
        return RedirectResponse("/login", status_code=303)
    path = os.path.join(MEDIA_DIR, os.path.basename(name))
    if not os.path.exists(path):
        return RedirectResponse("/studio", status_code=303)
    return FileResponse(path)


@app.post("/studio/{item_id}/submit")
async def studio_submit(request: Request, item_id: int):
    u = staff_user(request)
    if not u:
        return RedirectResponse("/login", status_code=303)
    item = get_item(item_id, u)
    if not item or item["status"] not in ("draft", "rejected"):
        return RedirectResponse("/studio", status_code=303)
    form = await request.form()
    missing = [label for key, label in CHECKS if form.get(key) != "on"]
    if missing:
        flash(request, "Tick every verification box before submitting.")
    elif not item["post_text"].strip():
        flash(request, "The post text is empty. Write the draft first.")
    elif not item["image_file"]:
        flash(request, "Make the poster image first (and save changes before you submit).")
    else:
        db.run("update items set status='submitted', review_note='', updated_at=? where id=?",
               (db.now(), item_id))
        flash(request, "Submitted for approval. An admin will review it.")
    return RedirectResponse(f"/studio/{item_id}", status_code=303)


# ---------------- approvals (admin only) ----------------

def admin_only(request: Request):
    u = current_user(request)
    if not u:
        return None, RedirectResponse("/login", status_code=303)
    if u["role"] != "admin":
        return None, RedirectResponse("/studio", status_code=303)
    return u, None


@app.get("/approvals", response_class=HTMLResponse)
def approvals(request: Request):
    u, redirect = admin_only(request)
    if redirect:
        return redirect
    rows = db.q("select items.*, users.username as author from items join users on "
                "users.id = items.created_by where items.status in ('submitted','approved') "
                "order by items.id desc")
    return render(request, "approvals.html", items=[dict(r) for r in rows], schemes=SCHEMES,
                  langs=ai.LANGUAGES)


@app.post("/studio/{item_id}/approve")
def approve(request: Request, item_id: int, platforms: list[str] = Form(default=[])):
    u, redirect = admin_only(request)
    if redirect:
        return redirect
    item = get_item(item_id, u)
    if not item or item["status"] not in ("submitted", "approved"):
        return RedirectResponse("/approvals", status_code=303)
    scheme = SCHEMES[item["scheme_slug"]]
    image_path = os.path.join(MEDIA_DIR, item["image_file"]) if item["image_file"] else ""
    chosen = [p for p in platforms if p in publish.PLATFORMS]
    results = publish.publish(chosen, full_text(item, scheme), item["poster_title"], image_path) if chosen else []
    log = item["post_log"] + [{"at": db.now(), "by": u["username"], "results": results}]
    status = "posted" if any(r["ok"] for r in results) else "approved"
    db.run("update items set status=?, reviewer=?, post_log=?, updated_at=? where id=?",
           (status, u["username"], json.dumps(log, ensure_ascii=False), db.now(), item_id))
    flash(request, "Approved and posted." if status == "posted" else
          "Approved. Nothing was posted yet; see the results below.")
    return RedirectResponse(f"/studio/{item_id}", status_code=303)


@app.post("/studio/{item_id}/reject")
def reject(request: Request, item_id: int, note: str = Form("")):
    u, redirect = admin_only(request)
    if redirect:
        return redirect
    item = get_item(item_id, u)
    if item and item["status"] in ("submitted", "approved"):
        db.run("update items set status='rejected', reviewer=?, review_note=?, updated_at=? where id=?",
               (u["username"], note.strip(), db.now(), item_id))
        flash(request, "Sent back to the writer.")
    return RedirectResponse("/approvals", status_code=303)


# ---------------- users (admin only) ----------------

@app.get("/users", response_class=HTMLResponse)
def users(request: Request):
    u, redirect = admin_only(request)
    if redirect:
        return redirect
    rows = db.q("select id, username, role, created_at from users where role in ('admin','editor') order by id")
    return render(request, "users.html", rows=[dict(r) for r in rows])


@app.post("/users/new")
def users_new(request: Request, username: str = Form(...), password: str = Form(...),
              role: str = Form("editor")):
    u, redirect = admin_only(request)
    if redirect:
        return redirect
    username = username.strip()
    if len(password) < 8 or not username:
        flash(request, "Username is required and the password needs at least 8 characters.")
    elif db.one("select id from users where username=?", (username,)):
        flash(request, "That username already exists.")
    else:
        db.run("insert into users(username,pw_hash,role,created_at) values(?,?,?,?)",
               (username, db.hash_pw(password), "admin" if role == "admin" else "editor", db.now()))
        flash(request, f"Account '{username}' created.")
    return RedirectResponse("/users", status_code=303)


# ======================================================================
# MARKETPLACE: Applicants ask for help, Guides give it, Admin assigns
# ======================================================================

PHONE_RE = re.compile(r"^[6-9]\d{9}$")
OPEN_STATUSES = ("new", "assigned", "guide_done")


def check_registration(full_name, phone, district, password, consent):
    if len(full_name.strip()) < 2:
        return "Enter your full name."
    if not PHONE_RE.match(phone):
        return "Enter a valid 10-digit mobile number."
    if district not in DISTRICTS:
        return "Choose your district."
    if len(password) < 8:
        return "Your password needs at least 8 characters."
    if consent != "on":
        return "Please tick the consent box to continue."
    if db.one("select id from users where username=?", (phone,)):
        return "This phone number is already registered. Please log in."
    return None


@app.get("/register", response_class=HTMLResponse)
def register_choice(request: Request):
    return render(request, "register.html")


@app.get("/register/applicant", response_class=HTMLResponse)
def register_applicant_page(request: Request):
    return render(request, "register_applicant.html", districts=DISTRICTS, error=None, f={}, fee=FEE_RUPEES)


@app.post("/register/applicant")
def register_applicant(request: Request, full_name: str = Form(...), phone: str = Form(...),
                       district: str = Form(...), password: str = Form(...), consent: str = Form("")):
    phone = phone.strip()
    err = check_registration(full_name, phone, district, password, consent)
    if err:
        return render(request, "register_applicant.html", status_code=400, districts=DISTRICTS,
                      error=err, f={"full_name": full_name, "phone": phone, "district": district}, fee=FEE_RUPEES)
    uid = db.run(
        "insert into users(username,pw_hash,role,created_at,full_name,phone,district,approved,consent_at) "
        "values(?,?,?,?,?,?,?,?,?)",
        (phone, db.hash_pw(password), "applicant", db.now(), full_name.strip(), phone, district, 1, db.now()))
    request.session["uid"] = uid
    flash(request, "Welcome. You can now ask for help with a scheme.")
    return RedirectResponse("/my", status_code=303)


@app.get("/register/guide", response_class=HTMLResponse)
def register_guide_page(request: Request):
    return render(request, "register_guide.html", districts=DISTRICTS, langs=ai.LANGUAGES,
                  error=None, f={}, picked=[])


@app.post("/register/guide")
def register_guide(request: Request, full_name: str = Form(...), phone: str = Form(...),
                   district: str = Form(...), password: str = Form(...), consent: str = Form(""),
                   languages: list[str] = Form(default=[]), experience: str = Form("")):
    phone = phone.strip()
    langs = [l for l in languages if l in ai.LANGUAGES]
    err = check_registration(full_name, phone, district, password, consent)
    if not err and not langs:
        err = "Choose at least one language you can help in."
    if err:
        return render(request, "register_guide.html", status_code=400, districts=DISTRICTS, langs=ai.LANGUAGES,
                      error=err, f={"full_name": full_name, "phone": phone, "district": district,
                                    "experience": experience}, picked=langs)
    uid = db.run(
        "insert into users(username,pw_hash,role,created_at,full_name,phone,district,languages,experience,approved,consent_at) "
        "values(?,?,?,?,?,?,?,?,?,?,?)",
        (phone, db.hash_pw(password), "guide", db.now(), full_name.strip(), phone, district,
         ",".join(langs), experience.strip()[:300], 0, db.now()))
    request.session["uid"] = uid
    flash(request, "Registered. An admin will review your profile before you can receive requests.")
    return RedirectResponse("/guide", status_code=303)


# ---------------- applicant ----------------

@app.get("/my", response_class=HTMLResponse)
def my_requests(request: Request):
    u = role_user(request, "applicant")
    if not u:
        return RedirectResponse("/login", status_code=303)
    rows = db.q(
        "select r.*, g.full_name as guide_name, g.phone as guide_phone from help_requests r "
        "left join users g on g.id = r.guide_id where r.applicant_id=? order by r.id desc", (u["id"],))
    return render(request, "my.html", rows=[dict(r) for r in rows], schemes=SCHEMES, fee=FEE_RUPEES,
                  preselect=request.query_params.get("scheme", ""))


@app.post("/my/requests/new")
def my_request_new(request: Request, scheme_slug: str = Form(...), note: str = Form("")):
    u = role_user(request, "applicant")
    if not u:
        return RedirectResponse("/login", status_code=303)
    if scheme_slug not in SCHEMES:
        return RedirectResponse("/my", status_code=303)
    dup = db.one("select id from help_requests where applicant_id=? and scheme_slug=? and status in ('new','assigned','guide_done')",
                 (u["id"], scheme_slug))
    if dup:
        flash(request, "You already have an open request for this scheme.")
    else:
        db.run("insert into help_requests(applicant_id,scheme_slug,district,note,status,created_at,updated_at) "
               "values(?,?,?,?,?,?,?)",
               (u["id"], scheme_slug, u["district"], note.strip()[:300], "new", db.now(), db.now()))
        flash(request, "Request sent. We will assign a Guide from your area and you will see their name here.")
    return RedirectResponse("/my", status_code=303)


@app.post("/my/requests/{rid}/confirm")
def my_request_confirm(request: Request, rid: int):
    u = role_user(request, "applicant")
    if not u:
        return RedirectResponse("/login", status_code=303)
    r = db.one("select * from help_requests where id=? and applicant_id=?", (rid, u["id"]))
    if r and r["status"] == "guide_done":
        guide_share = FEE_RUPEES * GUIDE_PERCENT // 100
        db.run("update help_requests set status='completed', fee=?, guide_share=?, platform_share=?, "
               "completed_at=?, updated_at=? where id=?",
               (FEE_RUPEES, guide_share, FEE_RUPEES - guide_share, db.now(), db.now(), rid))
        flash(request, f"Thank you. The guidance fee of Rs {FEE_RUPEES} is now due. We will contact you to collect it.")
    return RedirectResponse("/my", status_code=303)


@app.post("/requests/{rid}/cancel")
def request_cancel(request: Request, rid: int):
    u = current_user(request)
    if not u:
        return RedirectResponse("/login", status_code=303)
    r = db.one("select * from help_requests where id=?", (rid,))
    if not r:
        return RedirectResponse("/", status_code=303)
    mine = u["role"] == "applicant" and r["applicant_id"] == u["id"] and r["status"] in ("new", "assigned")
    admin = u["role"] == "admin" and r["status"] in OPEN_STATUSES
    if mine or admin:
        db.run("update help_requests set status='cancelled', updated_at=? where id=?", (db.now(), rid))
        flash(request, "Request cancelled.")
    return RedirectResponse("/my" if u["role"] == "applicant" else "/requests", status_code=303)


# ---------------- guide ----------------

@app.get("/guide", response_class=HTMLResponse)
def guide_home(request: Request):
    u = role_user(request, "guide")
    if not u:
        return RedirectResponse("/login", status_code=303)
    rows = []
    if u["approved"]:
        rows = [dict(r) for r in db.q(
            "select r.*, a.full_name as applicant_name, a.phone as applicant_phone from help_requests r "
            "join users a on a.id = r.applicant_id where r.guide_id=? order by r.id desc", (u["id"],))]
    done = [r for r in rows if r["status"] == "completed"]
    earned = sum(r["guide_share"] for r in done)
    paid = sum(r["guide_share"] for r in done if r["guide_paid"])
    return render(request, "guide.html", rows=rows, schemes=SCHEMES, earned=earned, paid=paid,
                  done_count=len(done))


@app.post("/guide/requests/{rid}/done")
def guide_done(request: Request, rid: int):
    u = role_user(request, "guide")
    if not u or not u["approved"]:
        return RedirectResponse("/login", status_code=303)
    r = db.one("select * from help_requests where id=? and guide_id=?", (rid, u["id"]))
    if r and r["status"] == "assigned":
        db.run("update help_requests set status='guide_done', updated_at=? where id=?", (db.now(), rid))
        flash(request, "Marked as done. The applicant will be asked to confirm.")
    return RedirectResponse("/guide", status_code=303)


# ---------------- admin: requests, guides, ledger ----------------

@app.get("/requests", response_class=HTMLResponse)
def admin_requests(request: Request):
    u, redirect = admin_only(request)
    if redirect:
        return redirect
    rows = [dict(r) for r in db.q(
        "select r.*, a.full_name as applicant_name, a.phone as applicant_phone, "
        "g.full_name as guide_name, g.phone as guide_phone from help_requests r "
        "join users a on a.id = r.applicant_id left join users g on g.id = r.guide_id "
        "order by case r.status when 'new' then 0 when 'assigned' then 1 when 'guide_done' then 2 "
        "when 'completed' then 3 else 4 end, r.id desc")]
    guides = [dict(g) for g in db.q(
        "select id, full_name, district, languages from users where role='guide' and approved=1 "
        "order by district, full_name")]
    done = [r for r in rows if r["status"] == "completed"]
    got = [r for r in done if r["fee_received"]]
    summary = {
        "completed": len(done),
        "fees_due": sum(r["fee"] for r in done if not r["fee_received"]),
        "fees_received": sum(r["fee"] for r in got),
        "platform_earned": sum(r["platform_share"] for r in got),
        "guide_owed": sum(r["guide_share"] for r in got if not r["guide_paid"]),
        "guide_paid": sum(r["guide_share"] for r in got if r["guide_paid"]),
        "open": sum(1 for r in rows if r["status"] in OPEN_STATUSES),
    }
    return render(request, "admin_requests.html", rows=rows, guides=guides, schemes=SCHEMES,
                  summary=summary, fee=FEE_RUPEES, pct=GUIDE_PERCENT)


@app.post("/requests/{rid}/assign")
def request_assign(request: Request, rid: int, guide_id: int = Form(...)):
    u, redirect = admin_only(request)
    if redirect:
        return redirect
    g = db.one("select id from users where id=? and role='guide' and approved=1", (guide_id,))
    r = db.one("select status from help_requests where id=?", (rid,))
    if g and r and r["status"] in ("new", "assigned"):
        db.run("update help_requests set guide_id=?, status='assigned', assigned_at=?, updated_at=? where id=?",
               (guide_id, db.now(), db.now(), rid))
        flash(request, "Guide assigned.")
    return RedirectResponse("/requests", status_code=303)


@app.post("/requests/{rid}/received")
def request_received(request: Request, rid: int):
    u, redirect = admin_only(request)
    if redirect:
        return redirect
    db.run("update help_requests set fee_received=1, updated_at=? where id=? and status='completed'",
           (db.now(), rid))
    return RedirectResponse("/requests", status_code=303)


@app.post("/requests/{rid}/payout")
def request_payout(request: Request, rid: int):
    u, redirect = admin_only(request)
    if redirect:
        return redirect
    db.run("update help_requests set guide_paid=1, updated_at=? where id=? and status='completed' and fee_received=1",
           (db.now(), rid))
    return RedirectResponse("/requests", status_code=303)


@app.get("/guides", response_class=HTMLResponse)
def admin_guides(request: Request):
    u, redirect = admin_only(request)
    if redirect:
        return redirect
    rows = [dict(r) for r in db.q(
        "select id, full_name, phone, district, languages, experience, approved, created_at "
        "from users where role='guide' order by approved, id desc")]
    return render(request, "guides.html", rows=rows, langs=ai.LANGUAGES)


@app.post("/guides/{gid}/approve")
def guide_approve(request: Request, gid: int):
    u, redirect = admin_only(request)
    if redirect:
        return redirect
    db.run("update users set approved=1 where id=? and role='guide'", (gid,))
    return RedirectResponse("/guides", status_code=303)


@app.post("/guides/{gid}/suspend")
def guide_suspend(request: Request, gid: int):
    u, redirect = admin_only(request)
    if redirect:
        return redirect
    db.run("update users set approved=0 where id=? and role='guide'", (gid,))
    return RedirectResponse("/guides", status_code=303)

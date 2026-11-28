from __future__ import annotations
import csv, io, json, os
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from curriculum import TRACKS, TRACK_BY_KEY, SEMESTER_TRACKS, LEARNING_STATUSES, PROBLEM_STATUSES, all_problem_items

APP_DIR = Path(__file__).resolve().parent
APP_VERSION = "1.0.0"
st.set_page_config(page_title="Student OS · Semester 4", page_icon="🎓", layout="wide", initial_sidebar_state="expanded")

# ----------------------------- database --------------------------------------
def setting(name: str, default: str | None = None) -> str | None:
    try:
        value = st.secrets.get(name, None)
    except Exception:
        value = None
    return value or os.getenv(name, default)

@st.cache_resource(show_spinner=False)
def get_engine() -> Engine:
    url = setting("DATABASE_URL")
    if url:
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+psycopg://", 1)
        elif url.startswith("postgresql://") and "+psycopg" not in url:
            url = url.replace("postgresql://", "postgresql+psycopg://", 1)
        return create_engine(url, pool_pre_ping=True, pool_recycle=1800)
    return create_engine(f"sqlite:///{(APP_DIR / 'student_os.db').as_posix()}", connect_args={"check_same_thread": False}, pool_pre_ping=True)

ENGINE = get_engine()

def init_db() -> None:
    is_sqlite = ENGINE.dialect.name == "sqlite"
    identity = "INTEGER PRIMARY KEY AUTOINCREMENT" if is_sqlite else "BIGSERIAL PRIMARY KEY"
    statements = [
        """CREATE TABLE IF NOT EXISTS learning_progress (
            track_key VARCHAR(80) NOT NULL, item_id VARCHAR(180) NOT NULL,
            item_type VARCHAR(30) NOT NULL, status VARCHAR(60) NOT NULL,
            note TEXT NOT NULL DEFAULT '', updated_at VARCHAR(40) NOT NULL,
            PRIMARY KEY(track_key, item_id))""",
        f"""CREATE TABLE IF NOT EXISTS tasks (
            id {identity}, title TEXT NOT NULL, track_key VARCHAR(80) NOT NULL,
            due_date VARCHAR(20) NOT NULL, estimate REAL NOT NULL DEFAULT 0.5,
            completed INTEGER NOT NULL DEFAULT 0, created_at VARCHAR(40) NOT NULL)""",
        f"""CREATE TABLE IF NOT EXISTS study_sessions (
            id {identity}, studied_on VARCHAR(20) NOT NULL, track_key VARCHAR(80) NOT NULL,
            minutes INTEGER NOT NULL, note TEXT NOT NULL DEFAULT '', created_at VARCHAR(40) NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS app_settings (
            setting_key VARCHAR(100) PRIMARY KEY, setting_value TEXT NOT NULL)""",
    ]
    with ENGINE.begin() as conn:
        for sql in statements:
            conn.execute(text(sql))

init_db()

def q_all(sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    with ENGINE.connect() as conn:
        return [dict(row) for row in conn.execute(text(sql), params or {}).mappings().all()]

def run(sql: str, params: dict[str, Any] | None = None) -> None:
    with ENGINE.begin() as conn:
        conn.execute(text(sql), params or {})

def get_progress(track_key: str) -> dict[str, dict[str, str]]:
    rows = q_all("SELECT item_id, item_type, status, note FROM learning_progress WHERE track_key=:k", {"k": track_key})
    return {r["item_id"]: {"type": r["item_type"], "status": r["status"], "note": r["note"]} for r in rows}

def save_progress(track_key: str, item_id: str, item_type: str, status: str, note: str | None = None) -> None:
    old = get_progress(track_key).get(item_id, {})
    final_note = old.get("note", "") if note is None else note
    now = datetime.utcnow().isoformat(timespec="seconds")
    with ENGINE.begin() as conn:
        conn.execute(text("DELETE FROM learning_progress WHERE track_key=:k AND item_id=:i"), {"k":track_key,"i":item_id})
        conn.execute(text("""INSERT INTO learning_progress(track_key,item_id,item_type,status,note,updated_at)
            VALUES (:k,:i,:t,:s,:n,:u)"""), {"k":track_key,"i":item_id,"t":item_type,"s":status,"n":final_note,"u":now})

def app_setting(key: str, default: str) -> str:
    rows = q_all("SELECT setting_value FROM app_settings WHERE setting_key=:k", {"k":key})
    return rows[0]["setting_value"] if rows else default

def set_app_setting(key: str, value: str) -> None:
    with ENGINE.begin() as conn:
        conn.execute(text("DELETE FROM app_settings WHERE setting_key=:k"), {"k":key})
        conn.execute(text("INSERT INTO app_settings(setting_key,setting_value) VALUES (:k,:v)"), {"k":key,"v":value})

def track_items(track: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    topics, problems = [], []
    for module in track["modules"]:
        for topic in module["topics"]:
            topics.append(topic)
            for name, slug in topic.get("problems", []):
                problems.append({"name": name, "slug": slug, "topic_id": topic["id"]})
    # Each topic-to-problem assignment gets its own progress record, even if
    # the same exercise reinforces more than one concept.
    return topics, problems

def track_stats(track: dict[str, Any], progress: dict[str, dict[str, str]]) -> dict[str, int]:
    topics, problems = track_items(track)
    total = len(topics) + len(problems)
    independent = sum(progress.get("topic:"+x["id"], {}).get("status") == "Practised independently" for x in topics)
    started = sum(progress.get("topic:"+x["id"], {}).get("status", "Not started") != "Not started" for x in topics)
    if track.get("is_dsa"):
        independent += sum(progress.get("problem:"+x["topic_id"]+":"+x["slug"], {}).get("status") == "Solved from scratch" for x in problems)
        started += sum(progress.get("problem:"+x["topic_id"]+":"+x["slug"], {}).get("status", "Not attempted") != "Not attempted" for x in problems)
    return {"total":total,"independent":independent,"started":started,"topics":len(topics),"problems":len(problems)}

def require_password() -> bool:
    expected = setting("APP_PASSWORD")
    if not expected or st.session_state.get("unlocked"):
        return True
    st.markdown("<div class='login'>", unsafe_allow_html=True)
    st.title("Student OS")
    st.caption("Private access")
    with st.form("unlock"):
        value = st.text_input("App password", type="password")
        submit = st.form_submit_button("Unlock", use_container_width=True)
    if submit:
        if value == expected:
            st.session_state["unlocked"] = True
            st.rerun()
        st.error("Password did not match.")
    st.markdown("</div>", unsafe_allow_html=True)
    return False

# ----------------------------- visual system ---------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #0b0e14; color: #eef2fa; }
[data-testid="stSidebar"] { background: #111722; border-right: 1px solid #263044; }
[data-testid="stSidebar"] * { color: #eaf0fb; }
h1,h2,h3 { font-family: 'Space Grotesk', sans-serif !important; letter-spacing: -.035em; }
h1 { font-size: 2.2rem !important; }
h2 { font-size: 1.5rem !important; }
h3 { font-size: 1.12rem !important; }
p,li,label { color: #c8d1e0; }
[data-testid="stMetric"] { background:#141c29; border:1px solid #2a374d; padding:14px 16px; border-radius:14px; }
[data-testid="stMetricLabel"] { color:#99a7bd !important; }
[data-testid="stMetricValue"] { color:#f4f7fd !important; font-family:'Space Grotesk',sans-serif; }
.hero { background:radial-gradient(circle at 88% 0%,#2a4772 0%,#182235 38%,#121924 80%); border:1px solid #344766; border-radius:20px; padding:27px 29px; margin-bottom:18px; }
.eyebrow { font-family:'DM Mono',monospace; color:#9ab7ff; font-size:.72rem; letter-spacing:.15em; text-transform:uppercase; }
.hero-title { font-family:'Space Grotesk',sans-serif; font-size:2rem; line-height:1.15; font-weight:700; color:#f6f8ff; margin:8px 0; }
.hero-sub { color:#b4c0d3; max-width:850px; font-size:.97rem; }
.panel { background:#131b28; border:1px solid #2a374c; border-radius:15px; padding:16px 18px; margin:7px 0 12px; }
.small-muted { color:#93a1b6; font-size:.84rem; }
.pill { display:inline-block; font-family:'DM Mono',monospace; font-size:.68rem; color:#bcd0ff; border:1px solid #3a5078; background:#182944; border-radius:999px; padding:4px 9px; margin:2px 4px 2px 0; }
div.stButton>button,div[data-testid="stFormSubmitButton"]>button { border-radius:10px; border:1px solid #4a6694; background:#263f68; color:#f7f9ff; font-weight:600; }
div.stButton>button:hover,div[data-testid="stFormSubmitButton"]>button:hover { border-color:#a1bcff; color:white; }
[data-baseweb="tab-list"] { gap:8px; }
[data-baseweb="tab"] { background:#151e2c; border-radius:9px 9px 0 0; padding:8px 13px; }
hr { border-color:#2b3547; }
.stAlert { border-radius:12px; }
.login { max-width:520px; margin:12vh auto; }
code { color:#b9cbff !important; }
</style>
""", unsafe_allow_html=True)

if not require_password():
    st.stop()

TRACK_NAMES = [x["name"] for x in TRACKS]
TRACK_NAME_TO_OBJ = {x["name"]:x for x in TRACKS}
TASK_TRACK_OPTIONS = TRACK_NAMES + ["Semester 4 · DAA", "Semester 4 · DBMS", "Semester 4 · OS", "Semester 4 · Calculus", "Personal / Miscellaneous"]

st.sidebar.markdown("<div class='eyebrow'>PERSONAL LEARNING SYSTEM</div>", unsafe_allow_html=True)
st.sidebar.markdown("# Student OS")
st.sidebar.caption(f"Semester 4 · Version {APP_VERSION}")
page = st.sidebar.radio("Workspace", ["Command Center", "Curriculum", "Semester 4", "Daily Planner", "AI Tutor Handoff", "Settings & Backup"], label_visibility="collapsed")
st.sidebar.divider()
try:
    daily_target = float(app_setting("daily_target_hours", "4"))
except ValueError:
    daily_target = 4.0
st.sidebar.metric("Daily study target", f"{daily_target:g} hrs")
if ENGINE.dialect.name == "sqlite":
    st.sidebar.caption("Storage: local SQLite · Back up regularly")
else:
    st.sidebar.caption("Storage: PostgreSQL · hosted persistence enabled")
st.sidebar.caption("No API key required. Tutor prompts are copied into your existing ChatGPT session.")

# ----------------------------- shared render helpers -------------------------
def safe_status(status: str | None, choices: list[str], default: str) -> str:
    return status if status in choices else default

def save_status_widget(track_key: str, item_id: str, item_type: str, current: str, choices: list[str], key: str) -> str:
    selected = st.selectbox("Learning status", choices, index=choices.index(safe_status(current, choices, choices[0])), key=key)
    if selected != current:
        save_progress(track_key, item_id, item_type, selected)
        st.toast("Progress saved", icon="✅")
    return selected

def progress_bar(label: str, value: int, total: int, key: str | None = None) -> None:
    pct = (value / total) if total else 0
    st.progress(pct, text=f"{label}: {value}/{total} · {pct:.0%}")

def track_progress(track: dict[str, Any]) -> tuple[dict[str, Any], dict[str, int]]:
    prog = get_progress(track["key"])
    stats = track_stats(track, prog)
    return prog, stats

def render_lesson(track: dict[str, Any], module: dict[str, Any], topic: dict[str, Any], prog: dict[str, dict[str, str]]) -> None:
    tid = topic["id"]
    row = prog.get("topic:"+tid, {})
    with st.expander(topic["title"], expanded=False):
        save_status_widget(track["key"], "topic:"+tid, "topic", row.get("status", "Not started"), LEARNING_STATUSES, f"status_topic_{track['key']}_{tid}")
        st.markdown("**In simple words**")
        st.write(topic["definition"])
        st.markdown("**Why this matters**")
        st.write(topic["why"])
        st.markdown("**Example / intuition**")
        st.write(topic["example"])
        st.markdown("**Walk-through**")
        for step in topic["steps"].split(". "):
            if step.strip():
                st.markdown(f"- {step.strip().rstrip('.')}")
        if topic.get("complexity"):
            st.markdown("**Time and space complexity**")
            st.info(topic["complexity"])
        if topic.get("code"):
            st.markdown("**Worked syntax / trace**")
            st.code(topic["code"], language="python" if track["key"] in ("dsa","python_oop","fastapi") else "sql" if track["key"] == "postgresql" else "bash" if track["key"] in ("linux","git") else "text")
        problems = topic.get("problems", [])
        if problems:
            st.markdown("**LeetCode practice for this subtopic**")
            st.caption("Attempt first. Record the result honestly: independent solve, AI-assisted solve, or revision needed.")
            for name, slug in problems:
                item_id = "problem:"+tid+":"+slug
                status_row = prog.get(item_id, {})
                col_a, col_b = st.columns([1.1, 1.4])
                with col_a:
                    st.markdown(f"[{name}](https://leetcode.com/problems/{slug}/)")
                    st.caption("Open problem on LeetCode")
                with col_b:
                    save_status_widget(track["key"], item_id, "problem", status_row.get("status", "Not attempted"), PROBLEM_STATUSES, f"status_problem_{tid}_{slug}")
        saved_note = row.get("note", "")
        note = st.text_area("Your notes / mistake log", value=saved_note, key=f"note_{track['key']}_{tid}", height=75, placeholder="What clicked? What confused you? What should future-you revise?")
        if st.button("Save notes", key=f"save_note_{track['key']}_{tid}"):
            save_progress(track["key"], "topic:"+tid, "topic", row.get("status", "Not started"), note)
            st.toast("Notes saved", icon="📝")


# -------------------------------- command centre ------------------------------
if page == "Command Center":
    all_total = all_independent = all_started = 0
    card_data = []
    for track in TRACKS:
        prog, stats = track_progress(track)
        all_total += stats["total"]; all_independent += stats["independent"]; all_started += stats["started"]
        card_data.append((track, stats))
    open_tasks = q_all("SELECT COUNT(*) AS n FROM tasks WHERE completed=0")[0]["n"]
    overdue = q_all("SELECT COUNT(*) AS n FROM tasks WHERE completed=0 AND due_date < :d", {"d":date.today().isoformat()})[0]["n"]
    today_minutes = q_all("SELECT COALESCE(SUM(minutes),0) AS n FROM study_sessions WHERE studied_on=:d", {"d":date.today().isoformat()})[0]["n"]
    week_minutes = q_all("SELECT COALESCE(SUM(minutes),0) AS n FROM study_sessions WHERE studied_on>=:d", {"d":(date.today()-timedelta(days=6)).isoformat()})[0]["n"]
    st.markdown("<div class='hero'><div class='eyebrow'>SEMESTER 04 · PLACEMENT FOUNDATION</div><div class='hero-title'>Your learning system.<br>Built around your actual roadmap.</div><div class='hero-sub'>Track every concept, problem, practice attempt and revision. The goal is independent understanding—not a high checkbox count.</div></div>", unsafe_allow_html=True)
    a,b,c,d = st.columns(4)
    a.metric("Independent mastery", f"{all_independent}/{all_total}", f"{all_independent/all_total:.0%} of all tracked items" if all_total else "No items")
    b.metric("Items touched", f"{all_started}/{all_total}")
    c.metric("Open tasks", str(open_tasks), f"{overdue} overdue" if overdue else "No overdue tasks")
    d.metric("Focused today", f"{today_minutes/60:.1f} h")
    st.subheader("Your six core tracks + later cloud")
    for i in range(0,len(card_data),2):
        cols = st.columns(2)
        for col, (track, stats) in zip(cols, card_data[i:i+2]):
            with col:
                st.markdown(f"**{track['icon']} {track['name']}**")
                st.caption(track["focus"])
                progress_bar("Independent mastery", stats["independent"], stats["total"])
                st.caption(f"{stats['topics']} concepts · {stats['problems']} problem-to-topic practice links" if track.get("is_dsa") else f"{stats['topics']} individual learning units")
    st.info("Recommended order: Python OOP + DSA + SQL foundations → FastAPI → PostgreSQL integration → end-to-end project → Docker → AWS → Kubernetes. Keep university coursework active throughout.")
    st.subheader("Next actions")
    tasks = q_all("SELECT id,title,track_key,due_date,estimate FROM tasks WHERE completed=0 ORDER BY due_date ASC,id DESC LIMIT 6")
    if tasks:
        for task in tasks:
            col1,col2 = st.columns([8,1])
            with col1:
                due = date.fromisoformat(task["due_date"])
                prefix = "⚠️ " if due < date.today() else ""
                st.write(f"{prefix}**{task['title']}** · {task['track_key']} · due {due.strftime('%d %b')} · {task['estimate']:g}h")
            with col2:
                if st.button("Done",key=f"dash_done_{task['id']}"):
                    run("UPDATE tasks SET completed=1 WHERE id=:i",{"i":task["id"]}); st.rerun()
    else:
        st.caption("No open tasks. Add a few small, concrete actions in Daily Planner.")
    st.subheader("Weekly rhythm")
    st.metric("Focused time in last 7 days", f"{week_minutes/60:.1f} hours", f"Reference target: {daily_target:g} h/day")
    st.caption("Log honest focused time. A focused 45-minute session is better evidence than hours with distractions.")

# -------------------------------- curriculum ----------------------------------
elif page == "Curriculum":
    st.title("Detailed Curriculum")
    st.caption("Each sector is broken into modules and individual learning units. Expand one unit, study it, practise it and record evidence.")
    selected_name = st.selectbox("Learning sector", TRACK_NAMES, index=0)
    track = TRACK_NAME_TO_OBJ[selected_name]
    prog = get_progress(track["key"])
    stats = track_stats(track, prog)
    st.markdown(f"<span class='pill'>{track['group']}</span>", unsafe_allow_html=True)
    st.subheader(f"{track['icon']} {track['name']}")
    st.write(track["goal"])
    st.info(f"**Current focus:** {track['focus']}")
    progress_bar("Independent mastery", stats["independent"], stats["total"])
    st.caption(f"{stats['started']} of {stats['total']} items have been touched · {stats['topics']} concepts" + (f" · {stats['problems']} problem-to-topic practice links" if track.get("is_dsa") else ""))
    module_names = [m["title"] for m in track["modules"]]
    selected_module_name = st.selectbox("Module", module_names)
    module = next(m for m in track["modules"] if m["title"] == selected_module_name)
    module_topic_ids = {t["id"] for t in module["topics"]}
    module_problem_ids = [(t["id"],slug) for t in module["topics"] for _,slug in t.get("problems",[])]
    module_total = len(module_topic_ids) + (len(module_problem_ids) if track.get("is_dsa") else 0)
    module_mastered = sum(prog.get("topic:"+tid,{}).get("status")=="Practised independently" for tid in module_topic_ids)
    if track.get("is_dsa"):
        module_mastered += sum(prog.get("problem:"+tid+":"+slug,{}).get("status")=="Solved from scratch" for tid,slug in module_problem_ids)
    progress_bar("Module independent mastery", module_mastered, module_total)
    st.write(module["intro"])
    status_filter = st.selectbox("Filter subtopics", ["All subtopics", "Not started", "Learning", "Practised with help", "Practised independently", "Needs revision"])
    visible = []
    for topic in module["topics"]:
        topic_status = prog.get("topic:"+topic["id"],{}).get("status","Not started")
        if status_filter == "All subtopics" or topic_status == status_filter:
            visible.append(topic)
    st.caption(f"Showing {len(visible)} of {len(module['topics'])} subtopics")
    if track["key"] == "python_oop":
        with st.expander("Notes from your own Vehicle / Person / Dog code", expanded=False):
            st.markdown("- Your `Vehicle → Truck → Bulldozer` chain is a valid multilevel-inheritance starting point. `super().__init__(...)` is being used correctly in principle.")
            st.markdown("- In `Dog`, the constructor creates `self.waking`, but `walk()` reads `self.walking`. Those are different attributes, so this can raise `AttributeError`.")
            st.markdown("- In `Person`, `self.awake` is assigned twice. The second assignment is redundant.")
            st.markdown("- `print(p.sleep())` prints `None` after the message because `sleep()` prints but does not return a value.")
            st.markdown("- `__age` triggers name mangling; it is not security-grade private. We'll practise `_age` + `@property` for controlled access.")
            st.caption("We will use your own examples as exercises instead of replacing them with unrelated ones.")
    if track["key"] == "postgresql":
        with st.expander("How to read SQL clause order", expanded=False):
            st.write("A useful logical processing model for a basic SELECT is: FROM/JOIN → WHERE → GROUP BY → HAVING → SELECT → DISTINCT → ORDER BY → LIMIT/OFFSET. This is a mental model, not the literal order you type clauses in the statement.")
    if not visible:
        st.info("No subtopics match this filter.")
    for topic in visible:
        render_lesson(track,module,topic,prog)
    with st.expander("Mastery rule for this sector"):
        st.write("Do not mark a topic as independently practised just because you read it. Close the notes, explain the concept from memory, write or trace a small example, then solve a fresh variation. For DSA, mark each LeetCode item separately.")

# -------------------------------- semester 4 ----------------------------------
elif page == "Semester 4":
    st.title("Semester 4 · University Tracker")
    st.caption("DAA, DBMS, OS and Calculus live here separately from placement preparation.")
    st.warning("These are broad starter placeholders, not a verified GITAM faculty syllabus. Replace or supplement them using your current course outline, lecture plan and lab manual.")
    subjects = list(SEMESTER_TRACKS.keys())
    tabs = st.tabs(subjects)
    for subject, tab in zip(subjects, tabs):
        with tab:
            track_key = "semester_"+subject.lower()
            default_units = SEMESTER_TRACKS[subject]
            try:
                extras = json.loads(app_setting("semester_extra_"+subject, "[]"))
            except Exception:
                extras = []
            units = default_units + extras
            rows = get_progress(track_key)
            independent = sum(rows.get("course:"+str(i),{}).get("status")=="Practised independently" for i in range(len(units)))
            progress_bar(f"{subject} independent progress", independent, len(units))
            for i, unit in enumerate(units):
                item_id = "course:"+str(i)
                saved = rows.get(item_id,{})
                cols = st.columns([4,2])
                with cols[0]:
                    st.write(f"**{i+1}. {unit}**")
                with cols[1]:
                    selected = st.selectbox("Status", LEARNING_STATUSES, index=LEARNING_STATUSES.index(safe_status(saved.get("status"),LEARNING_STATUSES,"Not started")), key=f"sem_status_{subject}_{i}", label_visibility="collapsed")
                    if selected != saved.get("status","Not started"):
                        save_progress(track_key,item_id,"course",selected)
            with st.expander(f"Add a syllabus unit to {subject}"):
                with st.form(f"add_unit_{subject}", clear_on_submit=True):
                    new_unit = st.text_input("Unit / topic title", placeholder="Copy the exact title from your faculty handout")
                    submit = st.form_submit_button("Add unit")
                if submit and new_unit.strip():
                    extras.append(new_unit.strip())
                    set_app_setting("semester_extra_"+subject,json.dumps(extras))
                    st.success("Added to your semester tracker.")
                    st.rerun()
            st.caption("Tip: paste exact module/unit names from the official syllabus. Add lecture-wise topics as separate items if useful.")

# -------------------------------- daily planner --------------------------------
elif page == "Daily Planner":
    st.title("Daily Planner & Study Log")
    st.caption("Turn a roadmap into small actions. Log focused time honestly; don't measure progress only in hours.")
    with st.form("new_task", clear_on_submit=True):
        c1,c2,c3 = st.columns([3,2,1])
        task_title = c1.text_input("Next concrete action", placeholder="Example: Solve Two Sum again without notes")
        task_track = c2.selectbox("Track", TASK_TRACK_OPTIONS)
        task_due = c3.date_input("Due date", value=date.today())
        estimated = st.number_input("Estimated focused hours", min_value=0.25, max_value=12.0, value=0.75, step=0.25)
        submitted = st.form_submit_button("Add task", use_container_width=True)
    if submitted:
        if not task_title.strip():
            st.error("Give the task a clear title.")
        else:
            run("INSERT INTO tasks(title,track_key,due_date,estimate,completed,created_at) VALUES (:t,:k,:d,:e,0,:c)",{"t":task_title.strip(),"k":task_track,"d":task_due.isoformat(),"e":float(estimated),"c":datetime.utcnow().isoformat(timespec="seconds")})
            st.success("Task added.")
            st.rerun()
    st.divider()
    view = st.radio("Task view", ["Open", "Completed", "All"], horizontal=True)
    if view == "Open":
        tasks = q_all("SELECT id,title,track_key,due_date,estimate,completed FROM tasks WHERE completed=0 ORDER BY due_date,id DESC")
    elif view == "Completed":
        tasks = q_all("SELECT id,title,track_key,due_date,estimate,completed FROM tasks WHERE completed=1 ORDER BY id DESC LIMIT 100")
    else:
        tasks = q_all("SELECT id,title,track_key,due_date,estimate,completed FROM tasks ORDER BY completed,due_date,id DESC LIMIT 150")
    if not tasks:
        st.info("No tasks in this view. Add one small next action above.")
    for task in tasks:
        due = date.fromisoformat(task["due_date"])
        late = not task["completed"] and due < date.today()
        left, middle, right = st.columns([0.5,7,1.3])
        with left:
            st.write("⚠️" if late else ("✅" if task["completed"] else "◻️"))
        with middle:
            st.write(f"**{task['title']}**")
            st.caption(f"{task['track_key']} · due {due.strftime('%a, %d %b %Y')} · {task['estimate']:g}h")
        with right:
            if task["completed"]:
                if st.button("Reopen",key=f"reopen_{task['id']}"):
                    run("UPDATE tasks SET completed=0 WHERE id=:i",{"i":task["id"]}); st.rerun()
            else:
                if st.button("Complete",key=f"complete_{task['id']}"):
                    run("UPDATE tasks SET completed=1 WHERE id=:i",{"i":task["id"]}); st.rerun()
    st.divider()
    st.subheader("Log a focused study session")
    with st.form("study_log",clear_on_submit=True):
        c1,c2 = st.columns(2)
        log_track = c1.selectbox("What did you work on?",TASK_TRACK_OPTIONS)
        minutes = c2.number_input("Focused minutes",min_value=5,max_value=600,value=45,step=5)
        note = st.text_input("Evidence of progress",placeholder="Example: Traced the slow/fast pointer loop and solved a new test")
        log = st.form_submit_button("Log session",use_container_width=True)
    if log:
        run("INSERT INTO study_sessions(studied_on,track_key,minutes,note,created_at) VALUES (:d,:k,:m,:n,:c)",{"d":date.today().isoformat(),"k":log_track,"m":int(minutes),"n":note.strip(),"c":datetime.utcnow().isoformat(timespec="seconds")})
        st.success("Study session logged.")
        st.rerun()
    sessions = q_all("SELECT studied_on,track_key,minutes,note FROM study_sessions ORDER BY id DESC LIMIT 20")
    if sessions:
        st.subheader("Recent sessions")
        for s in sessions:
            st.write(f"**{s['studied_on']} · {s['track_key']} · {s['minutes']} min**")
            if s["note"]: st.caption(s["note"])

# -------------------------------- tutor handoff -------------------------------
elif page == "AI Tutor Handoff":
    st.title("AI Tutor · Prompt Handoff")
    st.caption("No API key, API billing or external AI call. Student OS prepares a detailed prompt; paste it into your existing ChatGPT conversation.")
    st.info("Your teaching preference is built into the prompt: start from fundamentals, explain intuition, trace examples line by line, inspect your exact attempts and use hints before full DSA solutions.")
    c1,c2 = st.columns(2)
    with c1:
        tutor_track = TRACK_NAME_TO_OBJ[st.selectbox("Learning sector",TRACK_NAMES,key="tutor_track")]
        tutor_module = st.selectbox("Module",[m["title"] for m in tutor_track["modules"]],key="tutor_module")
    module_obj = next(m for m in tutor_track["modules"] if m["title"] == tutor_module)
    with c2:
        tutor_topic_title = st.selectbox("Subtopic",[t["title"] for t in module_obj["topics"]],key="tutor_topic")
        mode = st.selectbox("Tutor mode",["Explain from absolute scratch","Teach with a step-by-step example","Debug my code","Review my solution attempt","Quiz me one question at a time","Give me a focused study session"])
    topic_obj = next(t for t in module_obj["topics"] if t["title"] == tutor_topic_title)
    request = st.text_area("What exactly do you want help with?",height=90,placeholder="Example: I keep forgetting how super() works. Explain the call step by step using my Truck class.")
    submitted_code = st.text_area("Paste your code / LeetCode attempt (optional)",height=150,placeholder="Paste the exact code you wrote, including the error or failing test if available.")
    if st.button("Generate personalised tutor prompt",use_container_width=True):
        tutor_progress = get_progress(tutor_track["key"])
        status = tutor_progress.get("topic:"+topic_obj["id"],{}).get("status","Not started")
        problem_text = ""
        if topic_obj.get("problems"):
            problem_lines = []
            for problem_name, slug in topic_obj["problems"]:
                problem_status = tutor_progress.get("problem:"+topic_obj["id"]+":"+slug,{}).get("status","Not attempted")
                problem_lines.append(f"- {problem_name} — status: {problem_status} — https://leetcode.com/problems/{slug}/")
            problem_text = "\nSuggested LeetCode exercises and my recorded attempts:\n" + "\n".join(problem_lines)
        dsa_rule = "For DSA, explain data structure/pattern intuition, operations, complexity, edge cases, dry-run, then give progressive hints. Do not reveal full solution before I attempt unless I explicitly request it." if tutor_track.get("is_dsa") else "For this non-DSA topic, explain definition, why it exists, when to use it, exact syntax, a small worked example, and walk through every step in plain language."
        prompt = f'''You are my patient, rigorous personal computer-science tutor. Teach me like a mentor who remembers my current level. Do not rush, do not assume prerequisites, and do not make the explanation dense.

MY CONTEXT
- I am a CSE student entering Semester 4 at GITAM Hyderabad.
- My goal is strong campus placement preparation and the ability to build and explain a real backend project.
- Python: know fundamentals and partial OOP; class/object, inheritance and super() are familiar but not solid. Need repeated syntax practice for __init__, self, encapsulation, @property, getters/setters, classmethod/staticmethod, polymorphism, ABC and dunder methods.
- SQL/PostgreSQL: beginner; currently know basic SELECT/FROM/WHERE and have seen JOINs. GROUP BY, HAVING, subqueries and deeper SQL need teaching from basics.
- Git: know basic add/commit/push; need branches, remotes, fetch vs pull, merge conflicts, rebase, PRs and GitHub workflow.
- DSA: beginner to early-intermediate; have practised arrays, strings, dicts, sets, Counter and some LeetCode Easy. I prefer attempting problems myself and receiving hints rather than pasted answers.
- Backend order: Python/OOP + SQL -> FastAPI -> integrated PostgreSQL project -> Docker -> AWS -> Kubernetes later.

CURRENT LESSON
Sector: {tutor_track['name']}
Module: {module_obj['title']}
Subtopic: {topic_obj['title']}
My recorded status: {status}

LESSON SOURCE FROM MY STUDENT OS
Simple definition: {topic_obj['definition']}
Why it matters: {topic_obj['why']}
Example/intuition: {topic_obj['example']}
Step sequence: {topic_obj['steps']}
Complexity (if DSA): {topic_obj.get('complexity','Not applicable')}
{problem_text}

MY REQUEST
{request or 'Teach this topic in a thorough but readable lesson from my current level.'}
MODE: {mode}
{dsa_rule}

MY CODE / ATTEMPT
{submitted_code or '[No code supplied yet]'}

TEACHING FORMAT
1. Start with the prerequisite ideas and define new words simply.
2. Explain intuition before jargon.
3. Use one small concrete example and trace it step by step.
4. Explain syntax line by line when code/SQL/commands are involved.
5. For DSA, explain time and auxiliary space complexity precisely; distinguish average/worst-case where relevant.
6. If I supplied code, inspect my exact code first. State what is correct, then identify the first real issue, give a hint/minimal correction, and explain why. Do not replace it wholesale without reason.
7. For LeetCode, let me think. Give one progressive hint at a time before the full solution.
8. Do not cover several unrelated topics in one response. End with one small check-for-understanding task and tell me what I should be able to do independently.
9. Be accurate. If a topic has a subtle rule, qualify it instead of oversimplifying.
'''
        st.session_state["tutor_prompt"] = prompt
    if st.session_state.get("tutor_prompt"):
        st.subheader("Your ready-to-copy tutor prompt")
        st.caption("Use the copy icon in the code block, then paste it into your existing ChatGPT conversation.")
        st.code(st.session_state["tutor_prompt"],language="text")
        st.download_button("Download tutor prompt (.txt)",data=st.session_state["tutor_prompt"],file_name="student_os_tutor_prompt.txt",mime="text/plain")
    with st.expander("How the tutor should teach you"):
        st.markdown("- **From scratch:** no assumed prerequisites; definitions before jargon.\n- **Trace-first:** show variable values and state changes line by line.\n- **Attempt-aware:** inspect your actual code before suggesting a rewrite.\n- **DSA:** intuition → brute force → pattern → complexity → dry run → hint → your attempt.\n- **Non-DSA:** definition → why → syntax → worked example → each step explained.")

# -------------------------------- settings / backup ---------------------------
elif page == "Settings & Backup":
    st.title("Settings & Backup")
    st.caption("Keep your progress safe. This version has no paid-API integration.")
    current_target = float(app_setting("daily_target_hours","4"))
    new_target = st.slider("Daily focused-study reference (hours)",min_value=1.0,max_value=8.0,value=max(1.0,min(8.0,current_target)),step=0.5)
    if st.button("Save daily target"):
        set_app_setting("daily_target_hours",str(new_target)); st.success("Study target saved.")
    st.divider()
    st.subheader("Export your learning data")
    progress_rows = q_all("SELECT track_key,item_id,item_type,status,note,updated_at FROM learning_progress ORDER BY track_key,item_id")
    task_rows = q_all("SELECT id,title,track_key,due_date,estimate,completed,created_at FROM tasks ORDER BY id")
    session_rows = q_all("SELECT id,studied_on,track_key,minutes,note,created_at FROM study_sessions ORDER BY id")
    settings_rows = q_all("SELECT setting_key,setting_value FROM app_settings ORDER BY setting_key")
    payload = {"app":"Student OS","version":APP_VERSION,"exported_at":datetime.utcnow().isoformat(timespec="seconds"),"learning_progress":progress_rows,"tasks":task_rows,"study_sessions":session_rows,"settings":settings_rows}
    st.download_button("Download complete backup (.json)",data=json.dumps(payload,indent=2),file_name="student_os_backup.json",mime="application/json",use_container_width=True)
    st.caption(f"Current records: {len(progress_rows)} progress entries · {len(task_rows)} tasks · {len(session_rows)} study sessions.")
    st.divider()
    st.subheader("Storage and privacy")
    if ENGINE.dialect.name == "sqlite":
        st.warning("Local SQLite is being used. The database file is student_os.db in this project folder. Back it up or export JSON regularly.")
    else:
        st.success("A PostgreSQL DATABASE_URL is configured. Your tracker uses that database.")
    st.markdown("- No OpenAI/Gemini API is called by this version. The Tutor Handoff only generates a prompt for you to paste into ChatGPT.\n- Do not add API keys, passwords or database credentials to app.py or GitHub.\n- APP_PASSWORD is an optional basic single-user gate, not full multi-user authentication.\n- For hosted deployment, use a persistent PostgreSQL service; Streamlit local files may not persist across restarts/redeploys.\n- Export your progress periodically even when PostgreSQL is configured.")
    st.subheader("Optional app password")
    st.caption("Set APP_PASSWORD in local Streamlit secrets or the hosting platform's secret settings. No API key is needed.")
    st.code('APP_PASSWORD = "choose-a-private-password"\n# Optional persistent database for hosted deployment:\nDATABASE_URL = "postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE"',language="toml")
    st.markdown("[Streamlit secrets guide](https://docs.streamlit.io/develop/concepts/connections/secrets-management) · [PostgreSQL documentation](https://www.postgresql.org/docs/current/index.html)")

st.sidebar.divider()
st.sidebar.caption("Built for Semester 4 foundations and campus-placement preparation. Replace university placeholders with your faculty's official unit plans.")

# Student OS — Detailed Semester 4 Learning System

A personal Streamlit dashboard for a CSE student preparing for Semester 4 academics and software-engineering placements.

## What is included

The catalogue contains **368 individual learning units** across seven tracks: six core tracks for your requested roadmap and one optional later-stage Cloud/DevOps track.

### Detailed curriculum sectors

- **DSA in Python:** 16 modules and 134 individual learning units, from complexity analysis through arrays, strings, hashing, two pointers, binary search, sorting, linked lists, stacks/queues, recursion/backtracking, trees/BST, heaps, graphs, greedy, dynamic programming, bit manipulation, tries and advanced structures. Every DSA unit has a simple explanation, why it matters, a worked intuition/example, a step list, time/space complexity notes and at least one LeetCode practice link (158 topic-to-problem assignments across 116 unique problem pages).
- **Python OOP:** 37 individual units covering classes/objects, `__init__`, `self`, attributes, methods, `return` vs `print`, type hints, `__repr__`, inheritance, `super()`, MRO, overriding, polymorphism, duck typing, encapsulation, name mangling, getters/setters, `@property`, class/static methods, ABC, composition, dunder methods, dataclasses, decorators, exceptions and modules.
- **PostgreSQL / SQL:** 76 individual units covering relational foundations, data types, keys/constraints, SELECT/FROM/WHERE, aliases, DISTINCT, ORDER BY, LIMIT/OFFSET/FETCH, NULL, AND/OR/NOT, IN/NOT IN, BETWEEN, LIKE/ILIKE, CASE, COALESCE, NULLIF, casts, EXISTS, DDL, DML, joins, aggregates, GROUP BY/HAVING, subqueries, CTEs, recursive CTEs, window functions, views, indexes, EXPLAIN, transactions, isolation and SQL injection-safe parameterised queries.
- **FastAPI:** 49 individual units, starting with client/server and HTTP, then first app, routes, path/query parameters, Pydantic, request/response models, validation, error handling, dependencies, routers, middleware, CORS, CRUD, PostgreSQL/SQLAlchemy, migrations, authentication, authorisation, async, testing, logging and deployment.
- **Linux / Ubuntu / WSL:** 23 units covering navigation, files, grep/find, shell syntax, pipes, redirection, permissions, processes, environment variables, APT, services, SSH, curl, ports, DNS, archives, resource checks, Bash scripts and cron.
- **Git / GitHub:** 29 units covering the repository mental model, staging, commits, diffs, `.gitignore`, remotes, branches, switch, merge, conflict resolution, fetch vs pull, push, revert/reset, amend, cherry-pick, rebase, stash, tags, issues, pull requests, code reviews and GitHub Actions.
- **Optional later track — Cloud / DevOps:** Docker, Compose, AWS foundations and billing/security basics, then Kubernetes fundamentals. Keep this behind a working FastAPI + PostgreSQL project.

### Progress tracking

Each learning unit has its own status:

- Not started
- Learning
- Practised with help
- Practised independently
- Needs revision

Each DSA problem assignment has a separate status:

- Not attempted
- Solved from scratch
- Solved with AI
- Needs revision

Progress bars measure **independent mastery**. AI-assisted completion and revision are visible in the tracker but do not count as independent mastery. Repeated LeetCode exercises are tracked separately when they reinforce different learning units.

### Other tools

- Command Centre with sector-level progress bars and task overview.
- Daily Planner with due dates, estimated effort, completion and focused study logs.
- Semester 4 tracker for DAA, DBMS, OS and Calculus. Starter units are placeholders; add the exact unit titles from the official faculty outline.
- AI Tutor Handoff: generates a detailed prompt based on the selected track/module/topic, current status and your pasted code. Copy it into your existing ChatGPT conversation. **No OpenAI or Gemini API key is used, and this app does not make paid AI calls.**
- JSON export for progress, tasks, study sessions and settings.

## Run locally (Ubuntu / WSL)

```bash
cd student_os_detailed
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit, usually `http://localhost:8501`.

## Run locally (Windows PowerShell)

```powershell
cd student_os_detailed
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

No `.streamlit/secrets.toml` file is needed for local use. The app runs without API keys or an app password.

## Optional password gate

Create `.streamlit/secrets.toml` locally (the folder can be created if it does not exist):

```toml
APP_PASSWORD = "choose-a-private-password"
```

For hosted deployment, add the same value in the hosting platform's Secrets settings. This is a basic single-user password gate, not full authentication.

## Database and persistence

- By default, local progress is stored in `student_os.db` beside `app.py` using SQLite.
- For a hosted app where progress must survive restarts/redeploys, configure a persistent PostgreSQL database using `DATABASE_URL`:

```toml
DATABASE_URL = "postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE"
```

Use a database provider only after checking its pricing, free-tier conditions, persistence limits and backup policy. Do not create a paid cloud database just to try the local app. Export JSON backups regularly.

## Deploy to Streamlit Community Cloud (optional)

1. Create a GitHub repository and upload this project; keep it private if it contains personal study data.
2. Do not upload `.streamlit/secrets.toml`, database files or credentials.
3. Connect the repository to Streamlit Community Cloud and set `app.py` as the entry point.
4. Add `APP_PASSWORD` in Streamlit Secrets if you want a basic password gate.
5. Configure a persistent PostgreSQL `DATABASE_URL` before treating hosted progress as your main record. Local SQLite files are not a dependable persistence layer on ephemeral hosting.

## How to use it

1. Start with **Command Center** to see progress across sectors.
2. Open **Curriculum → DSA · Python → 01 Complexity analysis**, then continue the module sequence.
3. Open one subtopic at a time. Read the explanation, trace the worked example, then practise.
4. Record problem results honestly. `Solved with AI` is useful practice, but it is not the same as solving from scratch.
5. Use **AI Tutor Handoff** when you want a personalised explanation or code review. The prompt includes your current baseline and the selected lesson.
6. Add small next actions in **Daily Planner**; keep university subjects active.
7. Replace semester placeholders with exact DAA/DBMS/OS/Calculus unit names from your current faculty handouts.

## Notes and limits

- This is a detailed learning roadmap, not a literal copy of every feature in the Python, PostgreSQL, Linux, Git or FastAPI ecosystems. The curriculum emphasises core and commonly useful foundations; advanced topics are labelled by sequence.
- Some linked LeetCode problems may be Premium or may require sign-in. The link is to the problem page; it does not imply free access.
- DSA complexity notes are standard interview-level estimates. Actual performance depends on input constraints, representation and implementation.
- University course units are placeholders until verified against faculty-issued material.
- I syntax-checked the Python modules and validated the curriculum data. Streamlit was not installed in the build environment, so a live browser-level app test was not performed here.

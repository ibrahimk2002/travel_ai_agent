# Linkedin FeedSummary Agent
This is an AI Agent for Linkedin Feed. I am exploring building agents by vibe coding through GPT-5, and am documenting my progress here.

I will follow the developement cycle of Thinking -> Design a Framework -> Use checkpoints with version control git -> Debug any problems -> Provide more context and iterate.

My prompt is as follows:
## ROLE & STYLE
You are an expert Python architect building a single-agent, terminal-first app. Prioritise: Surface Value → Actionability → Safety/Compliance. Keep things lean, deterministic, and well-tested. No web UI. Deliver runnable code with clear docs.

## PROJECT BRIEF
Build FeedSense AI: a read-only agent that logs into LinkedIn (manual login once), harvests the home feed (max 200 posts/run), classifies each post (JOB | CONNECTION | SKILL | INSIGHT | EVENT | OTHER), ranks by relevance to the user’s résumé and goals, then produces a daily email digest (and on-demand CLI) with tight summaries and concrete actions. Run 3×/day. Store locally (SQLite + FAISS). Purge raw HTML after 3 days.

## CONSTRAINTS & CHOICES

* Single agent (one control loop). No multi-agent frameworks.
* Language: Python 3.11+.
* Orchestration: LangChain Runnables (no FastAPI).
* Browser: Playwright (headful, persistent context).
* NLP: sentence-transformers all-MiniLM-L6-v2 for embeddings (CPU).
* Summarisation: small local model via transformers (e.g., sshleifer/distilbart-cnn-12-6) with extractive evidence; pluggable LLM interface to support any OpenAI-compatible endpoint later.
* Store: SQLite (SQLAlchemy) + FAISS local vectors.
* Email: Gmail SMTP (app password).
* No Docker/Replit for MVP; local dev (Cursor) only.
* Safety: read-only; random delays; throttle; 200 posts max per run; purge raw HTML after 3 days.

## USER SIGNALS (seed config)

Top skills (for résumé match): ["full-stack","python","typescript","cloud","software engineer","database","go","elasticsearch","gcp","node.js","react","terraform","git","postgres","aws"]

Exclude keywords: ["senior","unpaid","director","vp"]

Geo focus: NYC, California (incl. Bay Area), Toronto (incl. GTA).

Unclear location/seniority → put in Maybe bucket (score 60–74).

Email provider: Gmail.

Schedule: 07:00, 13:00, 19:00 (America/Toronto).

## TASK: Generate the repository and code
### 1. Folder scaffold:
```
pgsql
Copy
Edit
feedsense/
  cli/
    main.py
  core/
    config.py
    logging.py
    constants.py
    scheduler.py
  ingestion/
    browser.py
    scraper.py
    parser.py
  analysis/
    skills.py
    embed.py
    classify.py
    rank.py
    summarize.py
  storage/
    db.py
    models.py
    vectors.py
    ttl.py
  digest/
    render_email.py
    send_email.py
  tests/
    test_rank.py
    test_classify.py
    test_ttl.py
  assets/
    resume.pdf            # placeholder; user will drop real résumé here
  .env.example
  pyproject.toml
  README.md
```
### 2. Dependencies (pyproject.toml)
```
playwright, beautifulsoup4, readability-lxml
typer, rich, python-dotenv
sqlalchemy, pydantic
sentence-transformers, faiss-cpu
transformers, torch (CPU)
jinja2
langchain, langchain-core
```
### 3. Config (.env.example)
```
ini
Copy
Edit
POST_CAP_PER_RUN=200
RUN_TIMES_LOCAL=07:00,13:00,19:00
TIMEZONE=America/Toronto

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=you@gmail.com
SMTP_PASS=app_password
EMAIL_FROM=you@gmail.com
EMAIL_TO=you@gmail.com

EMBEDDINGS_MODEL=sentence-transformers/all-MiniLM-L6-v2
SUMMARIZER_MODEL=sshleifer/distilbart-cnn-12-6

RAW_HTML_TTL_DAYS=3
INCLUDE_THRESHOLD=75
MAYBE_THRESHOLD=60
```

### 4. Core pipeline (single agent)
Implement a deterministic control loop in cli/main.py using Typer:

```
harvest -> analyze(classify+rank) -> summarize_with_actions -> digest(email)
```
#### 4.1 Ingestion (Playwright headful)
* ingestion/browser.py: persistent user-data-dir; first_run=True opens a visible browser and pauses until manual login completes; save session.
* ingestion/scraper.py: scroll the home feed; random delays 1.5–3.5s; stop at 200 posts or when encountering an already-seen post.
* ingestion/parser.py: extract
    * post_urn (if present), else fallback to synthetic id
    * author_name/role, created_at, text (normalize), link_url (canonical if possible), engagement counts
    * raw_html snapshot
    * hash_norm = stable hash of normalized text + link
* Write posts rows via SQLAlchemy; unique indexes on post_urn and hash_norm.

#### 4.2 Resume skills
* `analysis/skills.py`: parse `assets/resume.pdf` (pypdf) once on startup; extract skills; union with the seed skills list above; export `ResumeProfile{skills:list[str], vector:np.array}`.

#### 4.3 Embeddings / vectors
* `analysis/embed.py`: load `all-MiniLM-L6-v2`; produce vectors for posts and résumé; maintain FAISS index keyed by `post_id`. CPU-only.

#### 4.4 Classification (rules-first with optional LLM)
analysis/classify.py:

Regex/keyword heuristics & link-domain hints:

JOB: (“we’re hiring|apply|open role|new grad|entry”), domains (greenhouse|lever|workday)

CONNECTION: (“DM me|referral|reach out”), author bio has recruiter/hiring manager

SKILL: (“how to|tutorial|guide|repo|conference slides”)

INSIGHT: funding, product launches, policy/infra news

EVENT: (“meetup|webinar|CFP|hackathon”)

Exclude if text contains any of the exclude keywords (case-insensitive): senior, unpaid, director, vp.

Return (category, confidence, reasons).

4.5 Ranking (0–100)
analysis/rank.py:

Resume match: cosine(post_vec, resume_vec) and keyword overlap vs top skills → 0–1

Geo: +15 if mentions NYC|New York|Bay Area|California|San Francisco|Toronto|GTA; 0 if Remote; −10 if contradictory region

Seniority: +10 if (“new grad|entry”); −25 if (“senior|staff|principal|lead”) and no entry terms

Recency: exponential decay (half-life 3 days)

Author trust: +10 if recruiter/hiring manager; +5 if 1st/2nd degree; +5 if company page (use heuristics)

Final:

ini
Copy
Edit
score = clamp(100 * (0.40*resume + 0.15*geo + 0.15*seniority + 0.15*recency + 0.15*trust), 0, 100)
Buckets: Include ≥ 75, Maybe 60–74, Hide < 60 unless JOB+geo match.

4.6 Summarise & Actions (evidence-bound)
analysis/summarize.py:

evidence_snippet: extract verbatim span 30–240 chars containing hiring/location/deadline or main claim (TextRank or max-overlap with skills/geo tokens).

title (≤120 chars) using distilbart-cnn-12-6; if model unavailable, fallback to first 120 chars of cleaned headline.

bullets (1–2, each ≤140 chars), imperative: “Apply by…”, “Message …”, “Bookmark …”

action enum with payload:

APPLY (job URL), CONNECT (draft note: Hi {Name} — new-grad SWE in Toronto; liked your post on {topic}. May I connect?), LEARN, REMIND (suggest RFC3339 when a date is detected).

Never invent facts; if missing fields, write “Not specified”.

4.7 Storage & TTL
storage/models.py: tables

posts(id, urn, author, text, link, created_at, captured_at, raw_html, hash_norm UNIQUE)

analyses(post_id, category, confidence, score, features_json, evidence)

summaries(post_id, title, bullets_json, action_json, link, delivered_at)

storage/ttl.py: delete raw_html blobs older than RAW_HTML_TTL_DAYS.

4.8 Digest & email
digest/render_email.py: Jinja2 HTML template; group by category; sort by score, then recency; show Include items; option to append “Maybe” section.

digest/send_email.py: SMTP (TLS).

cli/main.py commands (Typer):

feedsense harvest

feedsense analyze

feedsense digest --maybe/--no-maybe

feedsense run-all (harvest→analyze→digest)

feedsense purge-raw (TTL)

5) Scheduler
core/scheduler.py: optional APScheduler that reads RUN_TIMES_LOCAL and triggers run-all.

Also output a suggested crontab snippet in README.

6) Logging & safety
core/logging.py: structured logging with run IDs.

Read-only guarantee: scraper never clicks “like/comment/share”.

Randomised waits and action caps; configurable via constants.

7) Tests
tests/test_rank.py: unit tests for scoring edge cases.

tests/test_classify.py: regex/keyword classification fixtures.

tests/test_ttl.py: ensure raw HTML older than N days is purged.

8) README.md
Include: setup (venv, pip install -r or poetry), playwright install, .env config, first-run login steps, CLI usage, Gmail app password setup, and acceptance criteria.

9) Acceptance criteria (enforce)
feedsense run-all completes ≤ 120s with 200 posts on CPU-only laptop.

Daily digest email includes top 15 items with: title, 1–2 bullets, evidence snippet (verbatim), working link, action.

Duplicate posts are not resurfaced (URN or hash_norm).

Raw HTML older than 3 days is purged.

Classification F1 ≥ 0.85 on a small labeled sample (provide fixtures).

No actions that modify LinkedIn state.

NOW CODE:

Generate the full repo with the files above, filling in implementations and docstrings.

After generating, run playwright install note in README.

Produce a sample digest from mocked fixtures if live scraping isn’t authenticated yet.

Print next steps for the user (drop assets/resume.pdf, set Gmail app password, run feedsense run-all).
FeedSense AI (Terminal-first)

FeedSense AI is a single-agent, read-only LinkedIn feed harvester and analyzer. It logs in via a headful Playwright browser (manual login once), harvests up to 200 posts per run, classifies and ranks them against your résumé/skills and goals, then sends a daily digest email with concise summaries and concrete actions. Runs 3×/day.

Key properties
- Single agent control loop using LangChain Runnables
- Read-only safety: never likes/comments/shares
- Deterministic caps and delays; purge raw HTML after 3 days
- Local storage: SQLite + FAISS vectors (CPU-only)

Quick start
1) Python 3.11+
2) Create venv and install
   - Using pip:
     - `python -m venv .venv && .venv/Scripts/activate` (Windows PowerShell)
     - `pip install -e .`
   - Or using Poetry (optional):
     - `pip install poetry`
     - `poetry install`

3) Install Playwright browsers
   - `python -m playwright install`  (or `playwright install`)

4) Configure environment
   - Copy `.env.example` to `.env`
   - Fill in Gmail SMTP app password and email addresses
   - Adjust run times and thresholds as needed

5) First run: manual LinkedIn login
   - Run: `feedsense harvest`
   - A visible browser opens with a persistent profile. Log in to LinkedIn normally.
   - Return to the terminal and press Enter when login is complete.

6) Full pipeline
- `feedsense run-all`   (harvest → analyze → digest)
- `feedsense digest --maybe` to include Maybe bucket
- `feedsense purge-raw` to purge old raw HTML blobs

Scheduling
- Built-in optional scheduler reads local run times from `.env`
- To run as a Windows Task Scheduler or cron, suggested times: 07:00, 13:00, 19:00 (America/Toronto)

Crontab example (Linux/macOS)
```
# Run at 7:00, 13:00, 19:00 local
0 7,13,19 * * * source /path/to/venv/bin/activate && feedsense run-all >> /var/log/feedsense.log 2>&1
```

Acceptance criteria (MVP)
- `feedsense run-all` completes ≤ 120s with 200 posts on CPU-only laptop
- Daily digest email includes top 15 items with: title, 1–2 bullets, evidence snippet (verbatim), working link, action
- Duplicate posts are not resurfaced (URN or hash_norm)
- Raw HTML older than 3 days is purged
- Classification F1 ≥ 0.85 on provided fixtures
- No actions that modify LinkedIn state

CLI commands
- `feedsense harvest`
- `feedsense analyze`
- `feedsense digest [--maybe/--no-maybe]`
- `feedsense run-all`
- `feedsense purge-raw`

Sample digest
If not authenticated yet, you can generate a sample digest from mocked fixtures:
```
feedsense digest --mock --maybe
```

Next steps for you
- Drop your résumé PDF into `assets/resume.pdf`
- Create a Gmail app password and set `.env` values
- Run `feedsense run-all`


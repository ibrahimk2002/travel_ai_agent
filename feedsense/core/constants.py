from __future__ import annotations

RANDOM_WAIT_MIN_SECONDS = 1.5
RANDOM_WAIT_MAX_SECONDS = 3.5
MAX_POSTS_PER_RUN = 200

SEED_SKILLS = [
    "full-stack","python","typescript","cloud","software engineer","database","go",
    "elasticsearch","gcp","node.js","react","terraform","git","postgres","aws"
]

EXCLUDE_KEYWORDS = ["senior","unpaid","director","vp"]

GEO_PATTERNS = [
    r"\bNYC\b|New York|Bay Area|California|San Francisco|Toronto|GTA",
]

SENIORITY_ENTRY = r"new grad|entry"
SENIORITY_SENIOR = r"senior|staff|principal|lead"


"""Phase 2 settings. Reuses the Phase 1 allow-list and data paths."""
from phase1_ingestion import config as p1

# Educational link shown with every refusal.
# TEMPORARY: AMFI investor page. Swap to the SEBI investor-education link later -
# just change this one constant.
EDUCATION_URL = "https://www.amfiindia.com/investor"

# General "about this assistant" link (greetings, clarifications).
GENERAL_URL = p1.AMC_PAGE["url"]

ALLOWED_CITATIONS = set(p1.ALLOWED_CITATIONS) | {EDUCATION_URL}

# How often (seconds) we may try to refresh a stale nav.json at runtime.
NAV_REFRESH_COOLDOWN = 3600

# Fuzzy scheme matching: only aliases this long are fuzzy-matched (avoids
# short words like "elss" matching "else"), with this minimum similarity.
FUZZY_MIN_ALIAS_LEN = 8
FUZZY_MIN_RATIO = 0.86

DISCLAIMER = "Facts-only. No investment advice."

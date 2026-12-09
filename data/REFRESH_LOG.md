# Data refresh log

One line per run of the weekly refresh (`.github/workflows/refresh.yml`).
"published" means the new data passed every check in
`pipeline/check_refresh.py` and went live; "blocked" means a check failed, the
published data was kept, and the line gives the reason (no figures).

- 2026-12-08: baseline published by hand (commits 0624fd6 and 6fd3b57)

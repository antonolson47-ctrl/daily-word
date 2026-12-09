# Hosting

The site is served by **Cloudflare Pages** (project `daily-word`, https://daily-word-ei1.pages.dev) for dailywordptl.com and www.dailywordptl.com.
Every push to `main` deploys automatically: no build command, output directory `docs/` (built by `build.py` / `publish_verse.py`).
GitHub Pages is no longer used for the live domain (it was disabled as the host on Dec 9 2026 after repeated deploy timeouts; the docs/ folder exceeds GitHub's 1 GB limit).
GA/GTM tag ID and Search Console token live in `analytics.json`.

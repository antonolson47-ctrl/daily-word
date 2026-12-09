# Hosting

The site is served by **Cloudflare Pages** (project `daily-word`, https://daily-word-ei1.pages.dev) for dailywordptl.com and www.dailywordptl.com.
Every push to `main` deploys automatically: no build command, output directory `docs/` (built by `build.py` / `publish_verse.py`).
GitHub Pages is still enabled only as a fallback; its deploys were timing out because docs/ exceeds GitHub's 1 GB site limit, so DNS was moved to Cloudflare Pages on Dec 9 2026.
GA/GTM tag ID and Search Console token live in `analytics.json`.

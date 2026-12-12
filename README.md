# hyrox-ticket-watcher

Checks HYROX Kuala Lumpur every 10 minutes for **HYROX PRO DOUBLES MEN | Saturday (12 Dec)** tickets
and sends an urgent ntfy push (topic set in `.github/workflows/check.yml`) when any are available.

- `check.py` reads live data from the ticket shop (`saleStatus`) and the main checkout (`v` = tickets left, `active` = on sale), and alerts if either shows availability.
- Runs via GitHub Actions on a `*/10` schedule; stops itself at midnight KL time on 12 Dec 2026.
- Test alerts: Actions → "Check HYROX Pro Doubles Men tickets" → Run workflow → tick "Send a test notification".
- To stop early: Actions → the workflow → "…" → Disable workflow.

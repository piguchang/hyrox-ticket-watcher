# hyrox-ticket-watcher

Checks the HYROX Kuala Lumpur checkout every 10 minutes for **SPECTATOR | Saturday (12 Dec)** tickets
and sends an urgent ntfy push (topic set in `.github/workflows/check.yml`) when any are available.

- `check.py` reads the live ticket data embedded in the checkout page (`v` = tickets left, `active` = on sale).
- Runs via GitHub Actions on a `*/10` schedule; stops itself after 12 Dec 2026, 18:00 KL time.
- Test alerts: Actions → "Check HYROX spectator tickets" → Run workflow → tick "Send a test notification".
- To stop early: Actions → the workflow → "…" → Disable workflow.

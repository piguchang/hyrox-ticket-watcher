"""Check HYROX Kuala Lumpur for adult SPECTATOR | Saturday ticket availability.

The checkout page embeds live ticket data (Next.js __NEXT_DATA__, served no-store).
Each ticket has `v` = remaining stock and `active` = on sale.

Exit codes: 0 = checked OK (available or not), 1 = could not check.
Env: NTFY_TOPIC (required to send alerts), TEST_NOTIFY=1 to send a test push.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request

PAGE_URL = (
    "https://malaysia.hyrox.com/checkout/"
    "hyrox-airasia-kuala-lumpur-season-26-27-gjo5z9?embedded=true&boxOnly=true"
)
BUY_URL = "https://malaysia.hyrox.com/checkout/hyrox-airasia-kuala-lumpur-season-26-27-gjo5z9"
TICKET_ID = "6a3e77e7a9a9cd1351a10397"  # SPECTATOR | Saturday
TICKET_NAME = "SPECTATOR | Saturday"
# Stop checking after Sat 12 Dec 2026, 18:00 Kuala Lumpur time (10:00 UTC).
STOP_AFTER = dt.datetime(2026, 12, 12, 10, 0, tzinfo=dt.timezone.utc)
UA = "Mozilla/5.0 (compatible; ticket-availability-check/1.0)"


def notify(title, message, priority="default", tags=""):
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        print("NTFY_TOPIC not set; skipping notification")
        return
    req = urllib.request.Request(
        f"https://ntfy.sh/{topic}",
        data=message.encode(),
        headers={"Title": title, "Priority": priority, "Tags": tags, "Click": BUY_URL},
        method="POST",
    )
    urllib.request.urlopen(req, timeout=20).read()
    print(f"notification sent: {title}")


def fetch_ticket():
    req = urllib.request.Request(PAGE_URL, headers={"User-Agent": UA})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise RuntimeError("page has no __NEXT_DATA__ block (layout changed?)")
    tickets = json.loads(m.group(1))["props"]["pageProps"]["event"]["tickets"]
    for t in tickets:
        if t.get("id") == TICKET_ID:
            return t
    for t in tickets:  # fallback if the organiser recreated the ticket type
        if t.get("name", "").strip().upper() == TICKET_NAME.upper():
            return t
    raise RuntimeError(f"ticket '{TICKET_NAME}' not found on page")


def main():
    now = dt.datetime.now(dt.timezone.utc)
    if os.environ.get("TEST_NOTIFY") == "1":
        notify("HYROX watcher test", "Test alert: notifications are working.", "high", "white_check_mark")
        return 0
    if now > STOP_AFTER:
        print("event day has passed; nothing to do")
        return 0
    try:
        t = fetch_ticket()
    except Exception as e:  # noqa: BLE001
        print(f"ERROR: {e}")
        notify("HYROX watcher: check failed", f"Could not check tickets: {e}", "low", "warning")
        return 1

    left, active = t.get("v", 0), t.get("active", False)
    print(f"{now:%Y-%m-%d %H:%M} UTC | {t['name']} | left={left} active={active}")
    if active and left > 0:
        notify(
            "SPECTATOR Saturday tickets AVAILABLE",
            f"{left} left at RM{t.get('price')}. Tap to open checkout.",
            "urgent",
            "rotating_light,ticket",
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())

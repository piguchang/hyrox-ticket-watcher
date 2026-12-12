"""Check HYROX Kuala Lumpur for HYROX PRO DOUBLES MEN | Saturday availability.

Two signals, both from live Next.js __NEXT_DATA__ embedded in the pages (served no-store):
  1. The ticket shop the user buys from: shop.saleStatus ("soldOut" when nothing is left)
     and whether the Pro Doubles Men ticket is active in that shop.
  2. The main checkout: per-ticket `v` = tickets left (negative = oversold), `active` = on sale.
The shop uses the event's global inventory, so returned tickets should show in both.
Alert when either signal shows availability.

Exit codes: 0 = checked OK (available or not), 1 = could not check.
Env: NTFY_TOPIC (required to send alerts), TEST_NOTIFY=1 to send a test push.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request

SHOP_URL = "https://malaysia.hyrox.com/event/6a3e77e782e963fd28e1beeb/6b000e9612c3f2dc50dabd02"
CHECKOUT_URL = (
    "https://malaysia.hyrox.com/checkout/"
    "hyrox-airasia-kuala-lumpur-season-26-27-gjo5z9?embedded=true&boxOnly=true"
)
BUY_URL = SHOP_URL
TICKET_ID = "6a3e77e7a9a9cd1351a1034c"  # HYROX PRO DOUBLES MEN | Saturday
TICKET_NAME = "HYROX PRO DOUBLES MEN | Saturday"
# Stop checking after Sat 12 Dec 2026, midnight Kuala Lumpur time (16:00 UTC).
STOP_AFTER = dt.datetime(2026, 12, 12, 16, 0, tzinfo=dt.timezone.utc)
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


def page_props(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise RuntimeError(f"no __NEXT_DATA__ block on {url} (layout changed?)")
    return json.loads(m.group(1))["props"]["pageProps"]


def find_ticket(tickets, id_key):
    for t in tickets:
        if t.get(id_key) == TICKET_ID:
            return t
    for t in tickets:  # fallback if the organiser recreated the ticket type
        if t.get("name", "").strip().upper() == TICKET_NAME.upper():
            return t
    raise RuntimeError(f"ticket '{TICKET_NAME}' not found")


def main():
    now = dt.datetime.now(dt.timezone.utc)
    if os.environ.get("TEST_NOTIFY") == "1":
        notify("HYROX watcher test", "Test alert: notifications are working.", "high", "white_check_mark")
        return 0
    if now > STOP_AFTER:
        print("race day has passed; nothing to do")
        return 0
    try:
        shop = page_props(SHOP_URL)["shop"]
        shop_status = shop.get("saleStatus")
        shop_ticket_active = find_ticket(shop["tickets"], "_id").get("active", False)
        ct = find_ticket(page_props(CHECKOUT_URL)["event"]["tickets"], "id")
        left, checkout_active = ct.get("v", 0), ct.get("active", False)
    except Exception as e:  # noqa: BLE001
        print(f"ERROR: {e}")
        notify("HYROX watcher: check failed", f"Could not check tickets: {e}", "low", "warning")
        return 1

    print(
        f"{now:%Y-%m-%d %H:%M} UTC | {TICKET_NAME} | shop saleStatus={shop_status} "
        f"shop_active={shop_ticket_active} | checkout left={left} active={checkout_active}"
    )
    shop_open = shop_status != "soldOut" and shop_ticket_active
    checkout_open = checkout_active and left > 0
    if shop_open or checkout_open:
        detail = f"{left} left" if left > 0 else f"shop status: {shop_status}"
        notify(
            "PRO DOUBLES MEN (Sat) may be AVAILABLE",
            f"{detail}, RM{ct.get('price')}. Tap to open the ticket shop.",
            "urgent",
            "rotating_light,ticket",
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())

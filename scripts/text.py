#!/usr/bin/env python3
"""Text Quan a short fantasy alert.

  python3 scripts/text.py "SWAP (Dirty South): start Perine over Singletary before 1:00"
  python3 scripts/text.py --urgent "..."     # sends even during quiet hours

Same delivery path as the NFL picks agent (configured in the cloud environment, never
in the repo):
  1. ALERT_WEBHOOK_URL: Quan's Google Apps Script web app; it emails his phone's carrier
     text gateway from Gmail (his carrier blocks bulk mail servers).
  2. Fallback: Brevo email API to ALERT_SMS_EMAIL from ALERT_FROM_EMAIL (the proxy injects
     the Brevo key).

Texts are one plain line, max 450 characters. Quiet hours 11:00pm-7:30am ET: held unless
--urgent. Prints a JSON result; exit code 1 if it wasn't sent.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

MAX_LEN = 450  # includes the "[Sat 1:26p] " send-time prefix
UA = "Mozilla/5.0 (fantasy-agent)"


def quiet_now():
    t = datetime.now(ZoneInfo("America/New_York")).strftime("%H:%M")
    return t >= "23:00" or t < "07:30"


def via_webhook(url, body):
    data = urllib.parse.urlencode({"body": body}).encode()
    req = urllib.request.Request(url, data=data, method="POST", headers={
        "User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=60) as r:  # follows Apps Script's 302
        return r.read().decode(errors="replace").strip()[:200]


def via_brevo(to_addr, from_addr, body):
    payload = {"sender": {"email": from_addr, "name": "Fantasy"}, "to": [{"email": to_addr}],
               "subject": "Fantasy", "textContent": body}
    req = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email", data=json.dumps(payload).encode(), method="POST",
        headers={"User-Agent": UA, "Content-Type": "application/json",
                 "Accept": "application/json", "api-key": "proxy-injected"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode() or "{}")


def stamp():
    """Send time, e.g. '[Sat 1:26p]', so a text the carrier delivers late is obvious."""
    now = datetime.now(ZoneInfo("America/New_York"))
    hour = now.hour % 12 or 12
    return f"[{now:%a} {hour}:{now:%M}{'a' if now.hour < 12 else 'p'}]"


def send(body, urgent=False):
    body = f"{stamp()} " + " ".join(body.split())
    if len(body) > MAX_LEN:
        body = body[:MAX_LEN - 3] + "..."
    rec = {"body": body, "urgent": urgent}
    if quiet_now() and not urgent:
        rec["status"] = "held_quiet_hours"
        return rec
    hook = os.getenv("ALERT_WEBHOOK_URL")
    gw, frm = os.getenv("ALERT_SMS_EMAIL"), os.getenv("ALERT_FROM_EMAIL")
    try:
        if hook:
            reply = via_webhook(hook, body)
            rec.update(status="sent" if reply == "ok" else "error", channel="gmail-script", reply=reply)
            if reply == "ok":
                return rec
        if gw and frm:
            r = via_brevo(gw, frm, body)
            rec.update(status="sent", channel="email-to-text", id=r.get("messageId"))
        elif "status" not in rec:
            rec["status"] = "no_text_config"
    except (urllib.error.URLError, urllib.error.HTTPError) as e:
        # never log the webhook URL: it's a private link
        rec.update(status="error", error=str(e)[:200].replace(hook or "\0", "<ALERT_WEBHOOK_URL>"))
    return rec


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--urgent"]
    if not args:
        sys.exit(__doc__)
    out = send(" ".join(args), urgent="--urgent" in sys.argv)
    print(json.dumps(out))
    sys.exit(0 if out.get("status") in ("sent", "held_quiet_hours") else 1)

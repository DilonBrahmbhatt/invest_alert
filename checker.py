import os, re, json, html, smtplib
from datetime import datetime, date, timedelta
from email.message import EmailMessage
from zoneinfo import ZoneInfo
import requests
from strict import big_news

MIN_YIELD = 3.0        # dividend / price, percent (alert if above)
NSE = "https://www.nseindia.com"

def parse_dividend(subject):
    if "dividend" not in subject.lower():
        return 0.0
    return sum(float(x) for x in re.findall(r"\b(?:rs|re)\.?\s*([\d.]*\d)", subject, re.I))

def last_buy_day(ex):
    d = ex - timedelta(days=1)
    while d.weekday() > 4:   # skips weekends, NOT market holidays
        d -= timedelta(days=1)
    return d

def session():
    s = requests.Session()
    s.headers.update({"User-Agent": "Mozilla/5.0", "Accept": "application/json,text/html",
                      "Accept-Language": "en-US,en", "Referer": NSE})
    s.get(NSE, timeout=20)
    return s

def get(s, path):
    r = s.get(NSE + path, timeout=30)
    r.raise_for_status()
    return r.json()

def price(s, sym):
    import yfinance as yf   # NSE blocks its quote API from GitHub
    return float(yf.Ticker(sym + ".NS").history(period="5d")["Close"].dropna().iloc[-1])

def dated(path, back, ahead):
    d = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    return f"{path}&from_date={d - timedelta(back):%d-%m-%Y}&to_date={d + timedelta(ahead):%d-%m-%Y}"

def send(subject, body):
    m = EmailMessage()
    m["Subject"], m["From"], m["To"] = subject, os.environ["MAIL_USER"], os.environ["MAIL_TO"]
    m.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as x:
        x.login(os.environ["MAIL_USER"], os.environ["MAIL_PASS"])
        x.send_message(m)

def load(path, default):
    try:
        with open(path) as f: return json.load(f)
    except FileNotFoundError:
        return default

def main():
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    today = now.date()
    seen = set(load("docs/seen.json", []))
    data = load("docs/data.json", {"alerts": []})
    s = session()
    found = []

    for a in get(s, dated("/api/corporates-corporateActions?index=equities", 0, 45)):
        sym, subj = a.get("symbol", ""), a.get("subject", "")
        try:
            ex = datetime.strptime(a.get("exDate", ""), "%d-%b-%Y").date()
        except ValueError:
            continue
        buy = last_buy_day(ex)
        if buy < today or (buy == today and now.strftime("%H:%M") >= "15:30"):
            continue
        key = f"CA|{sym}|{subj}|{ex}"
        if key in seen:
            continue
        kind, note = None, subj
        if "bonus" in subj.lower() and "debenture" not in subj.lower():
            kind = "Bonus"
        div = parse_dividend(subj)
        if div:
            try:
                y = div / price(s, sym) * 100
                if y > MIN_YIELD:
                    kind = kind or "Dividend"
                    note = f"{subj} (yield {y:.2f}%)"
            except Exception as e:
                print("price failed", sym, e)
        if kind:
            found.append((key, {"type": kind, "symbol": sym, "detail": note,
                "ex": str(ex), "buy": str(buy), "link": NSE + "/companies-listing/corporate-filings-actions"}))

    for a in get(s, dated("/api/corporate-announcements?index=equities", 1, 0)):
        sym = a.get("symbol", "")
        text = f"{a.get('desc','')}. {a.get('attchmntText','')}"
        key = f"AN|{sym}|{a.get('an_dt','')}|{a.get('desc','')}"
        reason = big_news(sym, text) if key not in seen else None
        if reason:
            found.append((key, {"type": "Big news", "symbol": sym, "detail": f"{reason}: {text[:300]}",
                "ex": "", "buy": "", "link": a.get("attchmntFile") or NSE}))

    failed = False
    for key, x in found:
        body = f"{x['symbol']}: {x['detail']}\n"
        if x["ex"]:
            body += f"Ex-date: {x['ex']}\nLast day to buy: {x['buy']} (check market holidays)\n"
        body += f"Verify the filing: {x['link']}\nThis is an alert, not advice to buy."
        try:
            send(f"{x['type']} alert: {x['symbol']}", body)
        except Exception as e:
            print("mail failed", e); failed = True
            continue
        seen.add(key)
        data["alerts"].insert(0, x)

    data["alerts"] = data["alerts"][:200]
    data["checked"] = now.strftime("%d %b %Y, %H:%M IST")
    with open("docs/data.json", "w") as f: json.dump(data, f)
    with open("docs/seen.json", "w") as f: json.dump(sorted(seen), f)
    if failed: raise SystemExit(1)

if __name__ == "__main__":
    main()

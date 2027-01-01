"""Strict news filter: every check must pass. Missing data = no email."""
import re
import yfinance as yf

RED = r"penalt|fraud|default|resign|raid|search and seizure|downgrad|insolven|cancel|terminat|show cause|clarification|closure|letter of intent|\bmou\b|non[- ]binding|\bl1\b|lowest bidder|court|tribunal|income tax|gst|demand"

def event(text):
    t = text.lower()
    if re.search(RED, t):
        return None
    if re.search(r"buy[\s-]?back", t) and "open market" not in t and "tender" in t:
        return ("Tender buyback", None)
    if re.search(r"\b(order|contract)s?\b", t):
        nums = [float(n.replace(",", "")) for n in
                re.findall(r"(?:rs\.?|inr|₹)\s*([\d,]*\d(?:\.\d+)?)\s*(?:crore|cr\b)", t)]
        if nums:
            return ("Large order", max(nums))
    return None

def quality(symbol, order_cr):
    i = yf.Ticker(symbol + ".NS").info
    def need(k):
        v = i.get(k)
        if v is None:
            raise ValueError("missing " + k)
        return v
    revenue = need("totalRevenue") / 1e7
    checks = {
        "market value >= Rs 5,000 cr": need("marketCap") / 1e7 >= 5000,
        "net profit margin >= 8%": need("profitMargins") >= 0.08,
        "return on equity >= 15%": need("returnOnEquity") >= 0.15,
        "debt/equity <= 0.5": need("debtToEquity") <= 50,
        "positive operating cash flow": need("operatingCashflow") > 0,
        "revenue growing >= 10%": need("revenueGrowth") >= 0.10,
        "P/E between 0 and 40": 0 < need("trailingPE") <= 40,
        "traded >= Rs 10 cr a day": need("averageVolume") * need("currentPrice") >= 1e8,
    }
    if order_cr is not None:
        checks["order >= 10% of yearly revenue"] = order_cr >= 0.10 * revenue
    return checks

def big_news(symbol, text):
    e = event(text)
    if not e:
        return None
    try:
        checks = quality(symbol, e[1])
    except Exception as err:
        print("skipped", symbol, err)
        return None
    if all(checks.values()):
        return f"{e[0]}. Passed: " + "; ".join(checks)
    return None

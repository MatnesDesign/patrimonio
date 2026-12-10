"""Scarica i prezzi aggiornati dei prodotti elencati in isin.json e li scrive in prices.json.

Fonti pubbliche e gratuite:
- Financial Times (fondi comuni, per ISIN)
- Borsa Italiana (BTP, obbligazioni ed ETF quotati a Milano)
- Banca Centrale Europea (cambi di riferimento)

Usa solo la libreria standard di Python: nessuna dipendenza da installare.
Uso:  python scripts/update_prices.py
"""
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = "patrimonio-prezzi/1.0 (+uso personale, una lettura al giorno)"
MESI = {m: i + 1 for i, m in enumerate(
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "it,en"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def num_en(s):
    return float(s.replace(",", ""))


def num_it(s):
    return float(s.replace(".", "").replace(",", "."))


def ft_fund(isin, cur):
    html = get(f"https://markets.ft.com/data/funds/tearsheet/summary?s={isin}:{cur}")
    m = re.search(r"Price \(([A-Z]{3})\)</span><span[^>]*>([\d,]*\.?\d+)", html)
    if not m:
        raise ValueError("prezzo non trovato su FT")
    out = {"price": num_en(m.group(2)), "cur": m.group(1), "src": "FT"}
    c = re.search(r"Today's Change</span><span[^>]*>(?:<span[^>]*>)?(?:<i[^>]*></i>)?\s*([+-]?[\d,]*\.?\d+)", html)
    if c:
        out["chg"] = num_en(c.group(1))
    d = re.search(r"as of ([A-Z][a-z]{2}) (\d{1,2}) (\d{4})", html)
    if d:
        out["date"] = f"{d.group(3)}-{MESI[d.group(1)]:02d}-{int(d.group(2)):02d}"
    return out


def borsa(isin, kind):
    paths = {
        "btp": "obbligazioni/mot/btp/scheda",
        "obbl": "obbligazioni/mot/obbligazioni-in-euro/scheda",
        "etf": "etf/scheda",
        "azione": "azioni/scheda",
    }
    html = get(f"https://www.borsaitaliana.it/borsa/{paths[kind]}/{isin}.html?lang=it")
    m = re.search(r"<strong>\s*(\d{1,3}(?:\.\d{3})*,\d+)\s*</strong>\s*</span>\s*"
                  r"<span[^>]*>\s*<strong>\s*([+-]?\d+(?:,\d+)?)\s*%", html)
    if not m:
        m = re.search(r"formatPrice[^>]*>\s*<strong>\s*(\d{1,3}(?:\.\d{3})*,\d+)", html)
        if not m:
            raise ValueError("prezzo non trovato su Borsa Italiana")
        price, pct = num_it(m.group(1)), None
    else:
        price, pct = num_it(m.group(1)), num_it(m.group(2))
    out = {"price": price, "cur": "EUR", "src": "Borsa Italiana"}
    if pct is not None:
        out["chg"] = round(price - price / (1 + pct / 100), 6)
    d = re.search(r"Ultimo Contratto.{0,200}?(\d{2})/(\d{2})/(\d{2})", html, re.S)
    if d:
        out["date"] = f"20{d.group(3)}-{d.group(2)}-{d.group(1)}"
    return out


def ecb_rates():
    xml = get("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml")
    day = re.search(r"time=['\"](\d{4}-\d{2}-\d{2})", xml).group(1)
    rates = {c: float(r) for c, r in re.findall(r"currency=['\"]([A-Z]{3})['\"]\s+rate=['\"]([\d.]+)", xml)}
    return day, rates


def main():
    items = json.loads((ROOT / "isin.json").read_text(encoding="utf-8"))
    old_path = ROOT / "prices.json"
    old = json.loads(old_path.read_text(encoding="utf-8")) if old_path.exists() else {}
    out = {"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "fx": old.get("fx", {}), "prices": old.get("prices", {}), "errors": {}}
    try:
        day, rates = ecb_rates()
        out["fx"] = {"date": day, "src": "BCE", "rates": rates}
    except Exception as e:  # noqa: BLE001
        out["errors"]["FX"] = str(e)

    for it in items:
        isin, src = it["isin"], it.get("src", "ft")
        try:
            if src == "ft":
                p = ft_fund(isin, it.get("cur", "EUR"))
            else:
                p = borsa(isin, src)
            p["ok"] = out["updated"]
            out["prices"][isin] = p
            print(f"OK  {isin}  {p['price']} {p['cur']}  {p.get('date', '')}  chg={p.get('chg')}")
        except Exception as e:  # noqa: BLE001
            out["errors"][isin] = str(e)
            print(f"ERR {isin}  {e}", file=sys.stderr)
        time.sleep(1.5)

    old_path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    n_ok = len(items) - len([k for k in out["errors"] if k != "FX"])
    print(f"{n_ok}/{len(items)} prezzi aggiornati")
    return 0 if n_ok else 1


if __name__ == "__main__":
    sys.exit(main())

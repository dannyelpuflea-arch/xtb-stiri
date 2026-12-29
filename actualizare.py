#!/usr/bin/env python3
"""
Știri live și semnale – actualizarea din oră în oră.

1. Adună știri din surse RSS, le pune pe categorii și le dă un ton (crește / scade).
2. Ia prețuri de la Yahoo Finance (rezervă: stooq.com).
3. O dată pe zi calculează semnalele tehnice pe până la 10 ani de istoric și le verifică pe trecut.
4. La fiecare rulare ajustează semnalele cu știrile din ultimele 72 de ore.
5. Scrie datele pentru pagina-aplicație (docs/data/*.json) și trimite notificări pe telefon prin ntfy.

Semnalele sunt calcule mecanice, nu recomandări personalizate de investiții.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests

import config as C

TZ = ZoneInfo("Europe/Bucharest")
ORA_START, ORA_STOP = 8, 22
DATA_DIR = os.environ.get("DATA_DIR", "docs/data")
STATE_FILE = os.environ.get("STATE_FILE", "state/state.json")
NTFY_SERVER = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()
NTFY_TOKEN = os.environ.get("NTFY_TOKEN", "").strip()
PAGE_URL = os.environ.get("PAGE_URL", "").strip()
DRY_RUN = os.environ.get("DRY_RUN") == "1"
FORCE_MODE = os.environ.get("FORCE_MODE", "").strip().lower()
FORCE_REFRESH = os.environ.get("FORCE_REFRESH") == "1"
if FORCE_MODE in ("automat", "auto"):
    FORCE_MODE = ""

UA = {"User-Agent": "Mozilla/5.0 (compatible; stiri-live/2.0)"}
MAX_BYTES = 3800
ZILE_ARHIVA = 7          # câte zile păstrăm știrile în aplicație
MAX_STIRI = 3000
ORE_STIRI_SEMNAL = 72
SL_ATR, TP_ATR = 1.5, 3.0
SCOR_DEMO = 75
ZILE_RO = ["luni", "marți", "miercuri", "joi", "vineri", "sâmbătă", "duminică"]
LUNI_RO = ["ian.", "feb.", "mar.", "apr.", "mai", "iun.", "iul.", "aug.", "sept.", "oct.", "nov.", "dec."]
INSTR = {i["id"]: i for i in C.INSTRUMENTE}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def acum_local() -> datetime:
    return datetime.now(TZ)


def citeste_json(cale, implicit):
    try:
        with open(cale, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return implicit


def scrie_json(cale, obiect, compact=True):
    os.makedirs(os.path.dirname(cale) or ".", exist_ok=True)
    tmp = cale + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        if compact:
            json.dump(obiect, f, ensure_ascii=False, separators=(",", ":"), default=str)
        else:
            json.dump(obiect, f, ensure_ascii=False, indent=1, default=str)
    os.replace(tmp, cale)


def zi_ro(d: date) -> str:
    return f"{d.day} {LUNI_RO[d.month - 1]}"


def fmt(p, zec) -> str:
    if p is None or (isinstance(p, float) and math.isnan(p)):
        return "–"
    return f"{p:,.{zec}f}".replace(",", " ")


def pct(x) -> str:
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:+.2f}%"


def r(x, zec=4):
    if x is None:
        return None
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) or math.isinf(x) else round(x, zec)


# =================================================================== PREȚURI
def _yf_download(simboluri, period, interval):
    import yfinance as yf
    for i in range(3):
        try:
            df = yf.download(simboluri, period=period, interval=interval, group_by="ticker",
                             auto_adjust=False, progress=False, threads=True)
            if df is not None and not df.empty:
                return df
        except Exception as e:
            log(f"yfinance {period}/{interval} încercarea {i + 1}: {e}")
        time.sleep(5 * (i + 1))
    return None


def _extrage(df, sim):
    if df is None:
        return None
    try:
        if isinstance(df.columns, pd.MultiIndex):
            if sim in df.columns.get_level_values(0):
                sub = df[sim]
            elif sim in df.columns.get_level_values(1):
                sub = df.xs(sim, axis=1, level=1)
            else:
                return None
        else:
            sub = df
        sub = sub[["Open", "High", "Low", "Close"]].astype(float).dropna(subset=["Close"])
        if len(sub) == 0:
            return None
        sub.index = pd.to_datetime(sub.index)
        if sub.index.tz is not None:
            sub.index = sub.index.tz_convert(None)
        return sub
    except (KeyError, ValueError, TypeError):
        return None


def _stooq(sim, zile):
    try:
        url = f"https://stooq.com/q/d/l/?s={sim}&i=d"
        rr = requests.get(url, headers=UA, timeout=20)
        rr.raise_for_status()
        df = pd.read_csv(io.StringIO(rr.text))
        if "Close" not in df.columns or df.empty:
            return None
        df["Date"] = pd.to_datetime(df["Date"])
        df = df.set_index("Date")[["Open", "High", "Low", "Close"]].astype(float).dropna(subset=["Close"])
        return df[df.index >= pd.Timestamp(date.today() - timedelta(days=zile))]
    except Exception as e:
        log(f"stooq {sim}: {e}")
        return None


def preturi(period: str, interval: str, st: dict) -> dict:
    """Întoarce {id: DataFrame} pentru toate instrumentele. Încearcă simbolurile de rezervă."""
    rezolvate = st.setdefault("simboluri", {})
    principal = {i["id"]: rezolvate.get(i["id"], i["yahoo"][0]) for i in C.INSTRUMENTE}
    df = _yf_download(sorted(set(principal.values())), period, interval)
    rez = {iid: _extrage(df, s) for iid, s in principal.items()}
    zile = {"1y": 400, "10y": 3700, "1mo": 40, "5d": 8}.get(period, 400)
    for i in C.INSTRUMENTE:
        if rez.get(i["id"]) is not None:
            continue
        for alt in i["yahoo"]:
            if alt == principal[i["id"]]:
                continue
            d = _extrage(_yf_download([alt], period, interval), alt)
            if d is not None:
                rez[i["id"]], rezolvate[i["id"]] = d, alt
                break
        if rez.get(i["id"]) is None and interval == "1d" and i.get("stooq"):
            rez[i["id"]] = _stooq(i["stooq"], zile)
        if rez.get(i["id"]) is None:
            log(f"Fără date pentru {i['nume']}")
    return rez


# =================================================================== INDICATORI ȘI SEMNALE
def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def rsi(s, n=14):
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.where(dn != 0))).fillna(100)


def atr(df, n=14):
    pc = df["Close"].shift(1)
    tr = pd.concat([df["High"] - df["Low"], (df["High"] - pc).abs(), (df["Low"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


# Intervalele de timp. „sursa” = ce date folosește; ma = mediile (rapidă, lentă);
# rng = intervalul de ieșire; oriz = după câte lumânări verificăm; nou = câte lumânări e „semnal nou”.
TF = {
    "swing": dict(nume="3–4 zile", sursa="zi", ma=(10, 50), rng=10, oriz=4, nou=3, unit="zile",
                  dupa="după 4 ședințe", demo="swing 3–5 zile"),
    "zi": dict(nume="Zilnic", sursa="zi", ma=(50, 200), rng=20, oriz=20, nou=5, unit="zile",
               dupa="după 20 de ședințe", demo="swing"),
    "h1": dict(nume="H1", sursa="h1", ma=(50, 200), rng=20, oriz=8, nou=6, unit="ore",
               dupa="după 8 ore", demo="intraday"),
    "m30": dict(nume="30M", sursa="m30", ma=(50, 200), rng=20, oriz=8, nou=6, unit="lumânări de 30 de minute",
                dupa="după 8 lumânări (4 ore)", demo="intraday"),
}
DURATA = {"h1": timedelta(hours=1), "m30": timedelta(minutes=30)}


def componente(df, ma=(50, 200), rng=20):
    """Scorul tehnic pe fiecare lumânare: trend 40, ieșirea din interval 20, MACD 20, RSI 20."""
    c = df["Close"]
    rap, lent = c.rolling(ma[0]).mean(), c.rolling(ma[1]).mean()
    trend = 20 * np.sign(c - lent) + 20 * np.sign(rap - lent)
    mx, mn = c.shift(1).rolling(rng).max(), c.shift(1).rolling(rng).min()
    iesire = pd.Series(np.where(c > mx, 1.0, np.where(c < mn, -1.0, np.nan)), index=c.index).ffill().fillna(0)
    m = ema(c, 12) - ema(c, 26)
    macd = 20 * np.sign(m - ema(m, 9))
    rr = rsi(c)
    rsic = pd.Series(np.where((rr >= 55) & (rr <= 70), 20, np.where((rr >= 30) & (rr <= 45), -20, 0)), index=c.index)
    scor = (trend + 20 * iesire + macd + rsic).where(lent.notna())
    return dict(rap=rap, lent=lent, iesire=iesire, macd=macd, rsi=rr, scor=scor)


def stari(scor: pd.Series):
    """Semnalul pornește la ±60 și ține până când scorul trece de ±40 înapoi."""
    st, starea, intrari = [], 0, []
    for i, s in enumerate(scor.values):
        if s is None or np.isnan(s):
            st.append(0)
            continue
        if starea == 1 and s < 40:
            starea = 0
        elif starea == -1 and s > -40:
            starea = 0
        if starea == 0:
            if s >= 60:
                starea = 1
                intrari.append((i, 1))
            elif s <= -60:
                starea = -1
                intrari.append((i, -1))
        st.append(starea)
    return st, intrari


def incheiate(df, tf: str, acum_utc: datetime):
    """Păstrează doar lumânările încheiate."""
    if TF[tf]["sursa"] == "zi":
        azi = acum_utc.astimezone(TZ).date()
        return df[[d.date() < azi for d in df.index]]
    limita = acum_utc.replace(tzinfo=None) - DURATA[TF[tf]["sursa"]]
    return df[df.index <= limita]


def eticheta(ts, tf):
    return ts.date().isoformat() if TF[tf]["sursa"] == "zi" else ts.strftime("%Y-%m-%dT%H:%MZ")


def de(n: int) -> str:
    """În română: „10 zile”, dar „50 de zile”."""
    return f"{n} de" if n % 100 >= 20 or (n and n % 100 == 0) else f"{n}"


def analizeaza(iid: str, df: pd.DataFrame, tf: str, acum_utc: datetime) -> dict | None:
    info, p = INSTR[iid], TF[tf]
    df = incheiate(df, tf, acum_utc)
    if df is None or len(df) < p["ma"][1] + 40:
        return None
    k = componente(df, p["ma"], p["rng"])
    c = df["Close"]
    n = len(c)
    st, intrari = stari(k["scor"])
    starea = st[-1]
    C_ = float(c.iloc[-1])
    et = [eticheta(t, tf) for t in df.index]
    H = p["oriz"]

    fwd = c.shift(-H) / c - 1
    valid = k["scor"].notna() & fwd.notna()
    cump = [float(fwd.iloc[i]) for i, t in intrari if t == 1 and not math.isnan(fwd.iloc[i])]
    vanz = [float(fwd.iloc[i]) for i, t in intrari if t == -1 and not math.isnan(fwd.iloc[i])]
    span = (df.index[-1] - df.index[0]).days
    stat = dict(cump_n=len(cump), cump_ok=sum(1 for f in cump if f > 0), vanz_n=len(vanz),
                vanz_ok=sum(1 for f in vanz if f < 0), baza_n=int(valid.sum()),
                baza_sus=int((fwd[valid] > 0).sum()), baza_jos=int((fwd[valid] < 0).sum()),
                perioada=(f"{span / 365.25:.1f} ani".replace(".", ",") if span >= 365 else f"{span} de zile"))

    din = None
    if starea != 0:
        i0 = max(i for i, t in intrari if t == starea)
        din = dict(data=et[i0], pret=r(c.iloc[i0], 6), schimbare=r((C_ / c.iloc[i0] - 1) * 100, 2),
                   nou=(n - 1 - i0) < p["nou"])

    u = p["unit"]
    lent, rap = float(k["lent"].iloc[-1]), float(k["rap"].iloc[-1])
    a, b = p["ma"]
    if C_ > lent and rap > lent:
        tr = f"Tendință de creștere: prețul e peste media de {de(b)} {u}, iar media de {de(a)} {u} e peste cea de {de(b)} {u}."
    elif C_ < lent and rap < lent:
        tr = f"Tendință de scădere: prețul e sub media de {de(b)} {u}, iar media de {de(a)} {u} e sub cea de {de(b)} {u}."
    else:
        tr = (f"Tendință mixtă: prețul e {'peste' if C_ > lent else 'sub'} media de {de(b)} {u}, iar media de "
              f"{de(a)} {u} e {'peste' if rap > lent else 'sub'} cea de {de(b)} {u}.")
    ie = float(k["iesire"].iloc[-1])
    rng = p["rng"]
    ies = (f"Ultima ieșire din intervalul ultimelor {de(rng)} {u} a fost în sus." if ie > 0 else
           f"Ultima ieșire din intervalul ultimelor {de(rng)} {u} a fost în jos." if ie < 0 else
           f"Prețul nu a ieșit încă din intervalul ultimelor {de(rng)} {u}.")
    mac = "MACD arată că mișcarea prinde putere în sus." if k["macd"].iloc[-1] > 0 else "MACD arată că mișcarea prinde putere în jos."
    R = float(k["rsi"].iloc[-1])
    zona = ("peste 70, supracumpărat (nu adaugă puncte)" if R > 70 else "între 55 și 70, impuls pozitiv" if R >= 55 else
            "în zona normală" if R > 45 else "între 30 și 45, impuls negativ" if R >= 30 else
            "sub 30, supravândut (nu adaugă puncte)")
    motive = [tr, ies, mac, f"RSI este {R:.0f}: {zona}."]

    ult = c.iloc[-rng:]
    misc = float(c.diff().abs().iloc[-rng:].mean())
    A = float(atr(df).iloc[-1])
    if starea == 1:
        sl, tp = C_ - SL_ATR * A, C_ + TP_ATR * A
    elif starea == -1:
        sl, tp = C_ + SL_ATR * A, C_ - TP_ATR * A
    else:
        sl = tp = None

    g0 = max(0, n - 260)
    zec = info["zec"]
    grafic = dict(d=et[g0:], p=[r(x, zec + 2) for x in c.iloc[g0:]], m50=[r(x, zec + 2) for x in k["rap"].iloc[g0:]],
                  m200=[r(x, zec + 2) for x in k["lent"].iloc[g0:]])
    marcaje = [dict(d=et[i], t=t, p=r(c.iloc[i], zec + 2)) for i, t in intrari if i >= g0]
    istoric = [dict(d=et[i], t=t, p=r(c.iloc[i], zec + 2), f=None if math.isnan(fwd.iloc[i]) else r(fwd.iloc[i] * 100, 1))
               for i, t in intrari[-6:]][::-1]
    return dict(id=iid, nume=info["nume"], grup=info["grup"], zec=zec, suf=info.get("suf", ""), pret=r(C_, 6),
                data=et[-1], tehnic=int(k["scor"].iloc[-1]), stare=starea, din=din, motive=motive,
                suport=r(ult.min(), 6), rezistenta=r(ult.max(), 6), miscare=r(misc, 6), miscare_pct=r(misc / C_ * 100, 2),
                atr=r(A, 6), sl=r(sl, 6), tp=r(tp, 6), grafic=grafic, marcaje=marcaje, istoric=istoric, stat=stat)


def agregat(lista):
    s = dict(cump_n=0, cump_ok=0, vanz_n=0, vanz_ok=0, baza_n=0, baza_sus=0, baza_jos=0)
    for x in lista:
        for k in s:
            s[k] += x["stat"][k]
    return s


def pachet(tf, lista, generat_zi):
    p = TF[tf]
    return dict(tf=tf, nume=p["nume"], unit=p["unit"], dupa=p["dupa"], ma=list(p["ma"]), rng=p["rng"], oriz=p["oriz"],
                nou=p["nou"], demo=p["demo"], generat_zi=generat_zi, instrumente=lista, agregat=agregat(lista))


# =================================================================== ȘTIRI
def _tipar(cuv: str):
    k = cuv.strip()
    if k in ("ai", "us"):
        return re.compile(r"(?<![A-Za-z])" + k.upper() + r"(?![A-Za-z])"), True
    granita_dreapta = len(k) <= 4
    p = r"(?<![a-zăâîșşțţ0-9])" + re.escape(k) + (r"(?![a-zăâîșşțţ0-9])" if granita_dreapta else "")
    return re.compile(p), False


_CACHE = {}


def potriveste(titlu: str, cuvinte) -> list[str]:
    jos = titlu.lower()
    gasite = []
    for k in cuvinte:
        if k not in _CACHE:
            _CACHE[k] = _tipar(k)
        tip, caz = _CACHE[k]
        if tip.search(titlu if caz else jos):
            gasite.append(k)
    return gasite


def ton(titlu: str) -> int:
    p, n = len(potriveste(titlu, C.TON_POZITIV)), len(potriveste(titlu, C.TON_NEGATIV))
    return (p > n) - (p < n)


def importanta(titlu: str) -> int:
    return sum(w for w, lst in C.IMPORTANTA.items() for _ in potriveste(titlu, lst))


def citeste_surse():
    import feedparser
    stiri, stare = [], []
    for nume, url, limba, cat_implicite in C.SURSE:
        try:
            rr = requests.get(url, headers=UA, timeout=20)
            rr.raise_for_status()
            feed = feedparser.parse(rr.content)
            if not feed.entries:
                raise ValueError("fără articole")
            stare.append(dict(nume=nume, ok=True))
        except Exception as e:
            log(f"RSS {nume}: {e}")
            stare.append(dict(nume=nume, ok=False))
            continue
        for e in feed.entries[:80]:
            titlu = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", e.get("title") or "")).strip()
            link = (e.get("link") or "").strip()
            if not titlu or not link.startswith("http"):
                continue
            tp = e.get("published_parsed") or e.get("updated_parsed")
            cand = datetime(*tp[:6], tzinfo=timezone.utc) if tp else datetime.now(timezone.utc)
            stiri.append(dict(titlu=titlu, link=link, sursa=nume, cand=cand, implicite=cat_implicite, limba=limba))
    return stiri, stare


def clasifica(s: dict) -> dict | None:
    t = s["titlu"]
    cats = list(s["implicite"])
    for cat, cuv in C.CATEGORII.items():
        if cat not in cats and potriveste(t, cuv):
            cats.append(cat)
    tonul = ton(t)
    legate = {}
    for i in C.INSTRUMENTE:
        gasite = potriveste(t, i["cuvinte"])
        if gasite:
            inv = C.INVERS.get(i["id"], [])
            semn = -1 if any(g in inv for g in gasite) else 1
            legate[i["id"]] = tonul * semn
    if not cats and not legate:
        return None   # știre fără legătură cu piețele
    return dict(id=hashlib.sha1(s["link"].encode()).hexdigest()[:12], t=t, u=s["link"], s=s["sursa"],
                d=s["cand"].astimezone(timezone.utc).isoformat(timespec="minutes"), c=cats, i=legate,
                ton=tonul, imp=importanta(t))


def actualizeaza_arhiva(arhiva: list, noi_brute: list, acum_utc: datetime) -> tuple[list, list]:
    existente = {x["id"] for x in arhiva}
    chei = {re.sub(r"\W+", "", x["t"].lower())[:70] for x in arhiva}
    noi = []
    for s in sorted(noi_brute, key=lambda x: x["cand"]):
        if s["cand"] > acum_utc + timedelta(hours=1):
            s["cand"] = acum_utc
        x = clasifica(s)
        if not x or x["id"] in existente:
            continue
        cheie = re.sub(r"\W+", "", x["t"].lower())[:70]
        if cheie in chei:
            continue
        existente.add(x["id"]); chei.add(cheie)
        noi.append(x)
    limita = (acum_utc - timedelta(days=ZILE_ARHIVA)).isoformat()
    toate = [x for x in arhiva + noi if x["d"] >= limita]
    toate.sort(key=lambda x: x["d"], reverse=True)
    return toate[:MAX_STIRI], noi


def ajustare_stiri(arhiva: list, acum_utc: datetime) -> dict:
    limita = (acum_utc - timedelta(hours=ORE_STIRI_SEMNAL)).isoformat()
    sus, jos = {}, {}
    for x in arhiva:
        if x["d"] < limita:
            continue
        for iid, t in x["i"].items():
            if t > 0:
                sus[iid] = sus.get(iid, 0) + 1
            elif t < 0:
                jos[iid] = jos.get(iid, 0) + 1
    rez = {}
    for i in C.INSTRUMENTE:
        u, d = sus.get(i["id"], 0), jos.get(i["id"], 0)
        rez[i["id"]] = dict(sus=u, jos=d, scor=int(round(30 * (u - d) / (u + d + 3))))
    return rez


def aplica_stiri(semnale: list, adj: dict):
    for s in semnale:
        a = adj.get(s["id"], dict(sus=0, jos=0, scor=0))
        s["stiri"] = a
        if s["stare"] == 1:
            s["final"] = max(-100, min(100, s["tehnic"] + a["scor"]))
            s["status"] = "Așteaptă" if a["scor"] <= -15 else "Cumpărare"
        elif s["stare"] == -1:
            s["final"] = max(-100, min(100, s["tehnic"] + a["scor"]))
            s["status"] = "Așteaptă" if a["scor"] >= 15 else "Vânzare"
        else:
            s["final"] = s["tehnic"]
            s["status"] = "Fără semnal"
        if a["sus"] or a["jos"]:
            semn = "+" if a["scor"] >= 0 else ""
            s["text_stiri"] = (f"Știri din ultimele 72 de ore: ▲ {a['sus']} ▼ {a['jos']} subiecte, "
                               f"schimbă scorul cu {semn}{a['scor']}.")
        else:
            s["text_stiri"] = "Știri din ultimele 72 de ore: fără ton clar."


# =================================================================== CALENDAR
def citeste_calendar():
    try:
        rr = requests.get("https://nfs.faireconomy.media/ff_calendar_thisweek.json", headers=UA, timeout=20)
        rr.raise_for_status()
        data = rr.json()
    except Exception as e:
        log(f"Calendar: {e}")
        return None
    ev = []
    for e in data:
        imp, mon = e.get("impact"), e.get("country")
        if not ((imp == "High" and mon in {"USD", "EUR", "GBP", "JPY", "CHF", "AUD", "CAD", "CNY"})
                or (imp == "Medium" and mon in {"USD", "EUR", "JPY"})):
            continue
        try:
            ora = datetime.fromisoformat(e["date"]).astimezone(TZ)
        except (KeyError, ValueError):
            continue
        ev.append(dict(ora=ora, moneda=mon, titlu=e.get("title", ""), impact=imp,
                       prognoza=e.get("forecast", ""), anterior=e.get("previous", "")))
    return sorted(ev, key=lambda x: x["ora"])


def linie_ev(e, cu_zi=False):
    o = e["ora"].strftime("%H:%M")
    if cu_zi:
        o = f"{ZILE_RO[e['ora'].weekday()]} {o}"
    extra = ", ".join(x for x in [f"prog. {e['prognoza']}" if e["prognoza"] else "",
                                  f"ant. {e['anterior']}" if e["anterior"] else ""] if x)
    return f"{'🔴' if e['impact'] == 'High' else '🟠'} {o} {e['moneda']} – {e['titlu']}" + (f" ({extra})" if extra else "")


# =================================================================== NOTIFICĂRI (ntfy)
def imparte(text):
    bucati, cur = [], ""
    for linie in text.split("\n"):
        nou = (cur + "\n" + linie) if cur else linie
        if len(nou.encode()) > MAX_BYTES and cur:
            bucati.append(cur); cur = linie
        else:
            cur = nou
    return bucati + ([cur] if cur else [])


def trimite(titlu, text, prio=3, taguri=None, actiuni=None):
    bucati = imparte(text.strip())
    for i, b in enumerate(bucati):
        corp = dict(topic=NTFY_TOPIC, title=titlu if len(bucati) == 1 else f"{titlu} ({i + 1}/{len(bucati)})",
                    message=b, priority=prio, tags=taguri or [])
        if PAGE_URL:
            corp["click"] = PAGE_URL
        if actiuni and i == 0:
            corp["actions"] = actiuni[:3]
        if DRY_RUN or not NTFY_TOPIC:
            print(f"\n===== [{prio}] {corp['title']} =====\n{b}\n")
            continue
        antet = {"Authorization": f"Bearer {NTFY_TOKEN}"} if NTFY_TOKEN else {}
        for k in range(3):
            try:
                rr = requests.post(NTFY_SERVER, json=corp, headers=antet, timeout=20)
                if rr.status_code < 300:
                    break
                log(f"ntfy {rr.status_code}: {rr.text[:200]}")
            except Exception as e:
                log(f"ntfy: {e}")
            time.sleep(5 * (k + 1))
        time.sleep(1)


def butoane(stiri):
    b = [dict(action="view", label=f"Știrea {i + 1}", url=s["u"]) for i, s in enumerate(stiri[:2])]
    if PAGE_URL:
        b.append(dict(action="view", label="Deschide aplicația", url=PAGE_URL))
    return b


def alege_stiri(arhiva, st, ore, maxim, acum_utc):
    trimise = set(st.get("stiri_trimise", []))
    limita = (acum_utc - timedelta(hours=ore)).isoformat()
    c = [x for x in arhiva if x["imp"] >= 3 and x["id"] not in trimise and x["d"] >= limita]
    c.sort(key=lambda x: (x["imp"], x["d"]), reverse=True)
    return c[:maxim]


def marcheaza(st, alese):
    st["stiri_trimise"] = (st.get("stiri_trimise", []) + [x["id"] for x in alese])[-800:]


def bloc_pret(rapid, ids):
    out = []
    for iid in ids:
        df, i = rapid.get(iid), INSTR[iid]
        if df is None or len(df) < 2:
            out.append(f"• {i['nume']}: date indisponibile"); continue
        a, b = float(df["Close"].iloc[-2]), float(df["Close"].iloc[-1])
        out.append(f"• {i['nume']}: {fmt(b, i['zec'])}{i.get('suf', '')} ({pct((b / a - 1) * 100)})")
    return out


AVERT = ("Semnale tehnice automate, nu recomandări personalizate. Doar pe DEMO, regula swing 3–5 zile. "
         "În xStation aplică distanțele SL/TP pe prețul XTB și calculează volumul din fișa de ordin.")


def mesaj_dimineata(st, rapid, arhiva, semnale, surse, cal, acum, acum_utc):
    azi = acum.date()
    l = ["PREȚURI (față de închiderea anterioară):"] + bloc_pret(rapid, C.PRINCIPALE)
    evs = [e for e in (cal or []) if e["ora"].date() == azi]
    l += ["", "CALENDAR AZI (ora României):"]
    l += ["Calendar indisponibil."] if cal is None else ([linie_ev(e) for e in evs] or ["Nicio știre economică importantă."])
    high = [e for e in evs if e["impact"] == "High"]
    if high:
        l += ["", "Fără intrări noi: " + ", ".join(dict.fromkeys(
            f"{(e['ora'] - timedelta(minutes=30)):%H:%M}–{(e['ora'] + timedelta(minutes=15)):%H:%M} ({e['moneda']})" for e in high))]
    trimite(f"Piețele azi – {acum:%d.%m.%Y}", "\n".join(l), 4 if high else 3, ["sunrise"], butoane([]))

    alese = alege_stiri(arhiva, st, 16, 8, acum_utc)
    l = [f"{k + 1}. {x['t']} ({x['s']})" for k, x in enumerate(alese)] or ["Nicio știre importantă nouă."]
    l += ["", f"Surse: {sum(s['ok'] for s in surse)} din {len(surse)} funcționează"]
    trimite("Știri importante (ultimele 16 ore)", "\n".join(l), 3, ["newspaper"], butoane(alese))
    marcheaza(st, alese)

    if semnale:
        trimite("Semnale 3–4 zile (swing)", text_semnale(semnale), 3, ["chart_with_upwards_trend"], butoane([]))


def text_semnale(semnale):
    cump = [s for s in semnale if s["status"] == "Cumpărare"]
    vanz = [s for s in semnale if s["status"] == "Vânzare"]
    ast = [s for s in semnale if s["status"] == "Așteaptă"]
    l = [f"Cumpărare {len(cump)} · Vânzare {len(vanz)} · Așteaptă {len(ast)}", ""]
    noi = [s for s in cump + vanz if s["din"] and s["din"]["nou"]]
    l.append("SEMNALE NOI (ultimele 3 ședințe):")
    l += [f"• {s['nume']}: {s['status'].lower()}, scor {s['final']:+d} (tehnic {s['tehnic']:+d}, știri {s['stiri']['scor']:+d})"
          for s in sorted(noi, key=lambda x: -abs(x["final"]))] or ["Niciunul."]
    demo = [s for s in noi if abs(s["final"]) >= SCOR_DEMO and s["sl"] is not None]
    if demo:
        l += ["", f"PENTRU DEMO (swing 3–5 zile, scor ≥ {SCOR_DEMO}):"]
        for s in demo:
            z, suf = s["zec"], s["suf"]
            l.append(f"{'🟢' if s['stare'] == 1 else '🔴'} {s['nume']} – {s['status']} · preț {fmt(s['pret'], z)}{suf}")
            l.append(f"   SL {fmt(s['sl'], z)} (distanță {fmt(abs(s['pret'] - s['sl']), z)}) · "
                     f"TP {fmt(s['tp'], z)} (distanță {fmt(abs(s['tp'] - s['pret']), z)})")
    if ast:
        l += ["", "AȘTEAPTĂ (știrile contrazic semnalul): " + ", ".join(s["nume"] for s in ast)]
    l += ["", AVERT]
    return "\n".join(l)


def mesaj_ora(st, rapid, orar, arhiva, semnale, schimbari, cal, acum, acum_utc):
    misc = []
    for i in C.INSTRUMENTE:
        df = orar.get(i["id"])
        if df is None or len(df) < 2:
            continue
        a, b = float(df["Close"].iloc[-2]), float(df["Close"].iloc[-1])
        ch = (b / a - 1) * 100 if a else 0
        if abs(ch) >= C.PRAG_1H[i["clasa"]]:
            misc.append((abs(ch), f"• {i['nume']}: {pct(ch)} în ultima oră, acum {fmt(b, i['zec'])}{i.get('suf', '')}"))
    misc = [m for _, m in sorted(misc, reverse=True)[:6]]
    alese = alege_stiri(arhiva, st, 3, 4, acum_utc)
    urm = [e for e in (cal or []) if acum <= e["ora"] <= acum + timedelta(hours=2)]
    curand = any(e["impact"] == "High" and e["ora"] <= acum + timedelta(minutes=60) for e in urm)
    ora = acum.strftime("%H:%M")
    if not (misc or alese or urm or schimbari):
        viitor = [e for e in (cal or []) if e["ora"] > acum]
        urmeaza = linie_ev(viitor[0], viitor[0]["ora"].date() != acum.date()) if viitor else "nimic major"
        trimite(f"Actualizare {ora}", f"Piață liniștită, nimic important în ultima oră. Urmează: {urmeaza}", 2, ["zzz"])
        return
    l = []
    if schimbari:
        l += ["SCHIMBĂRI DE SEMNAL:"] + schimbari + [""]
    if misc:
        l += ["MIȘCĂRI ÎN ULTIMA ORĂ:"] + misc + [""]
    if alese:
        l += ["ȘTIRI NOI:"] + [f"{k + 1}. {x['t']} ({x['s']})" for k, x in enumerate(alese)] + [""]
    l += ["URMEAZĂ ÎN 2 ORE:"] + ([linie_ev(e) for e in urm] or ["Nimic important."])
    if curand:
        l += ["", "⚠️ Știre cu impact mare în mai puțin de o oră: fără intrări noi cu 30 min înainte."]
    cap = alese[0]["t"] if alese else (misc[0][2:] if misc else (schimbari[0] if schimbari else "calendar"))
    trimite(f"Actualizare {ora} – {cap[:80]}", "\n".join(l), 4 if curand or schimbari else 3, ["bell"], butoane(alese))
    marcheaza(st, alese)


def mesaj_seara(st, rapid, arhiva, semnale, cal, acum, acum_utc):
    azi = acum.date()
    l = ["PIEȚELE AZI:"] + bloc_pret(rapid, C.PRINCIPALE)
    inceput = datetime.combine(azi, datetime.min.time(), TZ).astimezone(timezone.utc).isoformat()
    top = sorted([x for x in arhiva if x["d"] >= inceput], key=lambda x: (-x["imp"], x["d"]))[:3]
    l += ["", "CELE MAI IMPORTANTE ȘTIRI ALE ZILEI:"] + ([f"{k + 1}. {x['t']} ({x['s']})" for k, x in enumerate(top)] or ["Nimic deosebit."])
    maine = azi + timedelta(days=1)
    while maine.weekday() >= 5:
        maine += timedelta(days=1)
    evs = [e for e in (cal or []) if e["ora"].date() == maine]
    l += ["", f"MÂINE ({ZILE_RO[maine.weekday()]}):"]
    l += ["Calendar indisponibil."] if cal is None else ([linie_ev(e) for e in evs] or ["Nimic important în calendar."])
    l += ["", "Pozițiile INTRADAY de pe demo se închid până la 22:45. Pozițiile swing rămân cu SL și TP."]
    trimite(f"Închiderea zilei – {acum:%d.%m}", "\n".join(l), 3, ["crescent_moon"], butoane([]))


def scurt(motiv: str) -> str:
    m = motiv.split(":")[0].replace("Tendință de ", "tendință de ").replace("Tendință mixtă", "tendință mixtă")
    if motiv.startswith("Ultima ieșire"):
        return "ieșire în sus din interval" if "în sus" in motiv else "ieșire în jos din interval"
    if motiv.startswith("MACD"):
        return "MACD în sus" if "în sus" in motiv else "MACD în jos"
    if motiv.startswith("RSI"):
        return motiv.split(":")[0]
    return m


def alerte_semnale(st, pachete, cal, acum):
    """Notificări separate pentru semnalele noi puternice, cu SL și TP."""
    cfg = C.ALERTE
    trimise = set(st.get("alerte_trimise", []))
    candidati = []
    for tf in cfg["intervale"]:
        for x in pachete.get(tf, {}).get("instrumente", []):
            if not (x.get("din") and x["din"]["nou"] and x.get("status") in ("Cumpărare", "Vânzare")
                    and abs(x.get("final", 0)) >= cfg["scor"] and x.get("sl") is not None):
                continue
            cheie = f"{tf}|{x['id']}|{x['din']['data']}"
            if cheie not in trimise:
                candidati.append((tf, x, cheie))
    if "alerte_init" not in st:          # prima rulare: nu trimitem tot ce există deja
        st["alerte_init"] = acum.isoformat(timespec="minutes")
        st["alerte_trimise"] = sorted(trimise | {c for _, _, c in candidati})[-1500:]
        return 0
    intraday_ok = acum.strftime("%H:%M") <= cfg["ultima_intrare_intraday"]
    candidati = [c for c in candidati if TF[c[0]]["demo"] != "intraday" or intraday_ok]
    candidati.sort(key=lambda c: -abs(c[1]["final"]))
    for tf, x, cheie in candidati[:cfg["max_pe_rulare"]]:
        p, z, suf = TF[tf], x["zec"], x["suf"]
        cump = x["status"] == "Cumpărare"
        d_sl, d_tp = abs(x["pret"] - x["sl"]), abs(x["tp"] - x["pret"])
        cand_ = x["din"]["data"]
        if "T" in cand_:
            cand_ = datetime.fromisoformat(cand_.replace("Z", "+00:00")).astimezone(TZ).strftime("%d.%m, %H:%M")
        else:
            cand_ = zi_ro(date.fromisoformat(cand_))
        l = [f"Scor {x['final']:+d} (tehnic {x['tehnic']:+d}, știri {x['stiri']['scor']:+d}) · semnal din {cand_}",
             f"Preț de referință: {fmt(x['pret'], z)}{suf}",
             f"🛑 SL: {fmt(x['sl'], z)}{suf}  ({'−' if cump else '+'}{fmt(d_sl, z)})",
             f"🎯 TP: {fmt(x['tp'], z)}{suf}  ({'+' if cump else '−'}{fmt(d_tp, z)})",
             "Raport risc / câștig: 1 : 2",
             ("Orizont: intraday, închizi până la 22:45." if p["demo"] == "intraday"
              else "Orizont: swing 3–5 zile (regula swing de pe demo)." if tf == "swing"
              else "Orizont: câteva săptămâni (interval zilnic)."),
             "De ce: " + "; ".join(scurt(m) for m in x["motive"][:3])]
        if x.get("text_stiri") and x["stiri"]["scor"]:
            l.append(x["text_stiri"])
        urm = [e for e in (cal or []) if e["impact"] == "High" and acum - timedelta(minutes=15) <= e["ora"] <= acum + timedelta(hours=2)]
        if urm:
            e = urm[0]
            l.append(f"⚠️ Știre importantă la {e['ora']:%H:%M} ({e['moneda']}, {e['titlu']}): "
                     "fără intrare cu 30 min înainte și 15 min după.")
        l.append("Nivelurile sunt de la Yahoo: în xStation aplică DISTANȚELE pe prețul XTB. Volumul din fișa de "
                 "ordin, risc maxim 1% din fonduri libere. Doar pe DEMO; semnal automat, nu recomandare personalizată.")
        trimite(f"{'🟢' if cump else '🔴'} Semnal puternic: {x['nume']} – {x['status'].upper()} ({p['nume']})",
                "\n".join(l), 5 if abs(x["final"]) >= 90 else 4, ["rotating_light"], butoane([]))
        trimise.add(cheie)
    st["alerte_trimise"] = sorted(trimise)[-1500:]
    return min(len(candidati), cfg["max_pe_rulare"])


def mod_rulare(acum, st):
    if FORCE_MODE in ("dimineata", "ora", "seara"):
        return FORCE_MODE
    if acum.weekday() >= 5 or not (ORA_START <= acum.hour <= ORA_STOP):
        return None
    azi = acum.date().isoformat()
    if acum.hour >= ORA_STOP:
        return "seara" if st.get("ultima_seara") != azi else None
    if st.get("ultima_dimineata") != azi and acum.hour < 12:
        return "dimineata"
    # rulările la 30 de minute actualizează doar aplicația; notificarea orară pleacă o dată pe oră
    return "ora" if st.get("ultima_ora") != acum.strftime("%Y-%m-%d %H") else None


def cale_tf(tf):
    return os.path.join(DATA_DIR, f"semnale_{tf}.json")


def ruleaza():
    acum = acum_local()
    acum_utc = acum.astimezone(timezone.utc)
    azi = acum.date()
    st = citeste_json(STATE_FILE, {})
    mod = mod_rulare(acum, st)
    log(f"{acum:%Y-%m-%d %H:%M} – mod notificări: {mod or 'fără notificări'}")

    # 1. știri
    brute, surse = citeste_surse()
    arhiva = citeste_json(os.path.join(DATA_DIR, "stiri.json"), {}).get("stiri", [])
    arhiva, noi = actualizeaza_arhiva(arhiva, brute, acum_utc)
    adj = ajustare_stiri(arhiva, acum_utc)
    log(f"Știri noi: {len(noi)}, în arhivă: {len(arhiva)}")

    # 2. semnale pe toate intervalele
    pachete = {tf: citeste_json(cale_tf(tf), {}) for tf in TF}
    status_vechi = {tf: {x["id"]: x.get("status") for x in pk.get("instrumente", [])} for tf, pk in pachete.items()}
    if FORCE_REFRESH or any(pachete[t].get("generat_zi") != azi.isoformat() or not pachete[t].get("instrumente")
                            for t in ("zi", "swing")):
        lung = preturi("10y", "1d", st)
        for tf in ("swing", "zi"):
            lista = [a for iid, df in lung.items() if df is not None and (a := analizeaza(iid, df, tf, acum_utc))]
            if lista:
                pachete[tf] = pachet(tf, lista, azi.isoformat())
            log(f"Semnale {tf}: {len(lista)} instrumente")
    h1 = preturi("1y", "60m", st)
    m30 = preturi("60d", "30m", st)
    for tf, sursa in (("h1", h1), ("m30", m30)):
        lista = [a for iid, df in sursa.items() if df is not None and (a := analizeaza(iid, df, tf, acum_utc))]
        if lista:
            pachete[tf] = pachet(tf, lista, azi.isoformat())
        log(f"Semnale {tf}: {len(lista)} instrumente")
    for pk in pachete.values():
        aplica_stiri(pk.get("instrumente", []), adj)

    schimbari = [f"• {x['nume']} (3–4 zile): {status_vechi['swing'][x['id']]} → {x['status']}"
                 for x in pachete["swing"].get("instrumente", [])
                 if status_vechi["swing"].get(x["id"]) and status_vechi["swing"][x["id"]] != x["status"]]
    # 3. prețuri rapide pentru banda de sus
    rapid = preturi("1mo", "1d", st)
    banda = []
    for i in C.INSTRUMENTE:
        df = rapid.get(i["id"])
        if df is None or len(df) < 2:
            continue
        a, b = float(df["Close"].iloc[-2]), float(df["Close"].iloc[-1])
        banda.append(dict(id=i["id"], nume=i["nume"], ticker=i["ticker"], zec=i["zec"], suf=i.get("suf", ""),
                          pret=r(b, 6), data=df.index[-1].date().isoformat(), ch=r((b / a - 1) * 100, 2)))
        for tf in ("zi", "swing"):
            for x in pachete[tf].get("instrumente", []):
                if x["id"] == i["id"]:
                    x["pret_acum"], x["data_acum"] = r(b, 6), df.index[-1].date().isoformat()

    cal = citeste_calendar()
    calendar = [dict(ora=e["ora"].isoformat(), moneda=e["moneda"], titlu=e["titlu"], impact=e["impact"],
                     prognoza=e["prognoza"], anterior=e["anterior"]) for e in (cal or []) if e["ora"].date() >= azi]

    # 4. datele pentru aplicație
    verificat = acum.isoformat(timespec="minutes")
    scrie_json(os.path.join(DATA_DIR, "stiri.json"), dict(stiri=arhiva))
    for tf, pk in pachete.items():
        if pk.get("instrumente"):
            pk["verificat"] = verificat
            scrie_json(cale_tf(tf), pk)
    scrie_json(os.path.join(DATA_DIR, "piata.json"), dict(verificat=verificat, surse=surse, banda=banda,
                                                           calendar=calendar[:40],
                                                           intervale=[dict(tf=t, nume=TF[t]["nume"]) for t in TF]))

    # 5. notificări
    swing = pachete["swing"].get("instrumente", [])
    if mod == "dimineata":
        mesaj_dimineata(st, rapid, arhiva, swing, surse, cal, acum, acum_utc)
        st["ultima_dimineata"] = azi.isoformat()
    elif mod == "seara":
        mesaj_seara(st, rapid, arhiva, swing, cal, acum, acum_utc)
        st["ultima_seara"] = azi.isoformat()
    elif mod == "ora":
        mesaj_ora(st, rapid, h1, arhiva, swing, schimbari, cal, acum, acum_utc)
    if FORCE_MODE or (acum.weekday() < 5 and ORA_START <= acum.hour < ORA_STOP):
        n = alerte_semnale(st, pachete, cal, acum)
        log(f"Alerte de semnal trimise: {n}")
    if mod:
        st["ultima_ora"] = acum.strftime("%Y-%m-%d %H")
    st["ultima_rulare"] = verificat
    scrie_json(STATE_FILE, st, compact=False)
    return 0


if __name__ == "__main__":
    sys.exit(ruleaza())

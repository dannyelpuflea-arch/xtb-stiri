"""Setările aplicației: instrumente, surse de știri, categorii, cuvinte cheie.

Poți adăuga sau scoate instrumente și surse direct aici.
"""

# ------------------------------------------------------------------ instrumente
# id: identificator scurt; nume: cum apare în aplicație; yahoo: simboluri încercate în ordine;
# stooq: simbol de rezervă (stooq.com) dacă Yahoo nu are date; grup; zec: zecimale afișate;
# clasa: pentru pragul de „mișcare notabilă” într-o oră; ticker: apare în banda de sus;
# cuvinte: cuvinte din titlurile știrilor care se leagă de instrument (litere mici).
INSTRUMENTE = [
    # --- bandă de sus + semnale
    dict(id="BRENT", nume="Brent", yahoo=["BZ=F"], grup="Mărfuri", zec=2, clasa="marfa", ticker=True, suf=" $",
         cuvinte=["brent", "oil", "crude", "opec", "petrol", "țiței", "titei"]),
    dict(id="WTI", nume="WTI", yahoo=["CL=F"], grup="Mărfuri", zec=2, clasa="marfa", ticker=True, suf=" $",
         cuvinte=["wti", "oil", "crude", "opec", "petrol", "țiței", "titei", "shale"]),
    dict(id="BET", nume="BET", yahoo=["^BETI", "BET.RO", "^BET"], stooq="^bet", grup="România", zec=2,
         clasa="indice", ticker=True, suf="",
         cuvinte=["bvb", "bursa de la bucurești", "bursa de la bucuresti", "indicele bet", "bursa românească",
                  "bursa romaneasca"]),
    dict(id="EURRON", nume="EUR/RON", yahoo=["EURRON=X"], grup="Valute", zec=4, clasa="forex_ron", ticker=True,
         suf=" lei", cuvinte=["leu", "leul", "leului", "eur/ron", "bnr", "cursul", "curs valutar", "romanian leu"]),
    dict(id="USDRON", nume="USD/RON", yahoo=["RON=X", "USDRON=X"], grup="Valute", zec=4, clasa="forex_ron",
         ticker=True, suf=" lei", cuvinte=["leu", "leul", "leului", "usd/ron", "bnr", "cursul", "curs valutar"]),
    dict(id="SPX", nume="S&P 500", yahoo=["^GSPC"], grup="Indici", zec=2, clasa="indice", ticker=True, suf="",
         cuvinte=["s&p 500", "s&p", "wall street", "us stocks", "u.s. stocks", "stock market"]),
    dict(id="NDX", nume="Nasdaq", yahoo=["^NDX"], grup="Indici", zec=2, clasa="indice", ticker=True, suf="",
         cuvinte=["nasdaq", "tech stocks", "wall street"]),
    dict(id="DAX", nume="DAX (DE40)", yahoo=["^GDAXI"], grup="Indici", zec=2, clasa="indice", ticker=True, suf="",
         cuvinte=["dax", "german stocks", "european stocks", "stoxx", "germany", "germania"]),
    dict(id="GOLD", nume="Aur", yahoo=["GC=F"], grup="Mărfuri", zec=2, clasa="marfa", ticker=True, suf=" $",
         cuvinte=["gold", "aur", "bullion", "precious metal"]),
    dict(id="EURUSD", nume="EUR/USD", yahoo=["EURUSD=X"], grup="Valute", zec=5, clasa="forex", ticker=True, suf="",
         cuvinte=["eur/usd", "euro", "ecb", "bce", "lagarde"]),
    dict(id="USDJPY", nume="USD/JPY", yahoo=["JPY=X"], grup="Valute", zec=3, clasa="forex", ticker=True, suf="",
         cuvinte=["usd/jpy", "yen", "bank of japan", "boj", "japan"]),
    dict(id="DXY", nume="Indicele dolarului", yahoo=["DX-Y.NYB"], grup="Valute", zec=2, clasa="forex", ticker=False,
         suf="", cuvinte=["dollar", "greenback", "dolarul"]),
    # --- indici și mărfuri
    dict(id="DJI", nume="Dow Jones", yahoo=["^DJI"], grup="Indici", zec=2, clasa="indice", ticker=False, suf="",
         cuvinte=["dow", "wall street"]),
    dict(id="SILVER", nume="Argint", yahoo=["SI=F"], grup="Mărfuri", zec=3, clasa="marfa", ticker=False, suf=" $",
         cuvinte=["silver", "argint"]),
    dict(id="NATGAS", nume="Gaze naturale", yahoo=["NG=F"], grup="Mărfuri", zec=3, clasa="marfa", ticker=False,
         suf=" $", cuvinte=["natural gas", "lng", "gaze naturale", "gas prices"]),
    # --- valute
    dict(id="GBPUSD", nume="GBP/USD", yahoo=["GBPUSD=X"], grup="Valute", zec=5, clasa="forex", ticker=False, suf="",
         cuvinte=["gbp/usd", "sterling", "pound", "bank of england", "boe"]),
    dict(id="USDCHF", nume="USD/CHF", yahoo=["CHF=X"], grup="Valute", zec=5, clasa="forex", ticker=False, suf="",
         cuvinte=["usd/chf", "swiss franc", "snb"]),
    dict(id="AUDUSD", nume="AUD/USD", yahoo=["AUDUSD=X"], grup="Valute", zec=5, clasa="forex", ticker=False, suf="",
         cuvinte=["aud/usd", "australian dollar", "rba"]),
    dict(id="USDCAD", nume="USD/CAD", yahoo=["CAD=X"], grup="Valute", zec=5, clasa="forex", ticker=False, suf="",
         cuvinte=["usd/cad", "canadian dollar", "loonie", "bank of canada"]),
    dict(id="EURGBP", nume="EUR/GBP", yahoo=["EURGBP=X"], grup="Valute", zec=5, clasa="forex", ticker=False, suf="",
         cuvinte=["eur/gbp"]),
    # --- acțiuni SUA
    dict(id="TSLA", nume="Tesla", yahoo=["TSLA"], grup="Acțiuni SUA", zec=2, clasa="actiune", ticker=False, suf=" $",
         cuvinte=["tesla", "musk"]),
    dict(id="META", nume="Meta", yahoo=["META"], grup="Acțiuni SUA", zec=2, clasa="actiune", ticker=False, suf=" $",
         cuvinte=["meta", "meta platforms", "meta's", "facebook", "instagram", "zuckerberg", "whatsapp"]),
    dict(id="AMZN", nume="Amazon", yahoo=["AMZN"], grup="Acțiuni SUA", zec=2, clasa="actiune", ticker=False, suf=" $",
         cuvinte=["amazon", "aws", "bezos", "jassy"]),
    dict(id="AMD", nume="AMD", yahoo=["AMD"], grup="Acțiuni SUA", zec=2, clasa="actiune", ticker=False, suf=" $",
         cuvinte=["amd", "lisa su"]),
    dict(id="PLTR", nume="Palantir", yahoo=["PLTR"], grup="Acțiuni SUA", zec=2, clasa="actiune", ticker=False,
         suf=" $", cuvinte=["palantir"]),
    dict(id="LMT", nume="Lockheed Martin", yahoo=["LMT"], grup="Acțiuni SUA", zec=2, clasa="actiune", ticker=False,
         suf=" $", cuvinte=["lockheed", "f-35", "defense stocks"]),
    dict(id="NVDA", nume="Nvidia", yahoo=["NVDA"], grup="Acțiuni SUA", zec=2, clasa="actiune", ticker=False, suf=" $",
         cuvinte=["nvidia", "jensen huang", "blackwell"]),
    dict(id="MU", nume="Micron", yahoo=["MU"], grup="Acțiuni SUA", zec=2, clasa="actiune", ticker=False, suf=" $",
         cuvinte=["micron", "memory chip", "hbm"]),
    dict(id="GOOGL", nume="Alphabet", yahoo=["GOOGL"], grup="Acțiuni SUA", zec=2, clasa="actiune", ticker=False,
         suf=" $", cuvinte=["alphabet", "google", "gemini", "youtube", "waymo"]),
    dict(id="MSFT", nume="Microsoft", yahoo=["MSFT"], grup="Acțiuni SUA", zec=2, clasa="actiune", ticker=False,
         suf=" $", cuvinte=["microsoft", "azure", "nadella", "copilot"]),
    dict(id="AAPL", nume="Apple", yahoo=["AAPL"], grup="Acțiuni SUA", zec=2, clasa="actiune", ticker=False, suf=" $",
         cuvinte=["apple", "iphone", "tim cook"]),
    dict(id="INTC", nume="Intel", yahoo=["INTC"], grup="Acțiuni SUA", zec=2, clasa="actiune", ticker=False, suf=" $",
         cuvinte=["intel"]),
    dict(id="ABNB", nume="Airbnb", yahoo=["ABNB"], grup="Acțiuni SUA", zec=2, clasa="actiune", ticker=False, suf=" $",
         cuvinte=["airbnb"]),
    dict(id="PLAB", nume="Photronics", yahoo=["PLAB"], grup="Urmărite", zec=2, clasa="actiune", ticker=False,
         suf=" $", cuvinte=["photronics"]),
    dict(id="NVTS", nume="Navitas", yahoo=["NVTS"], grup="Urmărite", zec=2, clasa="actiune", ticker=False,
         suf=" $", cuvinte=["navitas"]),
    dict(id="MSCIW", nume="MSCI World (ETF)", yahoo=["EUNL.DE", "IWDA.AS"], grup="Urmărite", zec=2,
         clasa="etf", ticker=False, suf=" €", cuvinte=["msci world", "global stocks"]),
    # --- acțiuni România (BVB)
    dict(id="SNP", nume="OMV Petrom", yahoo=["SNP.RO"], stooq="snp.ro", grup="România", zec=3, clasa="actiune",
         ticker=False, suf=" lei", cuvinte=["petrom", "omv"]),
    dict(id="H2O", nume="Hidroelectrica", yahoo=["H2O.RO"], stooq="h2o.ro", grup="România", zec=2, clasa="actiune",
         ticker=False, suf=" lei", cuvinte=["hidroelectrica"]),
    dict(id="SNG", nume="Romgaz", yahoo=["SNG.RO"], stooq="sng.ro", grup="România", zec=2, clasa="actiune",
         ticker=False, suf=" lei", cuvinte=["romgaz", "neptun deep"]),
    dict(id="TLV", nume="Banca Transilvania", yahoo=["TLV.RO"], stooq="tlv.ro", grup="România", zec=2,
         clasa="actiune", ticker=False, suf=" lei", cuvinte=["banca transilvania"]),
    dict(id="SNN", nume="Nuclearelectrica", yahoo=["SNN.RO"], stooq="snn.ro", grup="România", zec=2,
         clasa="actiune", ticker=False, suf=" lei", cuvinte=["nuclearelectrica", "cernavodă", "cernavoda"]),
    dict(id="BRD", nume="BRD", yahoo=["BRD.RO"], stooq="brd.ro", grup="România", zec=2, clasa="actiune",
         ticker=False, suf=" lei", cuvinte=["brd"]),
    dict(id="TGN", nume="Transgaz", yahoo=["TGN.RO"], stooq="tgn.ro", grup="România", zec=1, clasa="actiune",
         ticker=False, suf=" lei", cuvinte=["transgaz"]),
]

# instrumentele din rezumatele de pe telefon
PRINCIPALE = ["DAX", "SPX", "NDX", "GOLD", "BRENT", "EURUSD", "USDJPY", "EURRON", "BET"]
PRAG_1H = {"indice": 0.4, "marfa": 0.8, "forex": 0.25, "forex_ron": 0.15, "actiune": 1.5, "etf": 1.0}

# ------------------------------------------------------------------ surse de știri (RSS)
# nume, url, limbă, categorii implicite
SURSE = [
    ("investingLive", "https://investinglive.com/feed/", "en", []),
    ("FXStreet", "https://www.fxstreet.com/rss/news", "en", []),
    ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_marketpulse", "en", []),
    ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories", "en", []),
    ("CNBC", "https://www.cnbc.com/id/10000664/device/rss/rss.html", "en", []),
    ("CNBC Tech", "https://www.cnbc.com/id/19854910/device/rss/rss.html", "en", []),
    ("BBC Business", "https://feeds.bbci.co.uk/news/business/rss.xml", "en", []),
    ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml", "en", []),
    ("The Guardian", "https://www.theguardian.com/business/rss", "en", []),
    ("The Guardian", "https://www.theguardian.com/world/rss", "en", []),
    ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml", "en", []),
    ("OilPrice", "https://oilprice.com/rss/main", "en", ["Petrol"]),
    ("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/", "en", ["Companii AI"]),
    ("Ziarul Financiar", "https://www.zf.ro/rss", "ro", ["România"]),
    ("Profit.ro", "https://www.profit.ro/rss", "ro", ["România"]),
    ("Economica.net", "https://www.economica.net/rss", "ro", ["România"]),
    ("HotNews", "https://www.hotnews.ro/rss", "ro", []),
]

# ------------------------------------------------------------------ categorii (filele aplicației)
CATEGORII = {
    "Bursă": ["stock", "stocks", "shares", "s&p", "nasdaq", "dow", "dax", "stoxx", "ftse", "nikkei", "index",
              "earnings", "ipo", "dividend", "wall street", "equities", "bvb", "bursa", "bursă", "acțiuni",
              "actiuni", "indice", "dividend", "rezultate financiare", "listare", "investitori", "investors"],
    "Război": ["war", "attack", "missile", "airstrike", "strike on", "military", "troops", "ukraine", "russia",
               "israel", "gaza", "hezbollah", "iran", "ceasefire", "nato", "drone", "invasion", "conflict",
               "război", "razboi", "atac", "rachet", "armat", "militar", "încetare a focului", "dron",
               "ucraina", "rusia", "israel"],
    "Petrol": ["oil", "crude", "brent", "wti", "opec", "gasoline", "diesel", "refinery", "lng", "natural gas",
               "petrol", "țiței", "titei", "carburant", "benzin", "motorin", "gaze", "rafinări", "rafinari"],
    "Companii AI": [" ai ", "a.i.", "artificial intelligence", "openai", "anthropic", "chatgpt", "claude",
                    "gemini", "nvidia", "microsoft", "alphabet", "google", "meta platforms", "amazon", "apple",
                    "chip", "chips", "semiconductor", "data center", "datacenter", "palantir", "amd", "micron",
                    "inteligență artificială", "inteligenta artificiala", "cipuri"],
    "SUA": ["u.s.", " us ", "united states", "america", "american", "fed", "fomc", "powell", "trump",
            "white house", "congress", "senate", "treasury", "wall street", "washington", "sua", "statele unite",
            "americ"],
    "România": ["românia", "romania", "romanian", "românesc", "românească", "bnr", "leu", "lei", "bucurești",
                "bucuresti", "bvb", "guvernul", "anaf", "petrom", "hidroelectrica", "romgaz", "nuclearelectrica",
                "transgaz"],
}

# ------------------------------------------------------------------ tonul știrii (crește / scade)
TON_POZITIV = ["rise", "rises", "rising", "gain", "gains", "jump", "jumps", "surge", "surges", "soar", "soars",
               "rally", "rallies", "beat", "beats", "upgrade", "upgraded", "record high", "boost", "boosts",
               "strong", "climb", "climbs", "rebound", "rebounds", "higher", "tops", "outperform", "bullish",
               "crește", "creste", "creștere", "crestere", "urcă", "urca", "avans", "câștig", "castig",
               "profit record", "majorare", "record"]
TON_NEGATIV = ["fall", "falls", "falling", "drop", "drops", "plunge", "plunges", "slump", "slumps", "tumble",
               "tumbles", "slide", "slides", "miss", "misses", "downgrade", "downgraded", "cut", "cuts", "loss",
               "losses", "weak", "weaker", "lower", "sink", "sinks", "warns", "warning", "probe", "lawsuit",
               "recall", "decline", "declines", "bearish", "selloff", "sell-off", "crash", "slips",
               "scade", "scădere", "scadere", "pierdere", "pierderi", "coboară", "coboara", "prăbuș", "prabus",
               "declin", "amendă", "amenda", "anchetă", "ancheta", "deprecia"]

# ------------------------------------------------------------------ importanța știrii (pentru notificări)
IMPORTANTA = {
    3: ["fed", "fomc", "powell", "ecb", "bce", "lagarde", "bank of japan", "boj", "bank of england", "boe",
        "rate cut", "rate hike", "interest rate", "intervention", "nonfarm", "payrolls", "jobs report", "cpi",
        "inflation", "pce", "recession", "opec", "tariff", "sanction", "bnr", "dobânz", "dobanz", "inflați",
        "inflati", "deficit", "tva"],
    2: ["gdp", "pmi", "yields", "treasury", "dollar", "euro", "yen", "crude", "oil", "gold", "dax", "s&p 500",
        "nasdaq", "wall street", "earnings", "guidance", "iran", "china", "russia", "ukraine", "war", "nvidia",
        "micron", "alphabet", "google", "amd", "microsoft", "intel", "airbnb", "tesla", "meta", "amazon",
        "palantir", "photronics", "navitas", "anthropic", "bvb", "leu", "petrom", "hidroelectrica", "romgaz",
        "buget", "taxe", "pib"],
    1: ["market", "futures", "forex", "bond", "central bank", "investors", "rally", "record high", "chip",
        "bursa", "piața", "piata", "curs"],
}

# ------------------------------------------------------------------ știri cu sens invers
# La perechile valutare, o știre „yenul crește” înseamnă USD/JPY în jos. Cuvintele de aici
# inversează tonul pentru instrumentul respectiv.
INVERS = {
    "EURRON": ["leu", "leul", "leului", "romanian leu"],
    "USDRON": ["leu", "leul", "leului"],
    "USDJPY": ["yen", "bank of japan", "boj", "japan"],
    "USDCHF": ["swiss franc", "snb"],
    "USDCAD": ["canadian dollar", "loonie", "bank of canada"],
}

# ------------------------------------------------------------------ alerte de semnal puternic
# Notificare separată, cu SL și TP, când apare un semnal nou cu scorul final (tehnic + știri)
# de cel puțin `scor`. Se trimite la prima rulare după apariție (la cel mult 30 de minute).
ALERTE = dict(
    intervale=["swing", "zi", "h1", "m30"],   # scoate de aici intervalele de la care nu vrei alerte
    scor=75,                                   # pragul (0–100)
    max_pe_rulare=5,                           # ca să nu primești zeci de mesaje deodată
    ultima_intrare_intraday="21:30",           # după ora asta nu mai vin alerte H1 / 30M
)

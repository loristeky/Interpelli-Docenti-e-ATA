import flet as ft
import sqlite3
import json
import re
import html
import unicodedata
import asyncio
import ssl
import socket
import os
import time
import threading
from datetime import datetime, date, timedelta
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urljoin, urlparse, quote
import xml.etree.ElementTree as ET


# ----------------------------------------------------------------------------
# Fonti (uffici scolastici provinciali/regionali)
# ----------------------------------------------------------------------------
PAGES_TO_FETCH = 5

ATA_KEYWORDS = [
    "ata", "dsga", "direttore dei servizi generali", "collaboratore scolastico", 
    "collaboratori scolastici", "assistente amministrativo", "assistenti amministrativi",
    "assistente tecnico", "assistenti tecnici", "operatore scolastico", "operatori scolastici",
    "operatore dei servizi agrari", "addetto aziende agrarie", "cuoco", "cuochi",
    "infermiere", "infermieri", "guardarobiere", "guardarobieri"
]

PRIVACY_URL = "https://github.com/loristeky/Interpelli-Docenti-e-ATA/blob/main/privacy-policy.md"

SOURCES = {
    "Abruzzo": [
        ("USP Chieti e Pescara", "https://www.istruzionechietipescara.it/category/interpelli-provinciali/feed/", 1),
        ("USP Teramo", "https://www.csateramo.it/wpusp/interpelli", 1),
        ("USP L'Aquila", "https://lnx.csalaquila.it/wp/category/interpelli/feed/", 1)
    ],
    "Basilicata": [
        ("USP Matera", "https://www.istruzionematera.it/category/interpelli/feed/", 1)
    ],
    "Calabria": [
        ("USP Reggio Calabria", "https://www.istruzioneatprc.it/category/recl/int/feed/", 1),
        ("USP Catanzaro", "https://www.istruzione.calabria.it/catanzaro/category/nca/feed/", 1),
        ("USP Cosenza", "https://www.istruzione.calabria.it/cosenza/category/interdoc/feed/", 1)
    ],
    "Campania": [
        ("USP Caserta", "https://www.uat-caserta.it/category/segnalazioni-dalle-scuole/feed/", 1),
        ("USP Salerno", "https://www.mim.gov.it/web/miur-usr-campania/uat-salerno", 1),
        ("USP Napoli", "https://www.uat-napoli.it/tag/interpelli-personale-docente/feed/", 1)
    ],
    "Emilia-Romagna": [
        ("USP Bologna", "https://bo.istruzioneer.gov.it/tag/interpello/", 1),
        ("USP Ferrara", "https://fe.istruzioneer.gov.it/category/interpelli_docenti/", 1),
        ("USP Modena", "https://mo.istruzioneer.gov.it/category/interpelli-personale-docente-2026-27/", 1),
        ("USP Parma", "https://pr.istruzioneer.gov.it/interpelli-docenti/", 1),
        ("USP Reggio Emilia", "https://re.istruzioneer.gov.it/category/docenti/feed/", 1),
        ("USP Forlì Cesena", "https://fc.istruzioneer.gov.it/category/interpelli-a-s-2026-27/", 1),
        ("USP Piacenza", "https://pc.istruzioneer.gov.it/interpelli/", 1),
        ("USP Ravenna", "https://ra.istruzioneer.gov.it/conferimento-supplenze-per-esaurimento-graduatorie-di-istituto/", 1),
        ("USP Rimini", "https://rn.istruzioneer.gov.it/category/personale-docente/interpelli-docenti-2026-2027/", 1)
    ],
    "Lazio": [
        ("USP Frosinone", "https://www.uspistruzione.fr.it/wp2/tag/interpello-nazionale/", 1),
        ("USP Latina", "https://www.csalatina.it/interpelli/", 1),
        ("USP Roma", "https://www.atpromaistruzione.it/atp/category/reclutamento/interpelli-personale-docente/feed/", 1),
        ("USP Viterbo", "http://www.provveditoratostudiviterbo.it/DOCENTI/interpelli/INTERPELLIDOC.htm", 1)
    ],
    "Liguria": [
        ("USP Genova", "https://servizi.istruzioneliguria.gov.it/provincia.php?p=GE", 1),
        ("USP La Spezia", "https://servizi.istruzioneliguria.gov.it/provincia.php?p=SP", 1),
        ("USP Imperia", "https://servizi.istruzioneliguria.gov.it/provincia.php?p=IM", 1),
        ("USP Savona", "https://servizi.istruzioneliguria.gov.it/provincia.php?p=SV", 1)
    ],
    "Lombardia": [
        ("USP Milano", "https://www.mim.gov.it/web/milano/interpelli-ricerca-supplenti", 1),
        ("USP Brescia", "https://www.mim.gov.it/web/brescia/interpelli-ricerca-supplenti/", 1),
        ("USP Bergamo", "https://www.mim.gov.it/web/bergamo/interpelli-ricerca-supplenti/", 1),
        ("USP Como", "https://www.mim.gov.it/web/como/interpelli-ricerca-supplenti/", 1),
        ("USP Cremona", "https://www.mim.gov.it/web/cremona/interpelli-ricerca-supplenti", 1),
        ("USP Lecco", "https://www.mim.gov.it/web/lecco/interpelli-ricerca-supplenti", 1),
        ("USP Lodi", "https://www.mim.gov.it/web/lodi/interpelli-ricerca-supplenti", 1),
        ("USP Mantova", "https://www.mim.gov.it/web/mantova/interpelli-ricerca-supplenti", 1),
        ("USP Monza brianza", "https://www.mim.gov.it/web/monza-brianza/interpelli-ricerca-supplenti", 1),
        ("USP Pavia", "https://www.mim.gov.it/web/pavia/interpelli-ricerca-supplenti", 1),
        ("USP Sondrio", "https://www.mim.gov.it/web/sondrio/interpelli-ricerca-supplenti", 1),
        ("USP Varese", "https://www.mim.gov.it/web/varese/interpelli-ricerca-supplenti", 1)
    ],
    "Marche": [
        ("USP Ancona", "https://www.istruzione-ancona.it/category/docenti/feed/", 1),
        ("USP Pesaro Urbino", "http://www.usppesarourbino.it/category/interpelli/feed/", 1)
    ],
    "Molise": [
        ("USP Campobasso", "https://www.mim.gov.it/web/campobasso/interpelli", 1)
    ],
    "Piemonte": [
        ("USP Torino", "https://www.istruzionepiemonte.it/torino/interpelli-supplenze/", PAGES_TO_FETCH),
        ("USP Cuneo", "https://www.istruzionepiemonte.it/cuneo/interpelli-supplenze-personale-docente/", 1),
        ("USP Novara", "https://www.istruzionepiemonte.it/novara/interpelli-supplenze/", 1)
    ],
    "Puglia": [
        ("USP Bari", "https://www.uspbari.it/usp/category/interpelli-della-provincia-di-bari", 1),
        ("USP Foggia", "https://www.ustfoggia.it/feed/", 1),
        ("USP Lecce", "https://www.usplecce.it/category/interpelli/feed/", 1),
        ("USP Taranto", "https://www.usptaranto.it/category/in-evidenza/", 1)
    ],
    "Sardegna": [
        ("USP Sassari", "https://www.uspss.it/wordpress/nomine-a-t-d-usp-nazionali", 1)
    ],
    "Sicilia": [
        ("USP Agrigento", "https://ag.usr.sicilia.it/category/personale-scuola/personale-docente/interpelli/", 1),
        ("USP Caltanissetta-Enna", "https://cl-en.usr.sicilia.it/category/personale-scuola/personale-docente/", 1),
        ("USP Catania", "https://ct.usr.sicilia.it/category/interpelli/feed/", 1),
        ("USP Palermo", "https://pa.usr.sicilia.it/page/1/?s=interpell", 1),
        ("USP Siracusa", "https://sr.usr.sicilia.it/tag/interpelli/", 1),
        ("USP Trapani", "https://tp.usr.sicilia.it/personale-scuola/interpelli/", 1),
        ("USP Messina", "https://me.usr.sicilia.it/personale-scuola/interpelli/", 1)
    ],
    "Toscana": [
        ("USP Firenze", "https://www.ust.fi.it/?s=interpell&submit=", 1),
        ("USP Lucca", "https://www.ustlucca.it/feed/", 1),
        ("USP Pisa", "https://www.usp-pi.it/category/interpelli/", 1)
    ],
    "Trentino-Alto Adige": [
        ("USP Trento", "https://www.vivoscuola.it/Lavora-con-noi/Quadri-di-disponibilita", 1)
    ],
    "Umbria": [
        ("USP Perugia", "https://istruzione.umbria.it/interpelli/interpelli-aperti/", 1)
    ],
    "Valle d'Aosta": [
        ("USP Aosta", "https://scuole.vda.it/interpelli", 1)
    ],
    "Veneto": [
        ("USP Padova", "https://padova.istruzioneveneto.gov.it/category/interpelli-personale-docente/", 1),
        ("USP Treviso", "https://treviso.istruzioneveneto.gov.it/tag/interpelli-istituti-scolastici/", 1),
        ("USP Venezia", "https://venezia.istruzioneveneto.gov.it/interpelli-supplenze/", 1),
        ("USP Verona", "https://verona.istruzioneveneto.gov.it/index.php/interpelli-2026-2027/", 1),
        ("USP Rovigo", "https://rovigo.istruzioneveneto.gov.it/category/5-interpelli/docenti-rovigo/", 1)
    ]
}


# ----------------------------------------------------------------------------
# Configurazione
# ----------------------------------------------------------------------------
MAX_WORKERS = 15
PAGE_SIZE = 25          # interpelli mostrati per "blocco"
DB_VERSION = 6          # alzare per forzare il rifacimento della cache
SOON_DAYS = 3           # "in scadenza" = scade entro questi giorni

MESI = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"]

# Palette (il resto dei colori segue il tema chiaro/scuro del sistema)
BRAND_DARK = "#1C248C"
BRAND_LIGHT = "#347CF6"
GOLD = "#FFC83D"
GREEN = "#16A363"


def get_db_path():
    # Su Android la cartella dell'app è di sola lettura: Flet fornisce una
    # cartella dati scrivibile tramite FLET_APP_STORAGE_DATA.
    db_dir = os.getenv("FLET_APP_STORAGE_DATA")
    if not db_dir:
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))
        except Exception:
            base_dir = "."
        db_dir = os.path.join(base_dir, "data")
    os.makedirs(db_dir, exist_ok=True)
    return os.path.join(db_dir, "interpelli_nazionali.db")


DB = get_db_path()


# ----------------------------------------------------------------------------
# Database
# ----------------------------------------------------------------------------
def db_connect():
    conn = sqlite3.connect(DB, timeout=30)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
    except sqlite3.Error:
        pass
    return conn


def init_db():
    conn = db_connect()
    c = conn.cursor()
    # La tabella è solo una cache degli avvisi online: se cambia lo schema o la
    # logica di classificazione basta ricrearla e riscaricare.
    version = c.execute("PRAGMA user_version").fetchone()[0]
    if version < DB_VERSION:
        c.execute("DROP TABLE IF EXISTS interpelli")
        c.execute(f"PRAGMA user_version = {DB_VERSION}")
    c.execute("""CREATE TABLE IF NOT EXISTS interpelli (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        url TEXT UNIQUE,
        region TEXT,
        source TEXT,
        target TEXT,
        published TEXT,
        deadline TEXT,
        cdc TEXT,
        post_type TEXT,
        doc_url TEXT,
        email TEXT,
        verified INTEGER DEFAULT 0
    )""")
    c.execute("CREATE TABLE IF NOT EXISTS durate (url TEXT PRIMARY KEY, valore TEXT)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_interpelli_published ON interpelli(published DESC)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_interpelli_region ON interpelli(region)")
    conn.commit()
    conn.close()


def known_urls():
    try:
        conn = db_connect()
        rows = conn.execute("SELECT url FROM interpelli").fetchall()
        conn.close()
        return {r[0] for r in rows}
    except sqlite3.Error:
        return set()


# ----------------------------------------------------------------------------
# Download e analisi delle pagine
# ----------------------------------------------------------------------------
def clean_text(text):
    if not text:
        return ""
    text = re.sub(r'<(script|style|noscript)\b.*?</\1>', ' ', text, flags=re.I | re.S)
    text = re.sub(r'<!--.*?-->', ' ', text, flags=re.S)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', text))).strip()


USER_AGENT = ("Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 "
              "InterpelliScuola/1.1 (+https://github.com/loristeky/Interpelli-Docenti-e-ATA)")
HOST_GAP = 0.0                     # secondi di pausa tra due richieste allo stesso sito (il server lo imposta; sul telefono 0)
_host_locks = {}
_host_last = {}
_host_guard = threading.Lock()
ROBOTS_TOKEN = "InterpelliScuola"
ROBOTS_EXEMPT = ("raw.githubusercontent.com", "github.com", "api.github.com", "ntfy.sh")   # i nostri dati e i servizi propri
ROBOTS_CACHE = {}                 # host -> RobotFileParser, oppure None se robots.txt non è raggiungibile (si procede)
ROBOTS_SKIPPED = set()            # siti saltati perché il loro robots.txt non ammette l'accesso automatico
_robots_lock = threading.Lock()


class RobotsDisallowed(Exception):
    """Il sito chiede (robots.txt) di non essere letto da programmi automatici: non lo leggiamo."""


def robots_allowed(url):
    """Controllo di robots.txt: SPENTO di default (l'app legge tutte le fonti come prima). Si attiva solo con la
    variabile INTERPELLI_ROBOTS=1; allora True se l'indirizzo si può leggere (se robots.txt manca si procede)."""
    if os.environ.get("INTERPELLI_ROBOTS") != "1":
        return True
    try:
        pu = urlparse(url)
        host = pu.netloc.lower()
        if pu.scheme not in ("http", "https") or not host or host.removeprefix("www.") in ROBOTS_EXEMPT or host in ROBOTS_EXEMPT:
            return True
        with _robots_lock:
            known = host in ROBOTS_CACHE
        if not known:
            from urllib.robotparser import RobotFileParser
            rp = RobotFileParser()
            robots = f"{pu.scheme}://{host}/robots.txt"
            try:
                req = Request(robots, headers={"User-Agent": USER_AGENT})
                try:
                    resp = urlopen(req, timeout=6, context=ssl.create_default_context())
                except ssl.SSLError:
                    ctx = ssl.create_default_context()
                    ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
                    resp = urlopen(req, timeout=6, context=ctx)
                with resp:
                    rp.parse(resp.read(300_000).decode("utf-8", "replace").splitlines())
            except HTTPError as ex:
                if ex.code in (401, 403):
                    rp.disallow_all = True                  # regola standard: accesso negato = vietato
                elif ex.code >= 500:
                    rp = None
                else:
                    rp.allow_all = True                     # 404 e simili: nessun divieto
            except Exception:
                rp = None                                   # sito non raggiungibile: non c'è nulla da rispettare
            with _robots_lock:
                ROBOTS_CACHE[host] = rp
        rp = ROBOTS_CACHE.get(host)
        if rp is None:
            return True
        ok = rp.can_fetch(ROBOTS_TOKEN, url)
        if not ok:
            ROBOTS_SKIPPED.add(host)
        return ok
    except Exception:
        return True


def _open(url, context=None):
    if not robots_allowed(url):
        raise RobotsDisallowed(url)
    req = Request(url, headers={"User-Agent": USER_AGENT})
    if HOST_GAP > 0:
        # una richiesta alla volta per sito, con una pausa: così i siti con protezione anti-robot non si allarmano
        host = urlparse(url).netloc.lower()
        with _host_guard:
            lock = _host_locks.setdefault(host, threading.Lock())
        with lock:
            wait = _host_last.get(host, 0) + HOST_GAP - time.time()
            if wait > 0:
                time.sleep(wait)
            try:
                with urlopen(req, timeout=10, context=context) as resp:
                    raw = resp.read(2_000_000)
                    return raw.decode(resp.headers.get_content_charset() or 'utf-8', errors='replace')
            finally:
                _host_last[host] = time.time()
    with urlopen(req, timeout=10, context=context) as resp:
        raw = resp.read(2_000_000)
        return raw.decode(resp.headers.get_content_charset() or 'utf-8', errors='replace')


def fetch_url(url):
    # Prima con verifica del certificato; solo se fallisce (molti siti
    # istituzionali hanno catene incomplete, e su Android manca il bundle CA)
    # si ripiega sulla connessione non verificata.
    try:
        return _open(url, ssl.create_default_context())
    except Exception as ex:
        reason = getattr(ex, "reason", ex)
        if isinstance(reason, socket.gaierror) or "name or service" in str(ex).lower():
            # Nome non risolto: prova con/senza "www."
            alt = re.sub(r"^(https?://)www\.", r"\1", url) if "://www." in url else re.sub(r"^(https?://)", r"\1www.", url)
            if alt != url and not getattr(fetch_url, "_alt", False):
                try:
                    return _open(alt, ssl.create_default_context())
                except Exception:
                    pass
        if isinstance(reason, ssl.SSLError) or "CERTIFICATE" in str(ex).upper():
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            return _open(url, ctx)
        raise


MESI_IT = {
    "gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7,
    "agosto": 8, "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12,
    "gen": 1, "feb": 2, "mar": 3, "apr": 4, "mag": 5, "giu": 6, "lug": 7, "ago": 8,
    "set": 9, "sett": 9, "ott": 10, "nov": 11, "dic": 12,
}
_MESI_RE = "|".join(sorted(MESI_IT, key=len, reverse=True))
DATE_NUM = r"\d{1,2}\s?[\/\-.]\s?\d{1,2}\s?[\/\-.]\s?(?:\d{4}|\d{2})(?!\d)"
DATE_TXT = rf"\d{{1,2}}\s?(?:°|º)?\s+(?:{_MESI_RE})\b\.?(?:\s*,?\s*(?:\d{{4}}|\d{{2}}(?!\d)))?"
DATE_ANY = rf"(?:{DATE_NUM}|{DATE_TXT})"


def _mk(year, month, day):
    try:
        return datetime(year, month, day).strftime("%Y-%m-%d")
    except ValueError:
        return None


def parse_date(value, default_year=None):
    """Converte una data (RSS, ISO, 12/10/2025, 12 ottobre 2025, 12 ott) in 'AAAA-MM-GG'."""
    if not value:
        return None
    value = value.strip()
    if re.match(r"^[A-Za-z]{3},", value):          # formato RSS: "Mon, 05 Oct 2026 ..."
        try:
            return parsedate_to_datetime(value).strftime("%Y-%m-%d")
        except Exception:
            pass

    iso = re.match(r"^(\d{4})-(\d{2})-(\d{2})", value)
    if iso:
        return _mk(int(iso.group(1)), int(iso.group(2)), int(iso.group(3)))

    m = re.search(r"(\d{1,2})\s?[\/\-.]\s?(\d{1,2})\s?[\/\-.]\s?(\d{4}|\d{2})(?!\d)", value)
    if m:
        day, month, year = m.groups()
        year = int(year) + (2000 if len(year) == 2 else 0)
        return _mk(year, int(month), int(day))

    m = re.search(rf"(\d{{1,2}})\s?(?:°|º)?\s+({_MESI_RE})\b\.?(?:\s*,?\s*(\d{{4}}|\d{{2}}(?!\d)))?", value, re.I)
    if m:
        day, mese, year = m.groups()
        if year:
            year = int(year) + (2000 if len(year) == 2 else 0)
        else:
            year = default_year or date.today().year
        return _mk(year, MESI_IT[mese.lower()], int(day))

    try:
        return parsedate_to_datetime(value).strftime("%Y-%m-%d")
    except Exception:
        return None


# --- scadenza -----------------------------------------------------------------
_KEY = (r"(?:entro(?:\s+e\s+non\s+oltre)?|non\s+oltre|scadenz[ae]|termine(?:\s+ultimo)?|"
        r"improrogabilmente|presentat[ae]\s+(?:dal\s+\S+\s+)?al|"
        r"(?:fino|sino)\s+(?:al(?:le\s+ore\s+[\d:.,]+\s+d(?:el|i))?|alle\s+ore\s+[\d:.,]+\s+d(?:el|i))(?:\s+giorno)?|"
        r"alle\s+ore\s+[\d:.,]+\s+d(?:el|i)(?:\s+giorno)?|pervenire\s+(?:al|il)|data\s+di\s+chiusura)")
_NOSTOP = r"(?:(?!\.\s)(?!\n).)"            # niente fine-frase tra parola chiave e data
DEADLINE_RE = re.compile(rf"({_KEY})({_NOSTOP}{{0,110}}?)({DATE_ANY})", re.I | re.S)
APPLY_WORDS = re.compile(r"domand|candidatur|disponibilit|istanz|present|invia|trasmett|pervenir|"
                         r"comunicar|manifest|aspirant|\bMAD\b|aderir|adesion", re.I)
CONTRACT_WORDS = re.compile(r"supplenz|incaric|contratt|nomina|assunzion|servizio|durata|"
                            r"fino\s+al|sino\s+al|termine\s+delle\s+(?:lezioni|attivit)", re.I)


_TIME_RE = re.compile(r"(?:\bore\b|\bh\b\.?)\s*(\d{1,2})(?:\s?[:.,]\s?(\d{2}))?(?!\d)|(?<![\d/.])(\d{1,2})\s?[:.]\s?(\d{2})(?![\d/.]\d)", re.I)


def _first_time(chunk):
    """Prima ora valida in un pezzo di testo («ore 08:00», «alle 12.30», «h 14»): 'HH:MM' oppure None."""
    for m in _TIME_RE.finditer(chunk or ""):
        hh = m.group(1) if m.group(1) is not None else m.group(3)
        mm = m.group(2) if m.group(1) is not None else m.group(4)
        h, mi = int(hh), int(mm or 0)
        if 0 <= h <= 23 and 0 <= mi <= 59:
            return f"{h:02d}:{mi:02d}"
    return None


def deadline_time_near(text, start, end, key, between):
    """Orario della scadenza: prima tra parola chiave e data («entro le ore 08:00 del giorno 2 novembre»),
    poi subito dopo la data («2/11/2026 ore 12:00»)."""
    t = _first_time(key + " " + between)
    if t:
        return t
    after = re.match(r"[\s,;(\-–]{0,6}((?:alle\s+|entro\s+le\s+|ore\s+|h\s*)[^\n]{0,14})", text[end:end + 40], re.I)
    return _first_time(after.group(1)) if after else None


def find_deadline(text, published=None):
    """Cerca la scadenza per presentare la disponibilità. Restituisce (data ISO, frase trovata).
    Se nel testo c'è anche l'ora, la data è 'AAAA-MM-GG HH:MM'."""
    pub = to_date(published) if published else None
    default_year = pub.year if pub else date.today().year
    best = None
    for m in DEADLINE_RE.finditer(text):
        key, between, raw = m.group(1), m.group(2), m.group(3)
        iso = parse_date(raw, default_year)
        if not iso:
            continue
        d = to_date(iso)
        # data senza anno già molto precedente alla pubblicazione -> anno dopo
        if pub and not re.search(r"\d{4}|/\d{2}\b|\.\d{2}\b", raw) and (pub - d).days > 30:
            iso = _mk(d.year + 1, d.month, d.day) or iso
            d = to_date(iso)

        # una scadenza molto precedente alla pubblicazione (o, senza data di pubblicazione, di mesi fa) è un testo
        # estraneo alla pagina (avviso vecchio in una barra laterale, ecc.): non è la scadenza di questo avviso
        if pub and (d - pub).days < -365:
            continue
        if not pub and (date.today() - d).days > 365:
            continue
        before = text[max(0, m.start() - 90):m.start()]
        context = before + key + between
        score = 0
        if APPLY_WORDS.search(context):
            score += 3
        if re.search(r"\bore\b|\d{1,2}[:.]\d{2}", between):
            score += 2
        if re.match(r"(?i)entro|non\s+oltre|scadenz", key):
            score += 1
        if re.search(r"(?i)\bore\b", key):
            score += 2
        if CONTRACT_WORDS.search(before[-45:] + key + between[:25]) and not APPLY_WORDS.search(context):
            score -= 3
        if d.month in (6, 8) and d.day in (30, 31) and score < 4:
            score -= 2                                    # tipica fine contratto/anno scolastico
        if pub:
            delta = (d - pub).days
            if delta < -1:
                # data passata rispetto alla pubblicazione: sospetta, ma se è scritta come scadenza esplicita e la
                # pubblicazione è quella in cui il sito ha riproposto l'avviso, resta valida
                score -= 0 if re.search(r"(?i)entro|non\s+oltre|scadenz", before[-25:] + key) else 3
            elif delta > 150:
                score -= 2
        if score >= 1 and (best is None or score > best[0]):
            a = max(0, m.start() - 25)
            snippet = text[a:m.end() + 25].strip()
            hhmm = deadline_time_near(text, m.start(), m.end(), key, between)
            best = (score, f"{iso} {hhmm}" if hhmm else iso, snippet)
    if best:
        return best[1], best[2]
    return relative_deadline(text, pub)


_WEEKDAYS = {"lunedì": 0, "lunedi": 0, "martedì": 1, "martedi": 1, "mercoledì": 2, "mercoledi": 2,
             "giovedì": 3, "giovedi": 3, "venerdì": 4, "venerdi": 4, "sabato": 5}
_REL_PREFIX = r"entro\s+(?:e\s+non\s+oltre\s+)?"
_REL_HOUR = r"(?:le\s+ore\s+(\d{1,2})(?:[.:](\d{2}))?\s+)?"


def relative_deadline(text, pub):
    """Scadenze scritte in modo relativo («entro il giorno successivo alla pubblicazione», «entro 3 giorni dalla
    pubblicazione», «entro le ore 12 di lunedì»): si calcolano dalla data di pubblicazione. Senza data, niente."""
    if not pub or not text:
        return None, ""
    low = re.sub(r"\s+", " ", text.lower())

    def out(d, hh=None, mm=None, m=None):
        iso = d.isoformat()
        if hh:
            iso += f" {int(hh):02d}:{int(mm or 0):02d}"
        return iso, (low[max(0, m.start() - 10):m.end() + 20].strip() if m else "")

    m = re.search(_REL_PREFIX + _REL_HOUR + r"(?:del\s+|di\s+)?(?:il\s+)?giorno\s+(?:successivo|dopo)\s+"
                  r"(?:a|alla|dalla|al)\s+(?:data\s+di\s+)?pubblicazione", low)
    if m:
        return out(pub + timedelta(days=1), m.group(1), m.group(2), m)
    m = re.search(_REL_PREFIX + _REL_HOUR + r"(\d{1,2})\s+giorni\s+(?:dalla|dal|successivi\s+alla)\s+"
                  r"(?:data\s+di\s+)?(?:pubblicazione|presente)", low)
    if m and 1 <= int(m.group(3)) <= 15:
        return out(pub + timedelta(days=int(m.group(3))), m.group(1), m.group(2), m)
    m = re.search(_REL_PREFIX + _REL_HOUR + r"(?:di\s+|del\s+giorno\s+|il\s+giorno\s+|il\s+)?"
                  r"(lunedì|lunedi|martedì|martedi|mercoledì|mercoledi|giovedì|giovedi|venerdì|venerdi|sabato)\b", low)
    if m:
        wd = _WEEKDAYS[m.group(3)]
        days = (wd - pub.weekday()) % 7 or 7
        return out(pub + timedelta(days=days), m.group(1), m.group(2), m)
    return None, ""


# --- pubblicazione ---------------------------------------------------------------
_META_PUB = [
    r'<meta[^>]+(?:property|name|itemprop)=["\'](?:article:published_time|datePublished|date|dc\.date(?:\.issued)?|'
    r'dcterms\.(?:created|issued|date)|og:article:published_time)["\'][^>]*content=["\']([^"\']+)["\']',
    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name|itemprop)=["\'](?:article:published_time|datePublished|date)["\']',
    r'"datePublished"\s*:\s*"([^"]+)"',
]
PUB_TEXT_RE = re.compile(
    rf"(?:pubblicat[oa](?:\s+(?:il|in\s+data|data|sul\s+sito))?|data\s+(?:di\s+)?pubblicazione|"
    rf"pubblicazione|inserit[oa]\s+il|data\s+inserimento)\s*:?\s*(?:[A-Za-zàèéìòù]+\s+)?({DATE_ANY})", re.I)


WEEKDAY_DATE_RE = re.compile(
    r"\b(?:luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)\s*,?\s+"
    rf"(\d{{1,2}}\s+(?:{_MESI_RE})\s+\d{{4}})", re.I)


def _not_future(iso):
    """Una data di pubblicazione non può stare nel futuro (es. «30/06/2027» = fine incarico, letta per sbaglio)."""
    try:
        return bool(iso) and date.fromisoformat(iso[:10]) <= date.today() + timedelta(days=1)
    except ValueError:
        return False


def sane_published(published, url="", deadline=""):
    """Data di pubblicazione corretta quando è nel futuro: prima quella nell'indirizzo (/AAAA/MM/GG/), poi il giorno
    prima della scadenza (un avviso esce prima di scadere), solo alla fine oggi."""
    if published and _not_future(published) and deadline:
        # Un avviso non può essere pubblicato dopo la sua scadenza: se il sito lo ripropone (o la data è quella in cui
        # l'abbiamo trovato) la pubblicazione è il giorno prima della scadenza. Oltre un anno di distanza la scadenza
        # è un testo estraneo e non si tocca nulla (la scarta chi la legge).
        try:
            gap = (date.fromisoformat(published[:10]) - date.fromisoformat(deadline[:10])).days
            if 1 < gap <= 365:
                return (date.fromisoformat(deadline[:10]) - timedelta(days=1)).isoformat()
        except ValueError:
            pass
    if not published or _not_future(published):
        return published or ""
    m = re.search(r'/(\d{4})/(\d{2})/(\d{2})/', url or "")
    if m and _not_future(f"{m.group(1)}-{m.group(2)}-{m.group(3)}"):
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    try:
        before = (date.fromisoformat((deadline or "")[:10]) - timedelta(days=1)).isoformat()
        if _not_future(before):
            return before
    except ValueError:
        pass
    return date.today().isoformat()


def find_published(page_html, main_html, text):
    """Data di pubblicazione: metadati della pagina, poi tag <time>, poi testo. -> (ISO, origine)"""
    for pat in _META_PUB:
        m = re.search(pat, page_html, re.I | re.S)
        if m:
            iso = parse_date(m.group(1))
            if iso and _not_future(iso):
                return iso, "metadati della pagina"
    for m in re.finditer(r'<time\b([^>]*)>', main_html, re.I):
        attrs = m.group(1)
        dt = re.search(r'datetime=["\']([^"\']+)["\']', attrs, re.I)
        if dt and not re.search(r'updated|modified', attrs, re.I):
            iso = parse_date(dt.group(1))
            if iso and _not_future(iso):
                return iso, "data indicata nella pagina"
    m = PUB_TEXT_RE.search(text)
    if m:
        iso = parse_date(m.group(1))
        if iso and _not_future(iso):
            return iso, "testo dell'avviso"
    # pagine MIM/Liferay: la data è scritta sola, con il giorno della settimana («Lunedì, 05 ottobre 2026»)
    for src in (text, clean_text(strip_chrome(page_html))):
        m = WEEKDAY_DATE_RE.search(src or "")
        if m:
            iso = parse_date(m.group(1))
            if iso and _not_future(iso):
                return iso, "data indicata nella pagina"
    return None, ""


# --- contenuto principale della pagina ---------------------------------------------
def main_region(page_html):
    """Isola il corpo dell'avviso, scartando menu, barre laterali e piè di pagina."""
    h = re.sub(r'<(script|style|noscript)\b.*?</\1>', ' ', page_html, flags=re.I | re.S)
    arts = re.findall(r'<article\b.*?</article>', h, flags=re.I | re.S)
    if arts:
        return max(arts, key=len)
    m = re.search(r'<(?:div|section)\b[^>]*class=["\'][^"\']*(?:entry-content|post-content|article-body|'
                  r'node__content|field--name-body|contenuto|content-main)[^"\']*["\'][^>]*>', h, re.I)
    if m:
        return h[m.start():m.start() + 40000]
    mains = re.findall(r'<main\b.*?</main>', h, flags=re.I | re.S)
    if mains:
        return max(mains, key=len)
    return strip_chrome(h)


def strip_chrome(h):
    """Toglie menu, intestazioni, piè di pagina e barre laterali."""
    h = re.sub(r'<(script|style|noscript)\b.*?</\1>', ' ', h, flags=re.I | re.S)
    for tag in ("nav", "header", "footer", "aside"):
        h = re.sub(rf'<{tag}\b.*?</{tag}>', ' ', h, flags=re.I | re.S)
    return h


def analyze_post_content(full_text):
    text = full_text.lower()
    post_type = "Posto Ordinario / Altro"

    if "sostegno" in text:
        post_type = "Posto di Sostegno"
    elif "spezzone" in text:
        post_type = "Spezzone Orario"
    elif "cattedra orario esterna" in text or re.search(r"\bcoe\b", text):
        post_type = "Cattedra Orario Esterna (COE)"
    elif "cattedra orario interna" in text or re.search(r"\bcoi\b", text):
        post_type = "Cattedra Orario Interna (COI)"
    elif "annuale" in text:
        post_type = "Annuale"
    return post_type


# ----------------------------------------------------------------------------
# Classificazione: ATA / docenti, classi di concorso, avvisi che non sono interpelli
# ----------------------------------------------------------------------------
# ATA: nel TITOLO bastano parole anche generiche; nel TESTO servono profili precisi
# (così "procedimento amministrativo" in un avviso per docenti non lo rende ATA).
ATA_TITLE_RE = re.compile(
    r"(?:\bATA\b|\bA\.\s?T\.\s?A\.?|personale\s+ata|collaborator[ei]\s+scolastic[oi]|"
    r"assistent[ei]\s+(?:amministrativ|tecnic)\w*|amministrativ[oiae]|\bD\.?\s?S\.?\s?G\.?\s?A\b\.?|elevat\w+\s+qualificazion\w*|"
    r"direttore\s+dei\s+servizi\s+generali|\bcuoc[oh]i?\b|\binfermier[ei]\b|\bguardarobier[ei]\b|"
    r"operator[ei]\s+scolastic\w*|operator[ei]\s+dei\s+servizi\s+agrari|"
    r"addett[oi]\s+(?:alle?\s+)?aziend\w*\s+agrar\w*|\bpersonale\s+amministrativo\b)", re.I)
ATA_BODY_RE = re.compile(
    r"(?:\bATA\b|\bA\.\s?T\.\s?A\.?|personale\s+ata|collaborator[ei]\s+scolastic[oi]|"
    r"assistent[ei]\s+(?:amministrativ|tecnic)\w*|\bD\.?\s?S\.?\s?G\.?\s?A\b\.?|elevat\w+\s+qualificazion\w*|direttore\s+dei\s+servizi\s+generali|"
    r"\bcuoc[oh]i?\b|\binfermier[ei]\b|\bguardarobier[ei]\b|operator[ei]\s+scolastic\w*|"
    r"operator[ei]\s+dei\s+servizi\s+agrari|addett[oi]\s+(?:alle?\s+)?aziend\w*\s+agrar\w*)", re.I)
# Il termine "ATA" in maiuscolo è valido anche da solo; le altre voci senza distinzione di maiuscole.
ATA_PATTERN = ATA_BODY_RE   # compatibilità

# Classi di concorso: A028, B012, AB24, BA02... più i codici speciali di infanzia/primaria/sostegno.
CDC_SPECIAL = ["ADMM", "ADSS", "ADEE", "ADAA", "AAAA", "AAHN", "EEEE", "EEHN", "EEEM", "PPPP"]
# Solo il DSGA (e simili) nel titolo: è sempre un avviso ATA, anche se compare una parola da docente.
DSGA_TITLE_RE = re.compile(r"\bD\.?\s?S\.?\s?G\.?\s?A\b\.?|direttore\s+dei\s+servizi\s+generali|elevat\w+\s+qualificazion\w*", re.I)
CDC_NAMES = {
    "PPPP": "Personale educativo",
    "EEEM": "Educazione motoria",
    "EEEE": "Primaria (posto comune)",
    "ADEE": "Sostegno primaria",
    "AAAA": "Infanzia (posto comune)",
    "AAHN": "Infanzia (metodo Montessori)",
    "EEHN": "Primaria (metodo Montessori)",
    "ADAA": "Sostegno infanzia",
    "ADMM": "Sostegno sec. I grado",
    "ADSS": "Sostegno sec. II grado",
}
# Descrizioni in lettere che indicano una classe anche quando il codice non è scritto
CDC_PHRASES = [
    (re.compile(r"personale\s+educativ\w*", re.I), "PPPP"),
    (re.compile(r"educazione\s+motoria|\bed\.?\s*motoria|insegnante\s+di\s+motoria", re.I), "EEEM"),
]
_GAP = r"[^,;.:()\n]{0,45}"
_GAPC = r"[^;.:()\n]{0,45}"       # come _GAP ma ammette la virgola: «1 posto sostegno, scuola primaria»
CDC_LEVEL_PHRASES = [      # (sostegno?, regex di ordine libero) -> classe: usate solo se nel testo non c'è nessun codice
    (re.compile(r"montessori" + _GAP + r"infanzia|infanzia" + _GAP + r"montessori", re.I), "AAHN"),
    (re.compile(r"montessori" + _GAP + r"primari\w*|primari\w*" + _GAP + r"montessori", re.I), "EEHN"),
    (re.compile(r"sostegno" + _GAPC + r"(?:infanzia|dell.infanzia)|(?:infanzia|dell.infanzia)" + _GAPC + r"sostegno", re.I), "ADAA"),
    (re.compile(r"sostegno" + _GAPC + r"primari\w*|primari\w*" + _GAPC + r"sostegno", re.I), "ADEE"),
    (re.compile(r"sostegno" + _GAPC + r"(?:secondari\w*|sec\.?)" + _GAPC + r"(?:II|2|secondo)\s*(?:°|\^)?\s*grado|"
                r"sostegno" + _GAPC + r"(?:II|2|secondo)\s*(?:°|\^)?\s*grado", re.I), "ADSS"),
    (re.compile(r"sostegno" + _GAPC + r"(?:secondari\w*|sec\.?)" + _GAPC + r"(?:I|1|primo)\s*(?:°|\^)?\s*grado|"
                r"sostegno" + _GAPC + r"(?:I|1|primo)\s*(?:°|\^)?\s*grado", re.I), "ADMM"),
    (re.compile(r"(?:posto\s+comune|comune)" + _GAP + r"(?:scuola\s+)?(?:dell.)?infanzia|infanzia" + _GAP + r"(?:posto\s+)?comune", re.I), "AAAA"),
    (re.compile(r"(?:posto\s+comune|comune)" + _GAP + r"(?:scuola\s+)?primari\w*|primari\w*" + _GAP + r"(?:posto\s+)?comune", re.I), "EEEE"),
]
# Parole di ricerca che rimandano a una classe (es. cercando "motoria" trova EEEM)
CDC_SEARCH_ALIASES = {
    "motoria": "EEEM", "motorie": "EEEM",
    "educativo": "PPPP", "educativi": "PPPP", "educativa": "PPPP",
}
_CDC_SPECIAL_RE = re.compile(r"\b(" + "|".join(CDC_SPECIAL) + r")\b", re.I)
_CDC_CODE_RE = re.compile(r"\b(?<![A-Za-z0-9])([A-Z]\d{2,3}|[A-Z]{2}\d{2}|[A-Z]{2}\d[A-Z])(?![A-Za-z0-9])")
_CDC_BAD_PREFIX = ("L", "D", "N")      # L.107, D25, n123: leggi/decreti/numeri, non classi


def _codes_in(text, limit=3):
    """Codici di classe in ordine di apparizione, senza doppioni."""
    # scritture alternative: «AK 55», «AB-56», «A 041», «A.041» -> AK55, AB56, A041
    text = (text or "").replace("_", " ")           # «primaria_EEEE_e_ADEE»: il trattino basso non separa le parole
    text = re.sub(r"\b(A[A-KM-Z]|B[A-Z])[ \-](\d{2})\b(?![/.\-]\d)", r"\1\2", text or "")   # non «AL 08/06»: è «al»
    text = re.sub(r"\bA[ .\-](0\d{2})\b", r"A\1", text)
    spans = [(m.start(), m.group(1).upper()) for m in _CDC_SPECIAL_RE.finditer(text)]
    for m in _CDC_CODE_RE.finditer(text):
        code = m.group(1)
        if code[0] in _CDC_BAD_PREFIX and code[1:].isdigit():
            continue
        if re.fullmatch(r"AR\d{2}", code):      # aree degli assistenti tecnici (ATA), non classi docenti
            continue
        if re.fullmatch(r"A\d{2}", code):       # vecchia scrittura: A22 = A022
            code = "A0" + code[1:]
        spans.append((m.start(), code))
    for rx, code in CDC_PHRASES:
        m = rx.search(text)
        if m:
            spans.append((m.start(), code))
    if not any(c for _, c in spans if c not in ("PPPP", "EEEM")):       # nessun codice scritto: si deduce dalle parole
        for rx, code in CDC_LEVEL_PHRASES:
            m = rx.search(text)
            if m and not any(code == c for _, c in spans):
                spans.append((m.start(), code))
    explicit = {m.group(1).upper() for m in _CDC_SPECIAL_RE.finditer(text)}
    ordered = []
    for _, code in sorted(spans):
        if code not in ordered:
            ordered.append(code)
    # "personale educativo" e "educazione motoria" nello stesso testo: è PPPP, a meno che
    # EEEM non sia scritto come codice esplicito.
    if "PPPP" in ordered and "EEEM" in ordered and "EEEM" not in explicit:
        ordered.remove("EEEM")
    return ordered[:limit]


GENERIC_TITLE_RE = re.compile(r"^\s*(vai\s+all\W{0,2}\s*interpello|leggi\s+(tutto|di\s+più|ancora)|scarica|clicca\s+qui|"
                              r"maggiori\s+informazioni|dettagli|visualizza|apri)\b\W*$", re.I)


URL_TITLE_RE = re.compile(r"^\s*https?://\S+\s*$", re.I)       # titolo che è solo un indirizzo web (testo del link = indirizzo)


BOT_WALL_RE = re.compile(r"one moment,? please|just a moment|sgcaptcha|attention required|access denied|"
                         r"checking your browser|verifying you are human|enable javascript and cookies", re.I)


def is_bot_wall(page_html):
    """Pagina di controllo anti-robot (non è l'avviso): si riconosce da titolo e testo molto corti."""
    head = (page_html or "")[:6000]
    if not BOT_WALL_RE.search(head):
        return False
    return len(clean_text(main_region(page_html) or page_html)) < 600


def date_from_url(url, doc_url=""):
    """Data di pubblicazione ricavata dagli indirizzi quando la pagina non si può leggere: una data scritta nel titolo
    dell'indirizzo («...-del-21-09-2026») oppure il mese di caricamento dell'allegato («/uploads/2026/09/»,
    solo se è un mese passato). -> 'AAAA-MM-GG' o ''."""
    m = re.search(r"(?<!\d)(\d{1,2})[-_.](\d{1,2})[-_.](20\d\d)(?!\d)", url or "")
    if m:
        iso = _mk(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        if iso and iso <= date.today().isoformat():
            return iso
    m = re.search(r"/uploads/(20\d\d)/(\d{2})/", (doc_url or "") + " " + (url or ""))
    if m:
        iso = _mk(int(m.group(1)), int(m.group(2)), 1)
        if iso and iso[:7] < date.today().isoformat()[:7]:
            return iso
    return ""


def slug_title(url):
    """Titolo ricavato dall'indirizzo («interpello-n-6-posto-comune» -> «Interpello n 6 posto comune»)."""
    seg = [x for x in re.sub(r"[?#].*$", "", url or "").rstrip("/").split("/") if x]
    t = re.sub(r"[-_]+", " ", seg[-1] if seg else "").strip()
    return (t[:1].upper() + t[1:])[:160] if len(t) >= 8 else ""


def file_title(url):
    """Titolo leggibile dal nome di un file («Microsoft_Word_-_INTERPELLO_ORE_IN_DEROGA_-job_8141.pdf» -> «INTERPELLO ORE IN DEROGA»)."""
    from urllib.parse import unquote
    seg = [x for x in re.sub(r"[?#].*$", "", url or "").rstrip("/").split("/") if x]
    t = unquote(seg[-1]) if seg else ""
    t = re.sub(r"\.(pdf|docx?|odt|rtf|jpe?g|png)$", "", t, flags=re.I)
    t = re.sub(r"[-_]*job[_ ]?\d+\s*$", "", t, flags=re.I)
    t = re.sub(r"^\s*Microsoft[_ ]Word[_ ]*-?[_ ]*", "", t, flags=re.I)
    t = re.sub(r"[-_]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) < 6:
        return ""
    return (t[:1].upper() + t[1:])[:160]


def display_title(title, url=""):
    """Titolo da mostrare: se è solo un indirizzo web, il nome del file leggibile."""
    if URL_TITLE_RE.match(title or ""):
        return file_title(title) or slug_title(title) or title
    return title


INDEX_PAGE_RE = re.compile(r"istruzioneliguria\.gov\.it/(?:provincia|nazionali)\.php|/tag/[^/]+/?$|/category/[^/]+/?$", re.I)
INDEX_TITLE_RE = re.compile(r"\b\d+\s+(?:interpelli|pubblicazioni)\b|›\s*$", re.I)


def is_index_page(url, title=""):
    """Pagina-elenco (non un avviso): indice di una provincia, etichetta o categoria del sito."""
    u = (url or "").replace("&amp;", "&")
    return bool(INDEX_PAGE_RE.search(u) or INDEX_TITLE_RE.search(title or ""))


def os_request(method, url, body=None, timeout=15):
    """Chiamata a OneSignal senza chiavi (la stessa che usa l'SDK dal telefono): (codice, json o None)."""
    import urllib.request
    import urllib.error
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as ex:
        return ex.code, None
    except Exception:
        return 0, None


def os_user_url(onesignal_id):
    return f"https://api.onesignal.com/apps/{PUSH_APP_ID}/users/by/onesignal_id/{onesignal_id}"


def os_get_tags(onesignal_id):
    """Tag che OneSignal ha davvero sul server per questo utente (None se non si riesce a leggerli)."""
    st, d = os_request("GET", os_user_url(onesignal_id))
    if st == 200 and isinstance(d, dict):
        return (d.get("properties") or {}).get("tags") or {}
    return None


def refine_published(published, link, doc_url=""):
    """Se la data di pubblicazione è di oggi o di ieri (spesso è solo il giorno in cui l'avviso è stato trovato) e
    l'indirizzo dice una data più vecchia, vale quella dell'indirizzo."""
    try:
        if published and published[:10] >= (date.today() - timedelta(days=2)).isoformat():
            d = date_from_url(link, doc_url)
            if d and d < published[:10]:
                return d
    except Exception:
        pass
    return published


def title_from_html(page_html):
    """Titolo vero di una pagina-avviso: il suo <h1> (o il <title>), senza il nome del sito."""
    for pat in (r"<h1\b[^>]*>(.*?)</h1>", r"<title\b[^>]*>(.*?)</title>"):
        m = re.search(pat, page_html or "", re.I | re.S)
        if m:
            t = clean_text(m.group(1))
            t = re.split(r"\s+[|–—]\s+", t)[0].strip()
            if len(t) >= 8 and not URL_TITLE_RE.match(t) and not BOT_WALL_RE.search(t):
                return t[:200]
    return ""


def title_from_text(text):
    """Titolo ricavato dal testo dell'avviso, quando il link ha solo un testo generico («Vai all'interpello ›»)."""
    t = re.sub(r"\s+", " ", text or "").strip()
    return ("Interpello " + t[:140]).strip() if len(t) >= 15 else ""


def detect_cdc(title, body=""):
    """Classi di concorso: prima quelle scritte nel titolo, poi quelle nell'inizio del testo."""
    codes = _codes_in(title or "")
    if not codes and body and not ATA_TITLE_RE.search(title or ""):
        codes = _codes_in(body[:2500], limit=2)
    return ", ".join(codes)


def cdc_label(cdc):
    """'PPPP' -> 'PPPP · Personale educativo' (solo per un singolo codice con nome noto)."""
    if cdc and cdc in CDC_NAMES:
        return f"{cdc} · {CDC_NAMES[cdc]}"
    return cdc


NOT_INTERPELLO_RE = re.compile(r"bollettin\w*|\bnomine\b", re.I)


def is_not_interpello(title):
    """Bollettini delle nomine e simili: sono esiti, non interpelli."""
    return bool(NOT_INTERPELLO_RE.search(title or ""))


# Diciture che indicano il personale docente/educativo (nel titolo sono decisive).
DOC_WORDS_RE = re.compile(
    r"(?:personale\s+docente|\bdocent[ei]\b|\binsegnant[ei]\b|personale\s+educativ\w*|"
    r"\beducator[ei]\b|\beducatric[ei]\b|\bcl(?:asse|\.)?\s+di\s+concorso|\bcdc\b)", re.I)


def _first_doc_pos(text):
    """Posizione della prima dicitura da docente (parola o classe di concorso) nel testo."""
    pos = []
    m = DOC_WORDS_RE.search(text)
    if m:
        pos.append(m.start())
    m = _CDC_SPECIAL_RE.search(text)
    if m:
        pos.append(m.start())
    for m in _CDC_CODE_RE.finditer(text):
        code = m.group(1)
        if code[0] in _CDC_BAD_PREFIX and code[1:].isdigit():
            continue
        if re.fullmatch(r"AR\d{2}", code):
            continue
        pos.append(m.start())
        break
    return min(pos) if pos else None


_EDUCATIVO_RE = re.compile(r"\bPPPP\b|personale\s+educativ\w*", re.I)


def detect_target(title, body=""):
    """'ATA' solo con una dicitura ATA esplicita (ata, collaboratore scolastico, amministrativo,
    dsga, cuoco...). Se compare "personale docente" o una classe di concorso, è DOCENTI."""
    title = title or ""
    if DSGA_TITLE_RE.search(title):
        return "ATA"
    if DOC_WORDS_RE.search(title) or _codes_in(title):
        return "DOCENTI"
    if ATA_TITLE_RE.search(title):
        return "ATA"

    # titolo neutro: guarda l'inizio del testo e decide per ciò che compare per primo
    head = (body or "")[:2500]
    if _EDUCATIVO_RE.search(head):          # PPPP / personale educativo non è mai ATA
        return "DOCENTI"
    body_ata = ATA_BODY_RE.search(head)
    if not body_ata:
        return "DOCENTI"
    doc_pos = _first_doc_pos(head)
    if doc_pos is not None and doc_pos < body_ata.start():
        return "DOCENTI"
    if doc_pos is not None and DOC_WORDS_RE.search(head) and not re.search(r"\bATA\b", head):
        return "DOCENTI"
    return "ATA"


# Allegati: «.pdf» anche seguito da codice (Liferay: .../file.pdf/uuid?version=1.0&t=...) o link nella cartella /documents/
# e i link «pagina/?download=123» (WordPress Download Manager, usato per gli allegati di Rimini e altri uffici)
DOC_RE = re.compile(r'href=["\']([^"\']*(?:\.(?:pdf|docx?|odt)(?:[/?#&][^"\']*)?|/documents/[^"\']+|[?&](?:download|wpdmdl)=[^"\']+|https?://web\.spaggiari\.eu/(?!sdg2/Interpelli)[^"\']+))["\']', re.I)
DOC_READABLE_RE = re.compile(r"\.(?:pdf|docx|odt)(?:[/?#&]|$)", re.I)
DOC_IMAGE_RE = re.compile(r"\.(?:jpe?g|png|gif|svg|webp|zip|xlsx?)(?:[/?#&]|$)", re.I)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def extract_doc_urls(page_html, base_url):
    """Tutti gli allegati (pdf/doc/docx/odt) della pagina, senza doppioni: prima quelli che si sanno leggere
    (pdf, docx, odt), e tra questi quelli che parlano di interpello."""
    found = [u for u in dict.fromkeys(urljoin(base_url, html.unescape(h)) for h in DOC_RE.findall(page_html))
             if not DOC_IMAGE_RE.search(u)]

    def rank(u):
        low = u.lower().split("?")[0]
        readable = 0 if DOC_READABLE_RE.search(low) else 1
        named = 0 if any(k in low for k in ("interpell", "supplenz", "avviso")) else 1
        return (readable, named)
    return sorted(found, key=rank)


IMG_HREF_RE = re.compile(r'<a\b[^>]*?href=["\']([^"\']+\.(?:jpe?g|png)(?:\?[^"\']*)?)["\']', re.I)
IMG_SRC_RE = re.compile(r'<img\b[^>]*?\b(?:data-src|src)=["\']([^"\']+\.(?:jpe?g|png)(?:\?[^"\']*)?)["\']', re.I)
IMG_SKIP_RE = re.compile(r"logo|icon|favicon|banner|header|stemma|emoji|avatar|sprite|social|spacer|pixel|"
                         r"facebook|twitter|whatsapp|telegram|instagram|youtube|\bqr", re.I)


def extract_image_urls(page_html, base_url, limit=3):
    """Immagini dell'avviso che potrebbero contenere il testo (locandine, scansioni): prima i link all'originale,
    poi le immagini nella pagina; senza loghi e icone. Di quelle ridimensionate («-300x200») si prova prima l'originale."""
    found = []
    for pat in (IMG_HREF_RE, IMG_SRC_RE):
        for h in pat.findall(page_html or ""):
            u = urljoin(base_url, html.unescape(h))
            if IMG_SKIP_RE.search(u.rsplit("/", 1)[-1]) or u in found:
                continue
            orig = re.sub(r"-\d{2,4}x\d{2,4}(?=\.\w+(?:\?|$))", "", u)
            for cand in ([orig] if orig != u else []) + [u]:
                if cand not in found:
                    found.append(cand)
    return found[:limit]


A_TAG_RE = re.compile(r'<a\b[^>]*?href=["\']([^"\'#][^"\']*)["\'][^>]*>(.*?)</a>', re.I | re.S)
LINK_SKIP_HOST_RE = re.compile(r"facebook\.|twitter\.|//x\.com|youtube\.|youtu\.be|instagram\.|whatsapp\.|t\.me|telegram\.|"
                               r"linkedin\.|google\.[a-z]+/maps|wa\.me", re.I)
LINK_SKIP_PATH_RE = re.compile(r"/(?:category|tag|author|feed|wp-json|wp-login)\b|[?&]s=|/page/\d|privacy|cookie|"
                               r"mailto:|tel:|\.(?:jpe?g|png|gif|svg|webp|zip|xlsx?)(?:\?|$)", re.I)
LINK_WANTED_RE = re.compile(r"interpell|avvis|supplenz|disponibilit|convocazion|bando|\bmad\b|incaric", re.I)
DATED_POST_RE = re.compile(r"/\d{4}/\d{2}/\d{2}/")


def _norm_words(t):
    return re.sub(r"[^a-z0-9àèéìòù]+", " ", (t or "").lower()).strip()


def extract_followup_links(page_html, base_url, limit=2, title=""):
    """Pagine collegate dall'avviso quando il dettaglio (e la scadenza) sta altrove: tipico «Si pubblica l'interpello
    della scuola X» con un solo link al sito della scuola. Si seguono i link a un altro sito e quelli che parlano di
    interpello/avviso; mai gli altri avvisi dello stesso sito (articoli con la data nell'indirizzo), né categorie,
    social o file (i file si leggono già come allegati)."""
    here = urlparse(base_url)
    found = []
    for href, label in A_TAG_RE.findall(page_html or ""):
        u = urljoin(base_url, html.unescape(href))
        if not ARGO_ATTO_RE.search(u):                   # web-app Argo: l'avviso sta nel frammento «#/SG../atti/123»
            u = u.split("#")[0]
        pu = urlparse(u)
        if pu.scheme not in ("http", "https") or u.rstrip("/") == base_url.split("#")[0].rstrip("/"):
            continue
        if FILE_EXT_RE.search(u) or LINK_SKIP_HOST_RE.search(u) or LINK_SKIP_PATH_RE.search(u):
            continue
        if not pu.path.strip("/"):                       # home page di un sito: non è l'avviso
            continue
        same_site = pu.netloc.lower().removeprefix("www.") == here.netloc.lower().removeprefix("www.")
        wanted = bool(LINK_WANTED_RE.search(clean_text(label) + " " + u))
        if same_site and not wanted:
            continue
        if same_site and DATED_POST_RE.search(u):
            # un altro articolo dello stesso sito è di solito un altro avviso: si segue solo se il testo del link è
            # (quasi) il titolo di questa pagina, cioè è lo stesso avviso che rimanda alla sua pagina di dettaglio
            from difflib import SequenceMatcher
            if not title or SequenceMatcher(None, _norm_words(clean_text(label)), _norm_words(title)).ratio() < 0.75:
                continue
        if u not in [x[2] for x in found]:
            found.append((0 if wanted else 1, len(found), u))
    return [x[2] for x in sorted(found)][:limit]


def extract_doc_url(page_html, base_url):
    """Primo allegato (pdf/doc/odt) della pagina, preferendo quelli che parlano di interpello."""
    found = [urljoin(base_url, h) for h in DOC_RE.findall(page_html)]
    for u in found:
        if any(k in u.lower() for k in ["interpell", "supplenz", "avviso"]):
            return u
    return found[0] if found else ""


def extract_email(text):
    """Indirizzo email più plausibile per la candidatura (preferisce PEC/istituzionali)."""
    emails = []
    for e in EMAIL_RE.findall(text):
        e = e.strip(".").lower()
        if e not in emails:
            emails.append(e)
    for e in emails:
        if e.endswith(".edu.it") or "istruzione.it" in e or "pec" in e:
            return e
    return emails[0] if emails else ""


FILE_EXT_RE = re.compile(r"\.(?:pdf|docx?|odt|xlsx?|zip)(?:\?.*)?$", re.I)


def _page_title(main_html, page_html):
    m = re.search(r"<h1\b[^>]*>(.*?)</h1>", main_html or "", re.I | re.S) or re.search(
        r"<h1\b[^>]*>(.*?)</h1>", page_html or "", re.I | re.S)
    return clean_text(m.group(1)) if m else ""


def platform_links(page_html, base_url):
    """Collegamenti, in qualsiasi punto della pagina, alle piattaforme di cui si sa leggere la scadenza (Axios, Nuvola,
    albo Argo): sono il bottone «Compila»/«Accedi» delle pagine di servizio delle scuole."""
    out = []
    for href, _label in A_TAG_RE.findall(page_html or ""):
        u = urljoin(base_url, html.unescape(href))
        if (AXIOS_RE.search(u) or NUVOLA_RE.search(u) or NUVOLA_LIST_RE.search(u) or ARGO_ATTO_RE.search(u)) \
                and u not in out and u.split("#")[0].rstrip("/") != base_url.split("#")[0].rstrip("/"):
            out.append(u)
    return out[:3]


LEAD_RE = re.compile(r"Si\s+pubblic\w+\s+l.interpell\w+\s+(?:dell.\s*|della\s+|del\s+|di\s+)?(\S.{4,160}?)(?:\.\s|\s*$)", re.I)


def find_lead(page_html, text):
    """Sottotitolo delle pagine mim.gov.it: «Si pubblica l'interpello dell'IC di Nave, 1 posto sostegno, scuola primaria,
    12 h» -> «IC di Nave, 1 posto sostegno, scuola primaria, 12 h» (scuola, posto, ordine e ore)."""
    metas = []
    for tag in re.findall(r"<meta\b[^>]*>", page_html or "", re.I):             # «content» può stare prima o dopo «name»
        if re.search(r'(?:name|property)=["\'](?:og:)?description["\']', tag, re.I):
            m = re.search(r'content=(["\'])(.*?)\1', tag, re.I | re.S)
            if m:
                metas.append(html.unescape(m.group(2)))
    metas = " ".join(metas)
    h1 = re.search(r"<h1\b.*?</h1>(.{0,1500})", page_html or "", re.I | re.S)        # subito sotto il titolo, anche fuori dal corpo
    for src in (text or "", clean_text(h1.group(0)) if h1 else "", metas):
        m = LEAD_RE.search(re.sub(r"\s+", " ", src))
        if m:
            return re.split(r"\s+(?:Link|Categori\w*|Allegat\w*|Scarica|Documento)\b", m.group(1))[0].strip(" ,;")
    return ""


def analyze_page(page_html, link, rss_published=None):
    """Legge una pagina-avviso e ne estrae i dati. Tutte le date partono dal testo dell'avviso."""
    main_html = main_region(page_html)
    text = clean_text(main_html)
    if len(text) < 3:                            # pagina atipica: usa tutta la pagina (senza menu)
        main_html = strip_chrome(page_html)
        text = clean_text(main_html)
    pub, pub_src = find_published(page_html, main_html, text)
    if not pub:                                  # «Pubblicato: 21.09.2026» fuori dal corpo dell'articolo (piè dell'avviso)
        m = PUB_TEXT_RE.search(clean_text(strip_chrome(page_html)))
        iso = parse_date(m.group(1)) if m else None
        if iso and _not_future(iso):
            pub, pub_src = iso, "testo della pagina"
    if not pub and rss_published and _not_future(rss_published):
        pub, pub_src = rss_published, "elenco dell'ufficio"
    if not pub:
        m = re.search(r'/(\d{4})/(\d{2})/(\d{2})/', link)
        if m:
            pub, pub_src = f"{m.group(1)}-{m.group(2)}-{m.group(3)}", "indirizzo della pagina"
    deadline, deadline_src = find_deadline(text, pub)
    if not deadline:
        # sottotitolo dell'avviso («IC Via Prati - Desio. Scadenza: 30/12/2026») fuori dal corpo individuato
        # nelle pagine mim.gov.it il sottotitolo «IC ... Scadenza: gg/mm/aaaa» sta nel tag meta description
        metas = " ".join(html.unescape(x) for x in re.findall(
            r'<meta\b[^>]*(?:name|property)=["\'](?:description|og:description)["\'][^>]*>', page_html, re.I))
        m = re.search(r"Scadenza\s*:?\s*(\d{1,2}/\d{1,2}/\d{4})", metas, re.I)
        if not m:
            h1 = re.search(r"<h1\b.*?</h1>(.{0,1500})", page_html, re.I | re.S)    # oppure subito sotto il titolo
            m = re.search(r"Scadenza\s*:?\s*(\d{1,2}/\d{1,2}/\d{4})",
                          clean_text(h1.group(0)) if h1 else clean_text(strip_chrome(page_html)), re.I)
        if m:
            iso = parse_date(m.group(1), (to_date(pub).year if pub else date.today().year))
            if iso and not (pub and (to_date(iso) - to_date(pub)).days < -1):
                deadline, deadline_src = iso, "sottotitolo della pagina: " + m.group(0)
    return {
        "text": text,
        "post_type": analyze_post_content(text),
        "published": pub or "",
        "published_src": pub_src,
        "deadline": deadline,
        "deadline_src": deadline_src,
        "doc_url": (extract_doc_url(main_html, link) or extract_doc_url(page_html, link)
                    or (extract_image_urls(main_html, link) or [""])[0]),
        "doc_urls": extract_doc_urls(main_html, link) or extract_doc_urls(page_html, link),
        "img_urls": extract_image_urls(main_html, link),
        "link_urls": extract_followup_links(main_html, link, title=_page_title(main_html, page_html)),
        "platform_links": platform_links(page_html, link),
        "email": extract_email(text),
        "html": main_html[:20000],
        "page_title": title_from_html(page_html),
        "lead": find_lead(page_html, text[:1500]),
    }


def _open_bytes(url, limit, context=None):
    # Si chiede la versione compressa: l'elenco condiviso passa da ~1 MB a circa un quinto.
    if not robots_allowed(url):
        raise RobotsDisallowed(url)
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})
    with urlopen(req, timeout=10, context=context) as resp:
        data = resp.read(limit)
        if resp.headers.get("Content-Encoding", "").lower() == "gzip":
            import gzip
            data = gzip.decompress(data)
        return data


def fetch_bytes(url, limit=3_000_000):
    """Scarica un file (stesso criterio di fetch_url per i certificati incompleti)."""
    try:
        return _open_bytes(url, limit, ssl.create_default_context())
    except Exception as ex:
        reason = getattr(ex, "reason", ex)
        if isinstance(reason, ssl.SSLError) or "CERTIFICATE" in str(ex).upper():
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            return _open_bytes(url, limit, ctx)
        raise


# Lettura del testo da immagini e PDF scansionati (OCR). Solo sul server (GitHub Actions: tesseract + poppler-utils)
# e solo se INTERPELLI_OCR=1: l'app sul telefono non la usa mai. I PDF con testo normale non passano da qui.
OCR_BUDGET = {"left": int(os.environ.get("OCR_MAX", "80"))}       # documenti letti con l'OCR per esecuzione
OCR_STATE = {"lang": None}
OCR_FOUND = set()                  # avvisi la cui scadenza è stata letta con l'OCR (da far verificare)
_ocr_lock = threading.Lock()


def ocr_available():
    if os.environ.get("INTERPELLI_OCR") != "1":
        return False
    if OCR_STATE["lang"] is None:
        OCR_STATE["lang"] = ""
        try:
            import shutil
            import subprocess
            if shutil.which("tesseract"):
                langs = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True,
                                       timeout=20).stdout.split()
                OCR_STATE["lang"] = "ita+eng" if "ita" in langs and "eng" in langs else (
                    "ita" if "ita" in langs else "eng")
        except Exception:
            OCR_STATE["lang"] = ""
    return bool(OCR_STATE["lang"])


def ocr_bytes(data, kind="img", max_pages=3):
    """Testo letto con tesseract da un'immagine (kind='img') o dalle prime pagine di un PDF (kind='pdf'); '' se non si può."""
    if not ocr_available():
        return ""
    with _ocr_lock:
        if OCR_BUDGET["left"] <= 0:
            return ""
        OCR_BUDGET["left"] -= 1
    import glob
    import subprocess
    import tempfile
    try:
        with tempfile.TemporaryDirectory() as d:
            if kind == "pdf":
                f = os.path.join(d, "a.pdf")
                with open(f, "wb") as fh:
                    fh.write(data)
                subprocess.run(["pdftoppm", "-r", "150", "-f", "1", "-l", str(max_pages), "-png", f,
                                os.path.join(d, "p")], capture_output=True, timeout=120)
                pics = sorted(glob.glob(os.path.join(d, "p*.png")))
            else:
                f = os.path.join(d, "a.png" if data[:4] == b"\x89PNG" else "a.jpg")
                with open(f, "wb") as fh:
                    fh.write(data)
                pics = [f]
            out = []
            for pic in pics:
                r = subprocess.run(["tesseract", pic, "stdout", "-l", OCR_STATE["lang"], "--psm", "3"],
                                   capture_output=True, timeout=120)
                out.append(r.stdout.decode("utf-8", "replace"))
        return re.sub(r"\s+", " ", " ".join(out)).strip()[:12000]
    except Exception:
        return ""


def doc_text(url, max_chars=12000):
    return doc_text_ex(url, max_chars)[0]


def doc_text_ex(url, max_chars=12000, force_ocr=False, data=None):
    """Testo dell'allegato (PDF, Word .docx o OpenDocument .odt) per cercare scadenza ed email che non stanno nella
    pagina. '' se non si legge. I PDF si leggono con pypdf se è disponibile; gli altri con la sola libreria standard.
    Il tipo si riconosce dal contenuto, non solo dal nome (molti siti scrivono indirizzi senza estensione)."""
    import io
    if data is None:
        try:
            data = fetch_bytes(url, 8_000_000)
        except Exception:
            return "", False
    try:
        if data[:4] == b"%PDF":
            text = ""
            try:
                from pypdf import PdfReader
                reader = PdfReader(io.BytesIO(data))
                out = []
                for page in reader.pages[:8]:
                    out.append(page.extract_text() or "")
                    if sum(len(x) for x in out) > max_chars:
                        break
                text = re.sub(r"\s+", " ", " ".join(out))[:max_chars]
            except Exception:
                pass
            if force_ocr or len(text.strip()) < 40:       # PDF scansionato (o con solo un timbro di testo): si legge con l'OCR
                scanned = ocr_bytes(data, "pdf")
                if scanned:
                    return scanned[:max_chars], True
            return text, False
        if data[:4] == b"\x89PNG" or data[:3] == b"\xff\xd8\xff":
            txt = ocr_bytes(data, "img")                  # immagine (locandina, foto di un avviso)
            return txt[:max_chars], bool(txt)
        if data[:2] == b"PK":
            import zipfile
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names = z.namelist()
                if "word/document.xml" in names:
                    xml = z.read("word/document.xml").decode("utf-8", "replace")
                    xml = re.sub(r"</w:p>", "\n", xml)
                elif "content.xml" in names:
                    xml = z.read("content.xml").decode("utf-8", "replace")
                    xml = re.sub(r"</text:p>", "\n", xml)
                else:
                    return "", False
            return clean_text(re.sub(r"<[^>]+>", "", xml))[:max_chars], False
    except Exception:
        return "", False
    return "", False


def enrich_from_doc(info):
    """Se la pagina non dice la scadenza (o l'email), la cerca negli allegati: prova tutti (fino a 4), perché spesso
    il primo è il modulo di domanda e la scadenza sta nella lettera dell'ufficio."""
    try:
        if info is None or not (info.get("doc_url") or info.get("doc_urls") or info.get("img_urls")
                                or info.get("link_urls")):
            return info
        if info.get("deadline") and info.get("email"):
            return info
        urls = list(dict.fromkeys(([info["doc_url"]] if info.get("doc_url") else []) + list(info.get("doc_urls") or [])))
        # le immagini si leggono per ultime (l'OCR è più lento e meno preciso) e solo se manca la scadenza
        imgs = [u for u in (info.get("img_urls") or []) if u not in urls] if (ocr_available() and not info.get("deadline")) else []
        for url in urls[:4] + imgs[:3]:
            txt, via_ocr = doc_text_ex(url)
            if (not info.get("deadline") and not via_ocr and ocr_available()
                    and not re.search(r"\.(?:docx|odt|doc)(?:[/?#&]|$)", url, re.I)):
                # PDF «timbrati» o protocollati: hanno un po' di testo (il timbro) ma l'avviso vero è una scansione.
                # Se nel testo non si trova nessuna scadenza, si prova a leggere le pagine come immagine.
                if not (txt and find_deadline(txt, info.get("published") or None)[0]):
                    txt2, via2 = doc_text_ex(url, force_ocr=True)
                    if txt2:
                        txt, via_ocr = (txt + " " + txt2).strip(), via2
            if not txt:
                continue
            if not info.get("deadline"):
                dl, src = find_deadline(txt, info.get("published") or None)
                if dl:
                    info["deadline"], info["deadline_src"] = dl, "allegato"
                    if via_ocr:
                        info["deadline_src"], info["ocr"] = "immagine (letta con OCR)", True
            if not info.get("email"):
                info["email"] = extract_email(txt)
            if len(info.get("text", "")) < 200:
                info["text"] = (info.get("text", "") + " " + txt[:3000]).strip()
                info["post_type"] = analyze_post_content(info["text"]) if info.get("post_type") in (
                    "Non specificato", "Posto Ordinario / Altro") else info["post_type"]
            if info.get("deadline") and info.get("email"):
                break
        # la scadenza non c'è né nella pagina né negli allegati: l'avviso rimanda a un'altra pagina (es. il sito della
        # scuola) che contiene il testo o il PDF. Si segue un solo salto (follow=False evita i giri a catena).
        if not info.get("deadline") and info.get("link_urls"):
            for u in info["link_urls"][:2]:
                sub = fetch_page_details(u, info.get("published") or None, follow=False, hint=info.get("text", ""))
                if not sub:
                    continue
                if not sub.get("deadline"):              # pagina di servizio della scuola: il bottone «Compila» porta ad Axios/Nuvola/Argo
                    for pl in (sub.get("platform_links") or [])[:2]:
                        sub2 = fetch_page_details(pl, info.get("published") or None, follow=False,
                                                  hint=(info.get("text", "") + " " + sub.get("text", ""))[:600])
                        if sub2 and sub2.get("deadline"):
                            sub["deadline"] = sub2["deadline"]
                            sub["deadline_src"] = (sub2.get("deadline_src") or "piattaforma")
                            break
                if not info.get("doc_url"):
                    info["doc_url"] = sub.get("doc_url") or u
                if not info.get("email") and sub.get("email"):
                    info["email"] = sub["email"]
                if sub.get("deadline"):
                    info["deadline"] = sub["deadline"]
                    info["deadline_src"] = "pagina collegata: " + (sub.get("deadline_src") or "")[:80]
                    if sub.get("ocr"):
                        info["ocr"] = True
                    break
    except Exception:
        pass
    return info


# Elenco già pronto: l'automazione su GitHub legge le fonti ogni 30 minuti e pubblica interpelli.json (ramo «dati»).
# Scaricare quel file è molto più veloce che leggere decine di siti, e funziona anche quando l'app è chiusa.
SHARED_URL = "https://raw.githubusercontent.com/loristeky/Interpelli-Docenti-e-ATA/dati/interpelli.json"
SHARED_RECENT_URL = "https://raw.githubusercontent.com/loristeky/Interpelli-Docenti-e-ATA/dati/recenti.json"   # solo gli ultimi 7 giorni
INSERT_SQL = """INSERT INTO interpelli (title, url, region, source, target, published, deadline, cdc, post_type, doc_url, email)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET title=excluded.title, target=excluded.target,
                published=excluded.published,
                deadline=CASE WHEN excluded.deadline IS NOT NULL THEN excluded.deadline
                              WHEN excluded.published = '' OR interpelli.deadline IS NULL THEN interpelli.deadline
                              WHEN substr(interpelli.deadline, 1, 10) >= date(excluded.published, '-1 day')
                                   THEN interpelli.deadline
                              ELSE NULL END,
                post_type=excluded.post_type, doc_url=excluded.doc_url,
                email=CASE WHEN excluded.email != '' THEN excluded.email ELSE interpelli.email END"""


SHARED_INFO = {"age_min": None, "ocr": set()}


def load_shared(conn, known, recent=False):
    """Scarica l'elenco pronto e lo salva. Restituisce la lista degli avvisi NUOVI (righe), o None se non disponibile."""
    try:
        data = json.loads(fetch_bytes(SHARED_RECENT_URL if recent else SHARED_URL, 12_000_000).decode("utf-8"))
        rows = [r for r in data.get("righe", []) if isinstance(r, list) and len(r) == 11 and isinstance(r[1], str)]
        SHARED_INFO["ocr"] = {u for u in (data.get("ocr") or []) if isinstance(u, str)}
        durate = {u: v for u, v in (data.get("durate") or {}).items() if isinstance(u, str) and isinstance(v, str)}
        try:
            ts = datetime.strptime(data.get("aggiornato", ""), "%Y-%m-%dT%H:%M:%SZ")
            SHARED_INFO["age_min"] = (datetime.utcnow() - ts).total_seconds() / 60
        except ValueError:
            SHARED_INFO["age_min"] = None
    except Exception:
        return None
    new = []
    for r in rows:
        try:
            conn.execute(INSERT_SQL, [x if x is not None else None for x in r])
            if r[1] not in known:
                new.append(r)
            known.add(r[1])
        except sqlite3.Error:
            pass
    try:
        conn.executemany("INSERT OR REPLACE INTO durate (url, valore) VALUES (?, ?)", list(durate.items()))
    except sqlite3.Error:
        pass
    conn.commit()
    refresh_durate(conn)
    SHARED_INFO["ocr"] |= set(fix_trento_deadlines(conn))
    fix_classification(conn)
    fix_future_published(conn)
    fix_old_published(conn)
    fix_impossible_dates(conn)
    return new


# ---- Durata dell'incarico: inizio, fine, ore settimanali --------------------------------------------------------------
DURATA_CAND_RE = re.compile(r"candidatur|domand[ae]|istanz|presentazion|invio|disponibilit|manifestazion|iscrizion|"
                            r"scadenz|entro|termine per|pervenir|trasmett", re.I)
DURATA_ISO_RE = re.compile(r"(20\d\d)-(\d{2})-(\d{2})\s*(?:-|–|al|a)\s*(20\d\d)-(\d{2})-(\d{2})")
_DUR_DATE = rf"(?:{DATE_ANY}|\d{{1,2}}\s?[\/.]\s?\d{{1,2}}(?![\d\/.]))"
DURATA_RANGE_RE = re.compile(
    rf"\bdal(?:l[’']|l)?\s*({_DUR_DATE})\s*(?:al(?:l[’']|l)?|fino\s+al(?:l[’']|l)?|-|–)\s*({DATE_ANY})", re.I)
DURATA_UNTIL_RE = re.compile(rf"\bfino\s+al(?:l[’']|l)?\s*({DATE_ANY})", re.I)
DURATA_UNTIL_WORDS_RE = re.compile(r"fino\s+al\s+termine\s+(?:delle\s+attivit[àa]\s+didattiche|delle\s+lezioni|"
                                   r"dell[’']anno\s+scolastico)", re.I)
DURATA_HOURS_RES = (
    re.compile(r"\b(\d{1,2})\s*(?:\+\s*\d{1,2}\s*)?ore\s+(?:settimanali|di\s+cattedra|di\s+lezione|frontali)", re.I),
    re.compile(r"(?:cattedra|orario|ore\s+settimanali|spezzone|posto)\s*(?:orario|di)?\s*(?:di|da|:)?\s*(\d{1,2})\s*ore\b", re.I),
    re.compile(r"\(\s*(\d{1,2})\s*ore\s*\)", re.I),
    re.compile(r"\bdurata\s*:?\s*(\d{1,2})\s*ore\b", re.I),
    re.compile(r"\bore\s+settimanali\s*:?\s*(\d{1,2})\b", re.I),
)


def _same_sentence_before(t, pos):
    """Le (al massimo) 70 caratteri prima di pos, ma solo dentro la stessa frase."""
    before = t[max(0, pos - 70):pos]
    parts = re.split(r"[.;:]\s+(?=[A-ZÀ-Ù])", before)
    return parts[-1]


def _date_in_text(txt, ref_year=None):
    """'7/1/2027', '7 gennaio 2027', '18.11' -> 'AAAA-MM-GG' (anno mancante: ref_year)."""
    m = re.match(r"(\d{1,2})\s?[\/\-.]\s?(\d{1,2})(?:\s?[\/\-.]\s?(\d{4}|\d{2}))?$", txt.strip())
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
    else:
        m = re.match(rf"(\d{{1,2}})\s?(?:°|º)?\s+({_MESI_RE})\b\.?(?:\s*,?\s*(\d{{4}}|\d{{2}}))?$", txt.strip(), re.I)
        if not m:
            return None, False
        d, mo, y = int(m.group(1)), MESI_IT[m.group(2).lower()], m.group(3)
    if y is None:
        return (_mk(ref_year, mo, d) if ref_year else None), True
    y = int(y)
    return _mk(y + 2000 if y < 100 else y, mo, d), False


def extract_duration(text, published=None):
    """Dal testo di un avviso: (inizio, fine, ore) come ('AAAA-MM-GG' o '', 'AAAA-MM-GG' o '', ore o 0). Prudente: se un
    periodo è accanto a parole da candidature/scadenze non si usa; date impossibili si scartano."""
    t = re.sub(r"\s+", " ", text or "")
    today = date.today()
    start = end = ""
    for m in DURATA_ISO_RE.finditer(t):
        a = _mk(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        b = _mk(int(m.group(4)), int(m.group(5)), int(m.group(6)))
        if a and b:
            start, end = a, b
            break
    if not end:
        for m in DURATA_RANGE_RE.finditer(t):
            if DURATA_CAND_RE.search(_same_sentence_before(t, m.start())):
                continue
            b, _ = _date_in_text(m.group(2))
            if not b:
                continue
            a, missing_year = _date_in_text(m.group(1), int(b[:4]))
            if a and missing_year and a > b:
                a, _ = _date_in_text(m.group(1), int(b[:4]) - 1)
            if a:
                start, end = a, b
                break
    if not end:
        for m in DURATA_UNTIL_RE.finditer(t):
            if DURATA_CAND_RE.search(_same_sentence_before(t, m.start())):
                continue
            ref = int((published or today.isoformat())[:4])
            b, missing = _date_in_text(m.group(1), ref)
            if b and missing and published and b < published[:10]:
                b, _ = _date_in_text(m.group(1), ref + 1)
            if b:
                end = b
                break
    if not end and DURATA_UNTIL_WORDS_RE.search(t):
        pub = (published or today.isoformat())[:10]
        y = int(pub[:4]) + (1 if int(pub[5:7]) >= 9 else 0)
        end = f"{y}-06-30"
    if start and end:
        try:
            span = (date.fromisoformat(end) - date.fromisoformat(start)).days
            if span < 0 or span > 450 or abs((date.fromisoformat(start) - today).days) > 400:
                start = end = ""
        except ValueError:
            start = end = ""
    elif end:
        try:
            if abs((date.fromisoformat(end) - today).days) > 450:
                end = ""
        except ValueError:
            end = ""
    hours = 0
    for rx in DURATA_HOURS_RES:
        for m in rx.finditer(t):
            if re.match(r"\s*[:.]\s*\d", t[m.end():m.end() + 4]):      # «ore 10:00» è un orario, non le ore di cattedra
                continue
            h = int(m.group(1))
            if 1 <= h <= 36:
                hours = h
                break
        if hours:
            break
    return start, end, hours


def pack_duration(start, end, hours):
    return f"{start}|{end}|{hours or ''}" if (start or end or hours) else ""


def fmt_duration(value):
    """'2027-01-07|2027-06-30|24' -> 'Incarico: dal 7 gen al 30 giu 2027 · 24 ore settimanali' (stringa vuota se niente)."""
    try:
        a, b, h = (str(value or "").split("|") + ["", "", ""])[:3]
    except Exception:
        return ""
    parts = []
    if a and b:
        parts.append(f"dal {fmt_date(a)} al {fmt_date(b)}")
    elif b:
        parts.append(f"fino al {fmt_date(b)}")
    elif a:
        parts.append(f"dal {fmt_date(a)}")
    if h:
        parts.append(f"{h} ore settimanali")
    return ("Incarico: " + " · ".join(parts)) if parts else ""


DURATE = {}                       # url -> 'inizio|fine|ore' (dall'elenco pubblicato dal server)


def refresh_durate(conn):
    try:
        DURATE.clear()
        DURATE.update({u: v for u, v in conn.execute("SELECT url, valore FROM durate")})
    except sqlite3.Error:
        pass



def reclassify(title, target, cdc):
    """(target, cdc) ricalcolati dal solo titolo: DSGA = ATA; classi dedotte dalle parole (primaria -> EEEE...)."""
    if DSGA_TITLE_RE.search(title or ""):
        return "ATA", ""
    codes = _codes_in(title or "")
    if codes and target == "ATA" and not ATA_TITLE_RE.search(title or ""):
        target = "DOCENTI"
    if codes:
        cdc = ", ".join(codes)
    return target, cdc


def fix_impossible_dates(conn):
    """Ripara gli avvisi già salvati con pubblicazione dopo la scadenza: se la distanza è fino a un anno l'avviso è stato
    riproposto dal sito e la pubblicazione è il giorno prima della scadenza; oltre un anno la scadenza è un testo
    estraneo e si toglie. Restituisce quante righe ha cambiato."""
    n = 0
    try:
        rows = conn.execute("SELECT url, published, deadline FROM interpelli WHERE deadline IS NOT NULL AND deadline != '' "
                            "AND published != '' AND substr(published, 1, 10) > substr(deadline, 1, 10)").fetchall()
        for url, pub, dl in rows:
            try:
                gap = (date.fromisoformat(pub[:10]) - date.fromisoformat(dl[:10])).days
            except ValueError:
                continue
            if gap <= 1:
                continue
            if gap <= 365:
                conn.execute("UPDATE interpelli SET published = ? WHERE url = ?",
                             ((date.fromisoformat(dl[:10]) - timedelta(days=1)).isoformat(), url))
            else:
                conn.execute("UPDATE interpelli SET deadline = NULL WHERE url = ?", (url,))
            n += 1
        if n:
            conn.commit()
    except sqlite3.Error:
        pass
    return n


def fix_old_published(conn):
    """Avvisi segnati come pubblicati oggi/ieri ma con una data più vecchia nell'indirizzo: si corregge la data."""
    n = 0
    try:
        recent = (date.today() - timedelta(days=2)).isoformat()
        for url, pub, doc in conn.execute("SELECT url, published, doc_url FROM interpelli WHERE published >= ?",
                                          (recent,)).fetchall():
            new = refine_published(pub, url, doc or "")
            if new != pub:
                conn.execute("UPDATE interpelli SET published = ? WHERE url = ?", (new, url))
                n += 1
        if n:
            conn.commit()
    except sqlite3.Error:
        pass
    return n


def fix_future_published(conn):
    """Corregge le date di pubblicazione nel futuro degli avvisi già salvati. Restituisce quante ne ha cambiate."""
    n = 0
    try:
        limit = (date.today() + timedelta(days=1)).isoformat()
        for url, pub, dl in conn.execute("SELECT url, published, deadline FROM interpelli WHERE published > ?",
                                         (limit,)).fetchall():
            new = sane_published(pub, url, dl)
            if new != pub:
                conn.execute("UPDATE interpelli SET published = ? WHERE url = ?", (new, url))
                n += 1
        if n:
            conn.commit()
    except sqlite3.Error:
        pass
    return n


def fix_classification(conn):
    """Ricalcola classe e destinatario degli avvisi già salvati (regole nuove). Restituisce quanti ne ha cambiati."""
    n = 0
    try:
        rows = conn.execute("SELECT url, title, target, cdc FROM interpelli").fetchall()
        for url, title, target, cdc in rows:
            t2, c2 = reclassify(title, target, cdc or "")
            if t2 != target or c2 != (cdc or ""):
                conn.execute("UPDATE interpelli SET target = ?, cdc = ? WHERE url = ?", (t2, c2, url))
                n += 1
        if n:
            conn.commit()
    except sqlite3.Error:
        pass
    return n


def trento_start_date(title):
    """Data di inizio incarico di un posto di Trento: sta nel titolo dopo « · » (prima data del periodo)."""
    m = re.search(r"·\s*(\d{4}-\d{2}-\d{2})", title or "")
    return m.group(1) if m else ""


def trento_assumed_deadline(published, title=None):
    """Posti del Trentino: la scadenza è il giorno di inizio incarico (da verificare, ⚠). Se la data di inizio manca,
    si assume il giorno prima della pubblicazione."""
    start = trento_start_date(title)
    if start:
        return start
    try:
        return (date.fromisoformat((published or "")[:10]) - timedelta(days=1)).isoformat()
    except ValueError:
        return ""


def fix_trento_deadlines(conn):
    """Allinea la scadenza degli avvisi di Trento già salvati al giorno di inizio incarico. Restituisce gli indirizzi cambiati."""
    changed = []
    try:
        rows = conn.execute("SELECT url, published, title, deadline FROM interpelli WHERE source = 'USP Trento'").fetchall()
        for url, pub, title, old in rows:
            dl = trento_assumed_deadline(pub, title)
            if dl and dl != (old or ""):
                conn.execute("UPDATE interpelli SET deadline = ? WHERE url = ?", (dl, url))
                changed.append(url)
        if changed:
            conn.commit()
    except sqlite3.Error:
        pass
    return changed


def recheck_deadlines(conn, tried, limit=40):
    """Riprova a trovare la scadenza (e la mail) degli avvisi già salvati che non l'hanno, leggendo l'allegato.
    `tried` = indirizzi già provati (non si riprova all'infinito). Restituisce quante scadenze ha trovato."""
    rows = conn.execute(
        "SELECT url, doc_url, published, email FROM interpelli "
        "WHERE (deadline IS NULL OR deadline = '') "
        "AND source NOT IN (" + ",".join("?" * len(NO_RECHECK_SOURCES)) + ") "
        "AND (published = '' OR published >= date('now', '-45 day')) ORDER BY published DESC LIMIT ?",
        tuple(sorted(NO_RECHECK_SOURCES)) + (limit * 3,)).fetchall()
    todo = [r for r in rows if r[0] not in tried][:limit]
    found = 0

    def work(r):
        info = {"doc_url": r[1], "published": r[2] or "", "email": r[3] or "", "deadline": None, "text": ""}
        info = enrich_from_doc(info)
        if info and not info.get("deadline") and not FILE_EXT_RE.search(r[0]):
            try:                              # l'allegato salvato non bastava: si riapre l'avviso e si provano tutti gli allegati
                again = fetch_page_details(r[0], r[2] or None)
                if again and again.get("deadline"):
                    info["deadline"] = again["deadline"]
                if again and again.get("email") and not info.get("email"):
                    info["email"] = again["email"]
            except Exception:
                pass
        return r[0], info

    with ThreadPoolExecutor(max_workers=6) as ex:
        for url, info in ex.map(work, todo):
            tried.add(url)
            if info and (info.get("deadline") or info.get("email")):
                conn.execute("UPDATE interpelli SET deadline = COALESCE(?, deadline), "
                             "email = CASE WHEN email IS NULL OR email = '' THEN ? ELSE email END WHERE url = ?",
                             (info.get("deadline"), info.get("email") or "", url))
                if info.get("deadline"):          # un avviso non esce dopo la sua scadenza
                    conn.execute("UPDATE interpelli SET published = substr(deadline, 1, 10) "
                                 "WHERE url = ? AND published > substr(deadline, 1, 10)", (url,))
                found += 1 if info.get("deadline") else 0
    conn.commit()
    return found


ARGO_ATTO_RE = re.compile(r"portaleargo\.it/albopretorio/online/?#/(?:\w+/atti/(?P<id1>\d+)|"
                          r"dettaglio-atto\?(?:[^#\s]*?&)?id=(?P<id2>\d+))", re.I)
ARGO_API = "https://generale.portaleargo.it/albopretorio/api/public/atti"


def argo_atto(link):
    """Albo Argo (web-app in JavaScript: la pagina in sé è vuota). I dati dell'avviso e l'elenco degli allegati stanno
    nell'interfaccia pubblica: {ARGO_API}/online/<id>. -> dict (data, titolo, allegati) oppure None."""
    m = ARGO_ATTO_RE.search(link or "")
    if not m:
        return None
    try:
        d = json.loads(fetch_url(f"{ARGO_API}/online/{m.group('id1') or m.group('id2')}"))
    except Exception:
        return None
    if not isinstance(d, dict):
        return None
    pub = parse_date(str(d.get("dataPubblicazione") or d.get("dataInserimento") or ""))
    atts = [(str(a.get("nome") or ""), a.get("uuid")) for a in (d.get("allegati") or []) if isinstance(a, dict) and a.get("uuid")]
    return {"published": pub or "", "title": clean_text(str(d.get("descrizione") or "")), "atts": atts}


def argo_file(uuid):
    """Contenuto di un allegato Argo: l'interfaccia risponde con un indirizzo temporaneo firmato (o con il file)."""
    try:
        raw = fetch_bytes(f"{ARGO_API}/allegati/{uuid}", 8_000_000)
    except Exception:
        return None
    if raw[:4] == b"%PDF" or raw[:2] == b"PK" or raw[:3] == b"\xff\xd8\xff" or raw[:4] == b"\x89PNG":
        return raw
    txt = raw.decode("utf-8", "replace")
    m = re.search(r'https?:(?:\\?/){2}[^"\s<>]+', txt)
    if not m:
        return None
    u = m.group(0).replace("\\/", "/").replace("\\u0026", "&").replace("&amp;", "&")
    try:
        return fetch_bytes(u, 8_000_000)
    except Exception:
        return None


NUVOLA_RE = re.compile(r"nuvola\.madisoft\.it/interpelli/(\w+)/(docenti|ata)/([0-9a-f\-]{36})", re.I)
NUVOLA_API = "https://nuvola.madisoft.it/api-public/amministrazione-digitale"


NUVOLA_LIST_RE = re.compile(r"nuvola\.madisoft\.it/interpelli/(\w+)/(docenti|ata)(?:/?$|[/?#])", re.I)
NUVOLA_WHY = {"last": ""}        # perché l'ultima lettura Nuvola non ha dato risultati (per il registro del server)


def _words(t):
    return {w for w in re.findall(r"[a-zàèéìòù0-9]{4,}", (t or "").lower())}


def _nuvola_when(v):
    mm = re.match(r"(\d{4}-\d{2}-\d{2})(?:T(\d{2}:\d{2}))?", str(v or ""))
    return (mm.group(1), mm.group(2) or "") if mm else ("", "")


def _nuvola_info(d):
    start, _ = _nuvola_when(d.get("dataOraInizioPresentazioneCandidature"))
    dl_day, dl_time = _nuvola_when(d.get("dataOraScadenzaPresentazioneCandidature"))
    title = clean_text(str(d.get("nome") or ""))
    deadline = (f"{dl_day} {dl_time}" if dl_time and dl_time != "00:00" else dl_day) or None
    ds, _ = _nuvola_when(d.get("dataInizioSupplenza"))
    de, _ = _nuvola_when(d.get("dataFineSupplenza"))
    try:
        ore = int(d.get("orarioCattedraOre") or 0)
        ore = ore if 1 <= ore <= 36 else 0
    except (TypeError, ValueError):
        ore = 0
    return {"text": title, "duration": pack_duration(ds, de, ore),
            "post_type": analyze_post_content(title + " " + str(d.get("classeDiConcorso") or "")),
            "published": start, "published_src": "piattaforma Nuvola" if start else "",
            "deadline": deadline, "deadline_src": "piattaforma Nuvola" if deadline else "",
            "doc_url": "", "email": "", "link_urls": [], "html": ""}


def nuvola_details(link, hint=""):
    """Interpelli su Nuvola (Madisoft): web-app in JavaScript. I dati (anche la scadenza di presentazione delle
    candidature, con l'ora) stanno nell'interfaccia pubblica. Se il link è quello dell'elenco della scuola (senza il
    codice del singolo avviso) si legge l'elenco e si sceglie l'avviso dal titolo (hint). None se non si riesce."""
    m = NUVOLA_RE.search(link or "")
    if not m:
        return nuvola_from_list(link, hint)
    school, kind, uid = m.group(1), m.group(2).lower(), m.group(3)
    try:
        raw = fetch_url(f"{NUVOLA_API}/{school}/interpelli-{'docente' if kind == 'docenti' else 'ata'}/{uid}")
        d = json.loads(raw)
    except Exception as ex:
        # l'indirizzo del singolo avviso non esiste: l'elenco della scuola (solo avvisi aperti) li contiene con il loro id
        info = nuvola_from_list(link, hint, uid)
        if info is None:
            NUVOLA_WHY["last"] = "avviso: " + short_error(ex) + " / " + NUVOLA_WHY["last"]
        return info
    if not isinstance(d, dict):
        NUVOLA_WHY["last"] = "avviso: risposta non valida " + str(raw)[:120].replace("\n", " ")
        return None
    info = _nuvola_info(d)
    if not info["deadline"]:
        NUVOLA_WHY["last"] = "avviso senza scadenza, campi: " + ",".join(list(d)[:14])
    return info


def nuvola_from_list(link, hint="", uid=""):
    m = NUVOLA_LIST_RE.search(link or "") or NUVOLA_RE.search(link or "")
    if not m:
        return None
    school, kind = m.group(1), m.group(2).lower()
    try:
        raw = fetch_url(f"{NUVOLA_API}/{school}/interpelli-{'docente' if kind == 'docenti' else 'ata'}")
        data = json.loads(raw)
    except Exception as ex:
        NUVOLA_WHY["last"] = "elenco: " + short_error(ex)
        return None
    if isinstance(data, dict):
        for k in ("data", "items", "results", "interpelli", "elenco"):
            if isinstance(data.get(k), list):
                data = data[k]
                break
    if not isinstance(data, list):
        NUVOLA_WHY["last"] = "elenco: risposta inattesa " + str(raw)[:120].replace("\n", " ")
        return None
    items = [x for x in data if isinstance(x, dict)]
    if uid:
        for x in items:
            if str(x.get("id") or "").lower() == uid.lower():
                return _nuvola_info(x)
        NUVOLA_WHY["last"] = f"elenco: {len(items)} avvisi aperti, il codice {uid[:8]}… non c'è (avviso chiuso?)"
        return None
    hw = _words(hint)
    best, score = None, 0
    for x in items:
        w = _words(str(x.get("nome") or "") + " " + str(x.get("classeDiConcorso") or ""))
        sc = len(hw & w)
        if sc > score:
            best, score = x, sc
    if not best and len(items) == 1:
        best = items[0]
    if not best or score < 2 and len(items) != 1:
        NUVOLA_WHY["last"] = f"elenco: {len(items)} avvisi, nessuno riconosciuto dal titolo; campi: " + ",".join(list(items[0])[:14] if items else [])
        return None
    return _nuvola_info(best)


AXIOS_RE = re.compile(r"axioscloud\.it/Pages/Interpelli", re.I)
AXIOS_DT_RE = re.compile(r"(\d{2})/(\d{2})/(\d{4})\s+(\d{2}:\d{2})")
FETCH_WHY = {}                   # indirizzo -> perché la pagina non si è potuta leggere (registro del server)
AXIOS_WHY = {"last": ""}         # perché l'ultima lettura Axios non ha dato risultati (per il registro del server)


def axios_fetch(link):
    """Axios carica la tabella con una seconda richiesta (INT_Ajax_Get.aspx?Action=INT_DASHBOARD) che riconosce la
    scuola dal cookie di sessione dato aprendo la pagina col «cid». Si fa lo stesso: prima la pagina, poi la tabella,
    con lo stesso cookie. Restituisce l'HTML della tabella, o quello della pagina se la seconda richiesta fallisce."""
    import http.cookiejar
    from urllib.request import build_opener, HTTPCookieProcessor, HTTPSHandler
    base = link.split("?")[0].rsplit("/", 1)[0]
    last = None
    for ctx in (ssl.create_default_context(), ssl._create_unverified_context()):
        try:
            jar = http.cookiejar.CookieJar()
            op = build_opener(HTTPCookieProcessor(jar), HTTPSHandler(context=ctx))
            op.addheaders = [("User-Agent", USER_AGENT), ("Accept-Language", "it-IT,it;q=0.9")]
            with op.open(link, timeout=12) as r:
                page = r.read(2_000_000).decode("utf-8", "replace")
            try:
                req = Request(f"{base}/INT_Ajax_Get.aspx?Action=INT_DASHBOARD&_={int(time.time() * 1000)}",
                              headers={"User-Agent": USER_AGENT, "Referer": link, "X-Requested-With": "XMLHttpRequest",
                                       "Accept": "text/html, */*; q=0.01"})
                with op.open(req, timeout=12) as r:
                    ajax = r.read(2_000_000).decode("utf-8", "replace")
                AXIOS_WHY["cookie"] = len(list(jar))
                AXIOS_WHY["ajax"] = clean_text(ajax)[:160]
                AXIOS_WHY["azioni"] = sorted(set(re.findall(r"Action=(\w+)", page)))[:6]
                if "<tbody" in ajax.lower() and AXIOS_DT_RE.search(ajax):
                    return ajax
            except Exception as ex:
                AXIOS_WHY["last"] = "tabella non scaricata: " + short_error(ex)
            return page
        except Exception as ex:
            last = ex
    raise last


def axios_details(link, hint=""):
    """Interpelli su Axios (serviziweb.axioscloud.it): la pagina è una tabella con data di pubblicazione e
    «Periodo validità» (inizio e FINE, con l'ora). Se la pagina ha più righe sceglie quella il cui oggetto somiglia
    al testo dell'avviso (hint). None se la tabella non si legge (pagina caricata dal browser) o non si capisce quale."""
    if not AXIOS_RE.search(link or ""):
        return None
    try:
        page_html = axios_fetch(link)
    except Exception as ex:
        AXIOS_WHY["last"] = "pagina non raggiungibile: " + short_error(ex)
        return None
    rows = []
    for tr in re.findall(r"<tr\b.*?</tr>", page_html, re.I | re.S):
        dts = AXIOS_DT_RE.findall(clean_text(tr))
        if len(dts) < 3:
            continue
        cells = [clean_text(c) for c in re.findall(r"<t[dh]\b.*?</t[dh]>", tr, re.I | re.S)]
        title = max(cells, key=len) if cells else ""
        iso = lambda x: f"{x[2]}-{x[1]}-{x[0]}"
        rows.append({"title": title, "pub": iso(dts[0]), "end": f"{iso(dts[-1])} {dts[-1][3]}"})
    if not rows:
        AXIOS_WHY["last"] = (f"nessuna riga con date nella tabella (pagina di {len(page_html)} caratteri, "
                             f"«Periodo validit» {'sì' if 'alidit' in page_html else 'no'}, cookie {AXIOS_WHY.get('cookie')}, "
                             f"azioni nella pagina {AXIOS_WHY.get('azioni')}, risposta «{AXIOS_WHY.get('ajax')}», "
                             f"{len(AXIOS_DT_RE.findall(page_html))} date con ora)")
        return None
    pick = None
    if len(rows) == 1:
        pick = rows[0]
    else:
        words = lambda t: {w for w in re.findall(r"[a-zàèéìòù0-9]{4,}", (t or "").lower())}
        hw = words(hint)
        best, score = None, 0.0
        for r in rows:
            tw = words(r["title"])
            sc = len(tw & hw) / len(tw) if tw else 0
            if sc > score:
                best, score = r, sc
        if best and score >= 0.6:
            pick = best
    if not pick:
        AXIOS_WHY["last"] = f"{len(rows)} righe e nessuna somiglia all'avviso"
        return None
    return {"text": pick["title"], "post_type": analyze_post_content(pick["title"]), "published": pick["pub"],
            "published_src": "piattaforma Axios", "deadline": pick["end"], "deadline_src": "piattaforma Axios",
            "doc_url": "", "email": "", "link_urls": [], "html": ""}


def argo_details(link):
    """Come analyze_page, ma per un avviso dell'albo Argo: data di pubblicazione dal JSON, scadenza dagli allegati
    (prima il PDF «timbro», poi gli altri; il modello di domanda per ultimo). None se non si riesce a leggere."""
    a = argo_atto(link)
    if a is None:
        return None
    info = {"text": a["title"], "post_type": analyze_post_content(a["title"]), "published": a["published"],
            "published_src": "albo online" if a["published"] else "", "deadline": None, "deadline_src": "",
            "doc_url": "", "email": "", "link_urls": [], "html": ""}

    def rank(x):
        n = x[0].lower()
        return (2 if "modell" in n or "domanda" in n else 0 if "timbro" in n else 1)
    for nome, uuid in sorted(a["atts"], key=rank)[:4]:
        data = argo_file(uuid)
        if not data:
            continue
        txt, via_ocr = doc_text_ex("", data=data)
        if not txt:
            continue
        if not info["deadline"]:
            dl, src = find_deadline(txt, info["published"] or None)
            if dl:
                info["deadline"], info["deadline_src"] = dl, "allegato"
                if via_ocr:
                    info["deadline_src"], info["ocr"] = "immagine (letta con OCR)", True
        if not info["email"]:
            info["email"] = extract_email(txt)
        if len(info["text"]) < 200:
            info["text"] = (info["text"] + " " + txt[:3000]).strip()
        if info["deadline"] and info["email"]:
            break
    return info


def fetch_page_details(link, rss_published=None, follow=True, hint=""):
    """Come analyze_page ma scaricando la pagina; None se non raggiungibile.
    follow=False: non segue i link verso altre pagine (usato per il salto successivo)."""
    if FILE_EXT_RE.search(link):
        return enrich_from_doc({"text": "", "post_type": "Non specificato", "published": rss_published or "",
                                "published_src": "elenco dell'ufficio" if rss_published else "", "deadline": None,
                                "deadline_src": "", "doc_url": link, "email": ""})
    if AXIOS_RE.search(link):
        info = axios_details(link, hint)
        if info is not None:
            return info
    if NUVOLA_RE.search(link) or NUVOLA_LIST_RE.search(link):
        info = nuvola_details(link, hint)
        if info is not None:
            return info
    if ARGO_ATTO_RE.search(link):
        info = argo_details(link)
        if info is not None:
            return info
    try:
        page = fetch_url(link)
        pause = 0
        while is_bot_wall(page) and HOST_GAP > 0 and pause < 2:      # sul server: si aspetta e si riprova con calma
            pause += 1
            time.sleep(6 * pause)
            page = fetch_url(link)
        if is_bot_wall(page):
            FETCH_WHY[link] = "il sito mostra un controllo anti-robot (pagina non leggibile dal server)"
            return None
        info = analyze_page(page, link, rss_published)
        if not follow:
            info["link_urls"] = []
        info = enrich_from_doc(info)
        if info and info.get("ocr"):
            OCR_FOUND.add(link)
        return info
    except Exception as ex:
        FETCH_WHY[link] = short_error(ex)
        return None


def verify_interpello(url, rss_published=None, title=""):
    """Riapre l'avviso e rilegge date, profilo (docenti/ATA) e classe. None se la pagina non risponde."""
    info = fetch_page_details(url, rss_published)
    if info is None:
        return None
    heading = ""
    m = re.search(r"<h1\b[^>]*>(.*?)</h1>", info.get("html", ""), re.I | re.S)
    if m:
        heading = clean_text(m.group(1))
    info["heading"] = heading
    info["not_interpello"] = is_not_interpello(title) or is_not_interpello(heading)
    info["target"] = detect_target(title or heading, info["text"])
    info["cdc"] = detect_cdc(title or heading, info["text"])
    return info


def get_page_url(base_url, page_num):
    if page_num == 1:
        return base_url
    if base_url.endswith("/feed/"):
        return f"{base_url[:-6]}/page/{page_num}/feed/"
    if "paged=" in base_url or "page=" in base_url:
        return re.sub(r'(paged|page)=\d+', f'\\1={page_num}', base_url)
    elif "?" in base_url:
        return f"{base_url}&paged={page_num}"
    else:
        if base_url.endswith("/"):
            return f"{base_url}page/{page_num}/"
        return f"{base_url}?paged={page_num}"


NOTICE_LINK_RE = re.compile(r"\b(?:interpell\w*|interp\b\.?|supplenz\w*|avvis\w*|graduatori\w*|docent\w*|ata|dsga|"
                            r"collaborator\w*|assistent\w*|disponibilit\w*)\b", re.I)


SOURCE_LOG = {}          # nome fonte -> {"ok", "found", "new", "err"} dell'ultimo aggiornamento


def short_error(ex):
    code = getattr(ex, "code", None)
    if code:
        return f"errore HTTP {code}"
    reason = getattr(ex, "reason", None) or ex
    text = str(reason).strip() or type(ex).__name__
    return text[:70]


def log_source(name, ok=None, found=0, new=0, err=""):
    e = SOURCE_LOG.setdefault(name, {"ok": False, "found": 0, "new": 0, "err": ""})
    if ok:
        e["ok"], e["err"] = True, ""
    elif err and not e["ok"]:
        e["err"] = err
    e["found"] += found
    e["new"] += new


# Ricerca «in profondità»: oltre alle pagine degli interpelli si guarda anche il resto del sito di ogni ufficio
# (home, feed delle notizie, comunicazioni, avvisi) e si tengono solo gli avvisi che parlano di interpelli.
INTERPELLO_RE = re.compile(r"interpell\w*|\binterp\b\.?|ricerca\s+(?:di\s+)?supplent\w*|\bmad\b\s+urgent\w*", re.I)
GENERAL_FEED_RE = re.compile(
    INTERPELLO_RE.pattern + r"|disponibilit\w*[^.]{0,80}(?:supplenz\w*|cattedr\w*|\bposti?\b|\bore\b)|"
    r"(?:supplenz\w*|convocazion\w*)[^.]{0,60}(?:da\s+gps|graduatori\w*|docent\w*|classe\s+di\s+concorso)|"
    r"\bmad\b|messa\s+a\s+disposizione", re.I)
DEEP_PATHS = ("", "feed/", "category/notizie/", "category/comunicazioni/", "category/avvisi/")
MULTI_UFFICIO = ("istruzionepiemonte.it", "toscana.istruzione.it", "toscana-istruzione.it", "mim.gov.it")


def deep_pages(regions_sources):
    """[(regione, nome ufficio, indirizzo)] delle pagine di notizie dei siti degli uffici, ricavate dalle fonti."""
    out, seen = [], set()
    for region, sources in regions_sources:
        for src in sources:
            name, url = src[0], src[1]
            u = urlparse(url)
            if u.scheme not in ("http", "https") or not u.netloc:
                continue
            seg = [x for x in u.path.split("/") if x]
            prefix = ""
            if seg and any(u.netloc.lower().endswith(h) for h in MULTI_UFFICIO) and seg[0] not in ("category", "tag", "web", "feed"):
                prefix = "/" + seg[0]
            base = f"{u.scheme}://{u.netloc}{prefix}/"
            if base in seen:
                continue
            seen.add(base)
            out += [(region, name, base + path) for path in DEEP_PATHS]
    return out


def _feed_items(text):
    """[(titolo, link, data)] da un feed RSS o Atom; [] se il testo non è un feed."""
    low = text.lower()
    items = []
    if "<rss" in low or "<feed" in low or "<channel" in low:
        try:
            root = ET.fromstring(text)
            for item in root.findall(".//item"):
                title = clean_text(item.findtext("title"))
                link = clean_text(item.findtext("link"))
                pub_date = clean_text(item.findtext("pubDate"))
                if title and link:
                    items.append((title, link, pub_date))

            for entry in root.findall(".//{http://www.w3.org/2005/Atom}entry"):
                title = clean_text(entry.findtext("{http://www.w3.org/2005/Atom}title"))
                link = ""
                link_el = entry.find("{http://www.w3.org/2005/Atom}link")
                if link_el is not None:
                    link = link_el.get("href", "")
                pub_date = clean_text(entry.findtext("{http://www.w3.org/2005/Atom}updated") or entry.findtext("{http://www.w3.org/2005/Atom}published"))
                if title and link:
                    items.append((title, link, pub_date))
        except Exception:
            pass
    return items


def _light_html(h):
    """Come strip_chrome ma senza togliere <header>: molti temi mettono il titolo di ogni articolo lì dentro."""
    h = re.sub(r'<(script|style|noscript)\b.*?</\1>', ' ', h, flags=re.I | re.S)
    for tag in ("nav", "footer", "aside"):
        h = re.sub(rf'<{tag}\b.*?</{tag}>', ' ', h, flags=re.I | re.S)
    return h


def _links_in(html_text, url):
    """[(titolo, indirizzo, data)] dei collegamenti agli avvisi in una pagina HTML."""
    out = []
    for href, txt in re.findall(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html_text, re.I | re.S):
        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        title = clean_text(txt)
        if len(title) >= 15 and NOTICE_LINK_RE.search(title):
            full_url = urljoin(url, href)
            date_match = re.search(r'/(\d{4})/(\d{2})/(\d{2})/', full_url)
            out.append((title, full_url, f"{date_match.group(1)}-{date_match.group(2)}-{date_match.group(3)}" if date_match else ""))
    return out


# Uffici che non pubblicano un avviso per ogni interpello ma uno solo, riassuntivo, con tutti gli interpelli dentro
# un PDF (es. Bergamo: «Interpelli per il conferimento di supplenza personale docente n. 72»). Dell'elenco si legge
# solo l'avviso più recente (i vecchi sono già superati) e ogni riga del PDF diventa un interpello.
DIGEST_SOURCES = {"USP Bergamo"}
TRENTO_PAGE = "https://www.vivoscuola.it/Lavora-con-noi/Quadri-di-disponibilita"
# Fonti il cui elenco non ha una scadenza da cercare riaprendo la pagina: non si riprovano
NO_RECHECK_SOURCES = DIGEST_SOURCES | {"USP Trento"}
# Home di un ufficio con ogni tipo di notizia (circolari, ATA, permessi...): si tengono solo gli avvisi che nel titolo
# hanno la parola «interpello/interpelli».
STRICT_INTERPELLO_SOURCES = {"USP Salerno"}
STRICT_INTERPELLO_RE = re.compile(r"interpell\w*", re.I)
SCHOOL_CODE_RE = re.compile(r"\b[A-Z]{2}[A-Z]{2}[0-9]{5}[0-9A-Z]\b")


def doc_full_text(url, max_pages=80):
    """Testo di un PDF (riga per riga) o '' se non si legge. Serve pypdf."""
    try:
        from pypdf import PdfReader
        import io
        reader = PdfReader(io.BytesIO(fetch_bytes(url, limit=25_000_000)))
        return "\n".join((pg.extract_text() or "") for pg in reader.pages[:max_pages])
    except Exception:
        return ""


DIGEST_ROW_RE = re.compile(r"(?<![A-Z0-9])([A-Z]{2}[A-Z]{2}[0-9]{5}[0-9A-Z])\s*-\s+")
DIGEST_DATE_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def _iso(d):
    try:
        return date(int(d[2]), int(d[1]), int(d[0])).isoformat()
    except ValueError:
        return None


def parse_digest_rows(text):
    """Tabella riassuntiva degli interpelli (Bergamo): una riga per interpello, con
    «CODICE - SCUOLA  CLASSE - DESCRIZIONE  sezione  ore  inizio  fine  scadenza  link avviso  [link candidature]».
    Restituisce [{codice, scuola, cdc, descrizione, ore, inizio, fine, scadenza, link, candidatura}]."""
    flat = re.sub(r"\s+", " ", text.replace("\xa0", " "))
    starts = list(DIGEST_ROW_RE.finditer(flat))
    rows = []
    for i, m in enumerate(starts):
        block = flat[m.end():(starts[i + 1].start() if i + 1 < len(starts) else len(flat))]
        # classe: la prima sigla «XXXX - » che sia una classe di concorso valida
        cm = None
        for c in re.finditer(r"(?<![A-Z0-9])([A-Z]{1,2}[0-9A-Z]{2,3})\s+-\s+", block):
            if _codes_in(c.group(1)) == [c.group(1)]:
                cm = c
                break
        if not cm:
            continue
        school = block[:cm.start()].strip(" -")
        rest = block[cm.end():]
        desc = re.split(r"\s+Interpell\w*\s+per\b|\s\d{1,2}\s*-\s*\d|\s\d{1,2}/\d{1,2}/\d{4}|https?://", rest, 1)[0].strip()
        dates = [_iso(d) for d in DIGEST_DATE_RE.findall(rest)]
        dates = [d for d in dates if d]
        urls = re.findall(r"https?://\S+", rest)
        ore = re.search(r"(\d{1,2})\s*ore\b", rest)
        rows.append({"codice": m.group(1), "scuola": school, "cdc": cm.group(1), "descrizione": desc,
                     "ore": ore.group(1) if ore else "",
                     "inizio": dates[-3] if len(dates) >= 3 else "", "fine": dates[-2] if len(dates) >= 3 else "",
                     "scadenza": dates[-1] if dates else None,
                     "link": urls[0] if urls else "", "candidatura": urls[1] if len(urls) > 1 else ""})
    return rows


def _unique_link(base, key, used):
    """Indirizzo unico per ogni riga di un elenco riassuntivo. Se il link porta già a un avviso preciso
    (web-app Argo «#/SG20955/atti/4759080») resta com'è; se è generico («#/?customerCode=…», «#/» o senza frammento) e
    la stessa scuola ha più interpelli, serve distinguerli senza rompere il link: si aggiunge «?ref=…» PRIMA del
    frammento (che le web-app ignorano), mai dentro il frammento (dove cambierebbe i parametri)."""
    if "#" not in base:
        return f"{base}#{key}"
    path, frag = base.split("#", 1)
    if re.search(r"/atti/|/\d{5,}", frag) and base not in used:
        return base
    sep = "&" if "?" in path else "?"
    return f"{path}{sep}ref={key}#{frag}"


def digest_number(title):
    """Numero d'ordine di un avviso riassuntivo («... n. 85» -> 85); 0 se non c'è. Solo 1-3 cifre."""
    m = re.search(r"\bn\.?\s*(\d{1,3})\b", title or "", re.I)
    return int(m.group(1)) if m else 0


def digest_items(region, source_name, item, known):
    """Righe-interpello dal PDF riassuntivo dell'avviso `item` = (titolo, link, data). None se non si riesce a leggere."""
    title, link, pub = item
    try:
        page = fetch_url(link)
    except Exception:
        return None
    # Allegati: «.pdf» ovunque nell'indirizzo (i siti con Liferay scrivono .../file.pdf/codice?versione=1) o cartella
    # «documents»; prima quelli che parlano di interpelli. Si prova a leggerli finché uno contiene la tabella.
    hrefs = [urljoin(link, html.unescape(h)) for h in re.findall(r'href=["\']([^"\']+)["\']', page, re.I)]
    cands = [h for h in dict.fromkeys(hrefs) if re.search(r"\.pdf(?:$|[/?#&])", h, re.I) or "/documents/" in h.lower()]
    cands.sort(key=lambda h: 0 if re.search(r"interpell|supplenz", h, re.I) else 1)
    rows, doc = [], ""
    for cand in cands[:5]:
        rows = parse_digest_rows(doc_full_text(cand))
        if rows:
            doc = cand
            break
    if not rows:
        return None
    published = parse_date(pub) or ""
    if not published:
        dm = re.search(r"\d{1,2}\s+(?:%s)\w*\s+\d{4}" % "|".join(MESI_IT), clean_text(page), re.I)
        published = (parse_date(dm.group(0)) if dm else "") or ""
    out, used = [], set()
    for r in rows:
        # indirizzo = avviso della scuola (si apre da lì); il frammento lo rende unico per scuola, classe e scadenza
        base = r["link"] or doc
        key = f"{r['codice']}-{r['cdc']}-{(r['scadenza'] or '').replace('-', '')}"
        url = _unique_link(base, key, used)
        used.add(url)
        if url in known:
            continue
        label = f"{r['scuola']} - {r['cdc']} {r['descrizione'].title()}" + (f" ({r['ore']} ore)" if r["ore"] else "")
        out.append((label, url, region, source_name, "DOCENTI", published, r["scadenza"], r["cdc"],
                    analyze_post_content(r["descrizione"]), r["candidatura"] or "",
                    f"{r['codice'].lower()}@istruzione.it"))
    return out


def _table_items(html_text, url):
    """Siti che elencano gli avvisi in una tabella (es. Latina: id, data, ufficio, nome atto...): il titolo non è un
    collegamento ma una cella, e il collegamento sta sul numero della riga. [(titolo, indirizzo, data)]."""
    out = []
    for row in re.findall(r"<tr\b.*?</tr>", html_text, re.I | re.S):
        cells = [clean_text(c) for c in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", row, re.I | re.S)]
        if len(cells) < 3:
            continue
        m = re.search(r'<a\b[^>]*href=["\']([^"\']+)["\']', row, re.I)
        if not m or m.group(1).startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        cands = [c for c in cells if len(c) >= 10 and NOTICE_LINK_RE.search(c)]
        if not cands:
            continue
        act = max(cands, key=len)
        d_idx = next((i for i, c in enumerate(cells) if re.fullmatch(r"\d{4}-\d{2}-\d{2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{4}", c)), None)
        school = cells[d_idx + 1] if d_idx is not None and d_idx + 1 < len(cells) and cells[d_idx + 1] != act else ""
        when = cells[d_idx] if d_idx is not None else ""
        title = f"{school} - {act}" if school and len(school) < 60 else act
        out.append((title, urljoin(url, re.sub(r'&amp;', '&', m.group(1))), when))
    return out


DATED_DESC_RE = re.compile(r"^\s*(classe\s+di\s+concorso|cdc|posto|profilo|sostegno|interpell)", re.I)


def _dated_list_items(html_text, url):
    """Elenchi dove il titolo è solo il nome della scuola e sotto c'è la descrizione, per esempio (USP Lecco):
        28 ottobre 2026 / «IC Civate» (collegamento) / «Classe di concorso ADEE».
    Si tiene un collegamento solo se subito dopo c'è una descrizione di quel tipo. [(titolo, indirizzo, data)]."""
    out = []
    anchors = list(re.finditer(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html_text, re.I | re.S))
    for i, m in enumerate(anchors):
        href = m.group(1)
        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        title = clean_text(m.group(2))
        if not (3 <= len(title) <= 120):
            continue
        nxt = anchors[i + 1].start() if i + 1 < len(anchors) else len(html_text)
        desc = clean_text(html_text[m.end():min(nxt, m.end() + 600)])
        desc = re.split(r"\s\d{1,2}\s+[A-Za-zàù]+\s+\d{4}", desc, 1)[0].strip()[:120]      # la data seguente è già di un altro avviso
        if not DATED_DESC_RE.match(desc):
            continue
        before = clean_text(html_text[max(0, m.start() - 400):m.start()])
        dm = re.findall(r"\d{1,2}\s+[A-Za-zàù]+\s+\d{4}", before)
        out.append((f"{title} - {desc}", urljoin(url, href.replace("&amp;", "&")), dm[-1] if dm else ""))
    return out


# ----------------------------------------------------------------------------
# Trento: «Quadri di disponibilità» di vivoscuola.it. La pagina è una tabella che si riempie con JavaScript: i dati
# arrivano da un indirizzo interno (DataTables lato server) che restituisce JSON. Sono posti disponibili, non avvisi con
# scadenza: ogni riga diventa un avviso senza scadenza che rimanda alla pagina dei quadri.
# ----------------------------------------------------------------------------
TRENTO_COLUMNS = "classe_concorso|tipo_posto|scuola|numero_ore_incarico|tipo_incarico|data_inizio_incarico|data_fine_incarico"
TRENTO_FILTERS = "scuola|classe_concorso|tipo_istituzione|tipo_incarico|tipo_posto|numero_ore_incarico|miurcode"
TRENTO_API = ("https://www.vivoscuola.it/facetsearch/datatable_search/quadro_disponibilita/"
              + quote(TRENTO_COLUMNS, safe="") + "/" + quote(TRENTO_FILTERS, safe="") + "/29192//false")


def trento_request_url(start=0, length=500):
    from urllib.parse import urlencode
    q = [("draw", "1")]
    for i in range(7):
        q += [(f"columns[{i}][data]", str(i)), (f"columns[{i}][name]", ""), (f"columns[{i}][searchable]", "true"),
              (f"columns[{i}][orderable]", "true"), (f"columns[{i}][search][value]", ""),
              (f"columns[{i}][search][regex]", "false")]
    q += [("order[0][column]", "0"), ("order[0][dir]", "asc"), ("start", str(start)), ("length", str(length)),
          ("search[value]", ""), ("search[regex]", "false")]
    q += [(k, "") for k in TRENTO_FILTERS.split("|")]
    return TRENTO_API + "?" + urlencode(q)


def fetch_xhr_json(url, referer):
    """Scarica una risposta JSON come farebbe la pagina (richiesta XHR), con gli stessi criteri sui certificati."""
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json, text/javascript, */*; q=0.01",
                                "X-Requested-With": "XMLHttpRequest", "Referer": referer})
    try:
        ctx = ssl.create_default_context()
        with urlopen(req, timeout=15, context=ctx) as resp:
            return json.loads(resp.read(8_000_000).decode("utf-8", "replace"))
    except ssl.SSLError:
        ctx = ssl.create_default_context()
        ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
        with urlopen(req, timeout=15, context=ctx) as resp:
            return json.loads(resp.read(8_000_000).decode("utf-8", "replace"))


def _cell(v):
    return clean_text(re.sub(r"<[^>]+>", " ", html.unescape(str(v if v is not None else "")))).strip()


TRENTO_DETAIL = "https://www.vivoscuola.it/seiimport/getworksdetails/"


def _trento_row_id(raw):
    """Numero che identifica il posto (serve per aprire la finestra di dettaglio): lo si cerca nei campi tipici
    (id, DT_RowId...) e, in mancanza, in un indirizzo «getworksdetails/N», in «data-id=N» o in un numero di 5-9 cifre."""
    if isinstance(raw, dict):
        for k, v in raw.items():
            if re.search(r"(?:^|_)(?:id|nid|rowid|work\w*)$", str(k), re.I) and re.fullmatch(r"\D{0,8}(\d{4,9})", str(v)):
                return re.search(r"(\d{4,9})", str(v)).group(1)
    dump = json.dumps(raw, ensure_ascii=False)
    for pat in (r"getworksdetails/(\d{4,9})", r"data-(?:id|work\w*|nid)=\\?[\"']?(\d{4,9})", r"\b(?:id|nid)=\\?[\"']?(\d{4,9})",
                r"\((\d{5,9})\)", r"(?<![\d/.:-])(\d{5,9})(?![\d/.:-])"):
        m = re.search(pat, dump)
        if m:
            return m.group(1)
    return ""


def _date_in(text):
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", text or "")
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = re.search(r"(\d{1,2})[/.](\d{1,2})[/.](\d{4})", text or "")
    return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}" if m else ""


def trento_published(detail):
    """«Data/ora richiesta pubblicazione» dalla finestra di dettaglio (JSON di forma non nota: si cerca la chiave o
    l'etichetta che parla di pubblicazione/richiesta e la data accanto)."""
    def walk(o):
        if isinstance(o, dict):
            label = any(isinstance(v, str) and re.search(r"richiesta.*pubblic|pubblic.*richiesta", v, re.I) for v in o.values())
            for k, v in o.items():
                if re.search(r"pubblic|richiesta", str(k), re.I) and isinstance(v, (str, int)) and _date_in(str(v)):
                    return _date_in(str(v))
                if label and isinstance(v, (str, int)) and not re.search(r"pubblic", str(v), re.I) and _date_in(str(v)):
                    return _date_in(str(v))
            for v in o.values():
                r = walk(v)
                if r:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = walk(v)
                if r:
                    return r
        return ""
    return walk(detail)


def trento_details(rid):
    """(data di pubblicazione, email, scadenza) dalla finestra di dettaglio di un posto; vuoti se non si leggono."""
    try:
        detail = fetch_xhr_json(TRENTO_DETAIL + rid, TRENTO_PAGE)
    except Exception:
        return "", "", ""
    text = clean_text(re.sub(r"<[^>]+>", " ", html.unescape(json.dumps(detail, ensure_ascii=False))))
    email = extract_email(text) or ""
    deadline, _src = find_deadline(text, trento_published(detail) or None)
    return trento_published(detail), email, deadline or ""


def trento_rows(payload):
    """Righe di una risposta DataTables: ogni riga = 7 celle (classe, tipo posto, scuola, ore, tipo incarico, inizio, fine)
    e, come ottavo elemento, l'id del posto per aprirne il dettaglio."""
    out = []
    for r in (payload.get("data") if isinstance(payload, dict) else None) or []:
        if isinstance(r, dict):
            keys = TRENTO_COLUMNS.split("|")
            cells = [r.get(str(i), r.get(keys[i], "")) for i in range(7)]
            if not any(cells):
                cells = list(r.values())[:7]
        elif isinstance(r, (list, tuple)):
            cells = list(r)[:7]
        else:
            continue
        cells = [_cell(c) for c in cells] + [""] * (7 - len(cells))
        if any(cells):
            out.append(cells + [_trento_row_id(r)])
    return out


def trento_items(region, source_name, known):
    import hashlib
    rows, start, total = [], 0, None
    for _ in range(12):                                           # fino a ~6000 righe
        payload = fetch_xhr_json(trento_request_url(start), TRENTO_PAGE)
        got = trento_rows(payload)
        rows += got
        total = payload.get("recordsFiltered", payload.get("recordsTotal")) if isinstance(payload, dict) else None
        start += len(got)
        if not got or (isinstance(total, int) and start >= total):
            break
    today = date.today().isoformat()
    fresh = []
    for row in rows:
        key = hashlib.sha1("|".join(row[:7]).encode("utf-8")).hexdigest()[:10]
        if f"{TRENTO_PAGE}#{key}" not in known:
            fresh.append(row)
    details = {}
    ids = [r[7] for r in fresh if r[7]][:400]                       # un tetto per esecuzione: il resto alla prossima
    if ids:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=8) as ex:
            details = dict(zip(ids, ex.map(trento_details, ids)))
    out = []
    for cdc_txt, tipo_posto, scuola, ore, tipo_inc, inizio, fine, rid in fresh:
        m = re.search(r"\b([A-Z]{1,2}-?\d{2,3}|[A-Z]{4})\b", cdc_txt)
        cdc = m.group(1).replace("-", "") if m else ""
        mm = re.fullmatch(r"([A-Z])(\d{2,3})", cdc)
        if mm:
            cdc = f"{mm.group(1)}{int(mm.group(2)):03d}"          # A28 -> A028 (come nel resto dell'app)
        key = hashlib.sha1("|".join((cdc_txt, tipo_posto, scuola, ore, tipo_inc, inizio, fine)).encode("utf-8")).hexdigest()[:10]
        url = f"{TRENTO_PAGE}#{key}"
        if url in known:
            continue
        desc = re.sub(r"^\s*[A-Z]{1,2}-?\d{2,3}\s*[-–:]?\s*|^\s*[A-Z]{4}\s*[-–:]?\s*", "", cdc_txt).strip()
        periodo = " - ".join(x for x in (parse_date(inizio) or inizio, parse_date(fine) or fine) if x)
        label = f"{scuola} - {cdc} {desc}".strip(" -") + (f" ({ore} ore)" if ore else "")
        if periodo:
            label += f" · {periodo}"
        pub, mail, dl = details.get(rid, ("", "", ""))
        # la scadenza è il giorno di inizio incarico (da verificare, ⚠); senza data di inizio, il giorno prima della pubblicazione
        dl = trento_assumed_deadline(pub or today, label)
        if dl:
            OCR_FOUND.add(url)
        out.append((label, url, region, source_name, "DOCENTI", pub or today, dl, cdc,
                    analyze_post_content(f"{tipo_posto} {tipo_inc} {desc}"), "", mail))
    return out, True



def parse_source_page(region, source_name, url, known, deep=False):
    """Scarica una pagina-fonte e restituisce (nuovi_interpelli, raggiungibile).

    Gli avvisi già presenti nel database (`known`) non vengono riscaricati:
    questo rende gli aggiornamenti successivi al primo molto più veloci.
    """
    items = []
    if "vivoscuola.it" in url and "Quadri-di-disponibilita" in url:        # Trento: i dati arrivano da un'API JSON
        if deep:
            return [], True
        try:
            return trento_items(region, source_name, known)
        except Exception as ex:
            log_source(source_name, err=short_error(ex))
            return [], False
    try:
        html_content = fetch_url(url)
    except Exception as ex:
        if not deep:                      # le pagine «provate» spesso non esistono: nessun errore da segnalare
            log_source(source_name, err=short_error(ex))
        return [], False

    lower_content = html_content.lower()
    items = _feed_items(html_content)

    # Portale USR Liguria: tabella con un link "interpello.php?id=N" per riga.
    if not items and "interpello.php" in lower_content:
        for row in re.findall(r'<tr\b.*?</tr>', html_content, re.I | re.S):
            m = re.search(r'href=["\']([^"\']*interpello\.php[^"\']*)["\']', row, re.I)
            if m:
                txt = clean_text(row)
                if len(txt) >= 10:
                    items.append(("Interpello " + txt[:140], urljoin(url, m.group(1)), ""))

    # Pagine che non sono feed: cerca i link agli avvisi nel corpo della pagina (senza menu né piè di pagina).
    # Se il feed ha già fornito gli avvisi, i link dentro le descrizioni non si contano.
    if not items:
        items = _links_in(strip_chrome(html_content), url)
    if not items:
        # Molti temi WordPress mettono il titolo di ogni articolo dentro <header>: si toglie solo ciò che sicuramente
        # non è contenuto (menu, piè di pagina, barre laterali).
        items = _links_in(_light_html(html_content), url)
    if not items:
        items = _table_items(html_content, url)
    if not items:
        items = _dated_list_items(strip_chrome(html_content), url)
    if not items and "<rss" not in lower_content and re.search(r"/(category|tag)/", url) and "feed" not in url:
        try:                                              # le categorie WordPress hanno quasi sempre un feed
            items = _feed_items(fetch_url(url.split("?")[0].rstrip("/") + "/feed/"))
        except Exception:
            pass

    if source_name in DIGEST_SOURCES:
        # La lista degli avvisi può stare dentro tag che altrove si scartano (header, aside): per queste fonti si guarda
        # in tutta la pagina, tenendo poi solo gli avvisi veri.
        items = list(dict.fromkeys(_links_in(html_content, url) + _links_in(_light_html(html_content), url) + items))
        # Dell'elenco interessano solo gli avvisi veri («Interpelli per il conferimento di supplenza ... n. 72»), non i
        # collegamenti alla pagina stessa (briciole di pane, menu laterale: «Interpelli Ricerca Supplenti»).
        own = url.rstrip("/").lower()
        items = [it for it in items if it[1].rstrip("/").lower() != own and len(it[0]) > 30
                 and re.search(r"\bn\.?\s*\d+|conferimento", it[0], re.I)]
        if deep or not items:
            return [], True                               # gli avvisi riassuntivi si leggono solo dalla fonte principale
        # Solo l'avviso più recente (numero più alto; a parità, il primo della pagina): i precedenti sono già superati.
        # Si prende il PRIMO avviso numerato nell'ordine della pagina (il più recente sta in cima). Non si ordina per
        # numero: la numerazione riparte ogni anno e in fondo alla pagina ci sono avvisi vecchi con numeri più alti
        # (es. n. 217 di anni fa contro n. 85 di oggi). Se il primo non ha righe leggibili, si prova col successivo.
        items = [it for it in items if digest_number(it[0])]
        rows = None
        for cand in items[:3]:
            got = digest_items(region, source_name, cand, known)
            if got:
                rows = got
                break
            if got is not None and rows is None:
                rows = got
        if rows is not None:
            log_source(source_name, ok=True, found=len(rows), new=len(rows))
            return rows, True
        items = items[:1]                                 # PDF non leggibile: almeno l'ultimo avviso, come avviso unico

    if source_name in STRICT_INTERPELLO_SOURCES:
        # l'elenco può stare in parti della pagina che altrove si scartano: si guarda in tutta la pagina
        own = url.rstrip("/").lower()
        items = list(dict.fromkeys(_links_in(html_content, url) + _links_in(_light_html(html_content), url) + items))
        items = [it for it in items if STRICT_INTERPELLO_RE.search(it[0]) and it[1].rstrip("/").lower() != own]
    elif deep:
        items = [it for it in items if INTERPELLO_RE.search(it[0])]
    elif source_name not in DIGEST_SOURCES and "interpell" not in url.lower():
        # Fonte «generica» (feed o home di tutto il sito, es. USP Foggia): pubblica anche circolari, concorsi, mobilità...
        # Si tengono solo gli avvisi che parlano di interpelli o di disponibilità di supplenze.
        items = [it for it in items if GENERAL_FEED_RE.search(it[0])]
    results = []
    seen_links = set()
    for title, link, pub_date in items:
        if link in seen_links or link in known:
            continue
        seen_links.add(link)

        if is_not_interpello(title):          # es. "Bollettino nomine": non è un interpello
            continue
        if is_index_page(link, title):        # pagina-elenco del sito, non un avviso
            continue
        rss_pub = parse_date(pub_date)
        info = fetch_page_details(link, rss_pub)
        if info is None:
            info = {"text": "", "post_type": "Non specificato", "published": rss_pub or "",
                    "deadline": None, "doc_url": "", "email": ""}
        if GENERIC_TITLE_RE.match(title) and info.get("text"):
            title = title_from_text(info["text"]) or title
        if info.get("lead") and info["lead"].lower() not in title.lower():
            title = f"{title} – {info['lead']}"[:230]       # scuola, posto, ordine e ore dal sottotitolo della pagina
        target = detect_target(title, info["text"])
        cdc = detect_cdc(title, info["text"])
        post_type = info["post_type"]
        published = info["published"] or ""   # niente più "oggi" quando la data non si trova
        if published and info.get("deadline"):
            published = sane_published(published, link, info["deadline"])   # mai dopo la scadenza (avviso riproposto dal sito)
        published = refine_published(published, link, info.get("doc_url") or "")
        if published and published[:10] < (date.today() - timedelta(days=60)).isoformat() \
                and not (info.get("deadline") and info["deadline"][:10] >= date.today().isoformat()):
            continue          # avviso vecchio e senza scadenza futura: come sul server, non si aggiunge

        title_lower = title.lower()
        if post_type == "Non specificato" or post_type == "Posto Ordinario / Altro":
            if "sostegno" in title_lower:
                post_type = "Posto di Sostegno"
            elif "spezzone" in title_lower:
                post_type = "Spezzone Orario"

        results.append((title, link, region, source_name, target, published, info["deadline"], cdc, post_type,
                        info["doc_url"], info["email"]))
    if not deep:
        log_source(source_name, ok=True, found=len(items), new=len(results))
    return results, True


# ----------------------------------------------------------------------------
# Formattazione
# ----------------------------------------------------------------------------
def to_date(iso):
    """Data da 'AAAA-MM-GG' (anche se seguita dall'ora: 'AAAA-MM-GG HH:MM')."""
    try:
        return datetime.strptime((iso or "")[:10], "%Y-%m-%d").date()
    except Exception:
        return None


def to_time(iso):
    """'HH:MM' se la scadenza ha l'ora, altrimenti None."""
    m = re.match(r"^\d{4}-\d{2}-\d{2}[ T](\d{2}:\d{2})", iso or "")
    return m.group(1) if m else None


def fmt_date(iso):
    d = to_date(iso)
    return f"{d.day} {MESI[d.month - 1]} {d.year}" if d else (iso or "—")


def fmt_deadline(iso):
    """'2 novembre 2026, entro le 08:00' (l'ora solo se nota)."""
    t = to_time(iso)
    return f"{fmt_date(iso)}, entro le {t}" if t else fmt_date(iso)


def reminder_when(deadline, now=None):
    """Quando ricordare la scadenza: il giorno prima alle 18:00; se è già passato (scadenza oggi o domani presto),
    fra un'ora. None se la scadenza è già trascorsa o non c'è."""
    d = to_date(deadline)
    now = now or datetime.now()
    if not d or deadline_passed_today(deadline) or d < now.date():
        return None
    when = datetime(d.year, d.month, d.day, 18, 0) - timedelta(days=1)
    if when <= now:
        when = (now + timedelta(hours=1)).replace(second=0, microsecond=0)
    return when


def reminder_url(title, url, deadline, now=None):
    """Link che apre il calendario del telefono con l'evento già compilato (si conferma con un tocco)."""
    when = reminder_when(deadline, now)
    if not when:
        return None
    fmt = "%Y%m%dT%H%M%S"
    details = f"Scadenza: {fmt_deadline(deadline)}\n{url}"
    return ("https://calendar.google.com/calendar/render?action=TEMPLATE"
            f"&text={quote('Scade: ' + (title or 'interpello')[:100])}"
            f"&dates={when.strftime(fmt)}/{(when + timedelta(minutes=30)).strftime(fmt)}"
            f"&details={quote(details)}&ctz=Europe%2FRome")


def deadline_passed_today(iso):
    """True se la scadenza è oggi, con un'ora già trascorsa."""
    d, t = to_date(iso), to_time(iso)
    return bool(d and t and d == date.today() and t < datetime.now().strftime("%H:%M"))


def fmt_short(d):
    return f"{d.day} {MESI[d.month - 1]}"


def deadline_info(deadline):
    """(testo, colore sfondo, colore testo, icona) del badge di scadenza."""
    d = to_date(deadline)
    if not d:
        return ("Scadenza non indicata", ft.Colors.SURFACE_CONTAINER_HIGHEST, ft.Colors.ON_SURFACE_VARIANT,
                ft.Icons.SCHEDULE_ROUNDED)
    days = (d - date.today()).days
    t = to_time(deadline)
    at = f" alle {t}" if t else ""
    if days < 0:
        return (f"Scaduto il {fmt_short(d)}", ft.Colors.SURFACE_CONTAINER_HIGHEST, ft.Colors.OUTLINE,
                ft.Icons.EVENT_BUSY_ROUNDED)
    if days == 0 and deadline_passed_today(deadline):
        return (f"Scaduto oggi{at}", ft.Colors.SURFACE_CONTAINER_HIGHEST, ft.Colors.OUTLINE,
                ft.Icons.EVENT_BUSY_ROUNDED)
    if days == 0:
        return (f"Scade oggi{at}", ft.Colors.ERROR_CONTAINER, ft.Colors.ON_ERROR_CONTAINER,
                ft.Icons.TIMER_ROUNDED)
    if days == 1:
        return (f"Scade domani{at}", ft.Colors.ERROR_CONTAINER, ft.Colors.ON_ERROR_CONTAINER,
                ft.Icons.TIMER_ROUNDED)
    if days <= 3:
        return (f"Scade tra {days} giorni{at}", ft.Colors.ERROR_CONTAINER, ft.Colors.ON_ERROR_CONTAINER,
                ft.Icons.TIMER_ROUNDED)
    return (f"Scade il {fmt_short(d)}{', ore ' + t if t else ''}", ft.Colors.with_opacity(0.16, GREEN),
            GREEN, ft.Icons.EVENT_AVAILABLE_ROUNDED)


def is_new(published):
    d = to_date(published)
    return bool(d) and 0 <= (date.today() - d).days <= 2


STATUS_COLORS = {"active": "#16A363", "soon": "#E8590C", "expired": "#9CA3AF", "unknown": "#6B7280"}


def status_of(deadline):
    """'active' | 'soon' | 'expired' | 'unknown' in base alla scadenza."""
    d = to_date(deadline)
    if not d:
        return "unknown"
    days = (d - date.today()).days
    if days < 0 or (days == 0 and deadline_passed_today(deadline)):
        return "expired"
    return "soon" if days <= SOON_DAYS else "active"


def parse_classes(raw):
    """'a028, A022 adss' -> ['A028', 'A022', 'ADSS'] (senza duplicati)."""
    out = []
    for token in re.split(r"[\s,;]+", (raw or "").upper()):
        token = token.strip()
        if token and token not in out:
            out.append(token)
    return out


# --- Notifiche push (OneSignal) -----------------------------------------------------------------------------
# L'app assegna al telefono dei «tag» (classi e province scelte); il server (tools/push_onesignal.py) manda ogni
# nuovo avviso solo ai telefoni con i tag giusti. Nessun dato personale: solo i tag e l'identificativo anonimo.
PUSH_APP_ID = "25c7dcc9-f110-43d4-8c35-d9df9100b631"       # identificativo pubblico dell'app su OneSignal


def push_slug(text):
    """'Reggio Emilia' -> 'reggioemilia' (stesso criterio nell'app e sul server)."""
    t = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", t)[:40]


def push_province(source):
    """Nome dell'ufficio ('USP Piacenza') -> provincia ('Piacenza')."""
    return re.sub(r"^\s*(?:USP|UST|AT|Ambito territoriale)\s+", "", str(source or ""), flags=re.I).strip()


PUSH_TAG_LIMIT = 100          # lunghezza massima del valore di un tag (resta ampiamente sotto i limiti di OneSignal)


def _push_list(values):
    """['a028', 'adee'] -> '|a028|adee|' (senza superare PUSH_TAG_LIMIT); vuoto -> '1' = «tutte»."""
    out = "|"
    for v in values:
        k = push_slug(v)
        if k and f"|{k}|" not in out and len(out) + len(k) + 1 <= PUSH_TAG_LIMIT:
            out += k + "|"
    return out if len(out) > 1 else "1"


def push_tags(classes, provinces):
    """Tag da dare al telefono: solo DUE (il piano gratuito di OneSignal ne ammette 6 in tutto), con l'elenco dentro.
    I nomi sono quelli storici (c_tutte = classi, p_tutte = province) per non occupare altri posti: il valore «1»
    vuol dire «tutte», «|a028|adee|» l'elenco scelto. Il server legge i telefoni e decide a chi mandare ogni avviso."""
    return {"c_tutte": _push_list(classes or []), "p_tutte": _push_list(provinces or [])}


def matches_classes(title, cdc, classes):
    if not classes:
        return False
    t = (title or "").upper()
    codes = [x.strip() for x in (cdc or "").upper().split(",")]
    return any(c in codes or re.search(rf"\b{re.escape(c)}\b", t) for c in classes)


# ----------------------------------------------------------------------------
# «Dove mi conviene fare le GPS?»: confronto con i bollettini di nomina
# ----------------------------------------------------------------------------
# I dati stanno in assets/gps_data.json (creato con tools/gps/build_gps_data.py dai bollettini di nomina
# GPS pubblicati dagli Uffici scolastici) e contengono SOLO dati aggregati, mai nomi. Formato:
#   {"anno": "2026/27", "aggiornato": "2026-08-29", "bollettino": "1", "fonte": "...",
#    "province": {"Pescara": {"regione": "Abruzzo",
#        "classi": {"A011:I": {"n": 12, "min": 107.5, "max": 197.5, "pos": 24}}}}}
# n = nomine, min/max = punteggio più basso/più alto nominato, pos = posizione più bassa raggiunta.
GPS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "gps_data.json")
GPS_FASCE = {"I": "I fascia", "II": "II fascia"}
# Riserva per chi ha fatto il servizio civile: il 15% del totale dei posti della classe in provincia, cumulato nei turni.
# L'algoritmo scorre la graduatoria e «salta» ai riservisti solo finché la quota non è raggiunta, quindi i
# nominati con la riserva sono al massimo il 15% e hanno i punteggi più bassi. Nei bollettini non si capisce
# chi sono (colonne oscurate): la soglia vera sta tra il punteggio dell'ultimo nominato (minima) e quello
# che resta togliendo il 15% dei punteggi più bassi (sicura).
GPS_RISERVA = 0.15


def load_gps_data(path=GPS_FILE):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("province"), dict) and data["province"]:
            return data
    except (OSError, ValueError):
        pass
    return None


# I dati più recenti si scaricano dal ramo «dati» (pubblicati dall'automazione): non serve rifare la build.
GPS_URL = "https://raw.githubusercontent.com/loristeky/Interpelli-Docenti-e-ATA/dati/gps_data.json"


def gps_cache_path():
    return os.path.join(os.path.dirname(get_db_path()), "gps_data_scaricato.json")


def load_gps_best():
    """I dati più recenti tra quelli inclusi nell'app e quelli scaricati dopo."""
    base = load_gps_data()
    new = load_gps_data(gps_cache_path())
    if new and (not base or (new.get("aggiornato", ""), len(new["province"])) >= (base.get("aggiornato", ""), len(base["province"]))):
        return new
    return base


def download_gps_data():
    """Scarica i dati GPS aggiornati. Restituisce (dati, errore)."""
    try:
        data = json.loads(fetch_bytes(GPS_URL, 20_000_000).decode("utf-8"))
        if not (isinstance(data, dict) and isinstance(data.get("province"), dict) and data["province"]):
            return None, "file non valido"
        path = gps_cache_path()
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(path + ".tmp", path)
        return data, ""
    except Exception as ex:
        return None, str(ex)[:80]


# ----------------------------------------------------------------------------
# Scadenze del mese: scadenze degli interpelli + date utili (GPS, domande, graduatorie)
# ----------------------------------------------------------------------------
# Le «date utili» stanno in assets/scadenze.json (formato: {"voci": [{"data": "2026-11-30", "titolo": "...",
# "tipo": "GPS|Domande|Graduatorie|Altro", "url": "https://..."}]}). Lo stesso file viene copiato nel ramo «dati»
# dal workflow «Pubblica elenco interpelli»: così si aggiornano le date senza rifare la build dell'app.
SCADENZE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "scadenze.json")
SCADENZE_URL = "https://raw.githubusercontent.com/loristeky/Interpelli-Docenti-e-ATA/dati/scadenze.json"
TIPI_SCADENZA = {"GPS": "#7048E8", "Domande": "#E8590C", "Graduatorie": "#1C7ED6", "Altro": "#6B7280"}
MESI_LUNGHI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre",
               "ottobre", "novembre", "dicembre"]
GIORNI = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]


def _scadenze_voci(data):
    """Voci valide ({data ISO, titolo, tipo, url}) da un dizionario letto dal file."""
    out = []
    for v in (data.get("voci") if isinstance(data, dict) else None) or []:
        if not isinstance(v, dict):
            continue
        d = to_date(str(v.get("data") or ""))
        titolo = str(v.get("titolo") or "").strip()
        if d and titolo:
            tipo = v.get("tipo") if v.get("tipo") in TIPI_SCADENZA else "Altro"
            out.append({"data": d.strftime("%Y-%m-%d"), "titolo": titolo, "tipo": tipo,
                        "url": str(v.get("url") or "")})
    return out


def load_scadenze(remote=True):
    """Date utili: prima il file aggiornato su GitHub (se raggiungibile), altrimenti quello dentro l'app."""
    if remote:
        try:
            return _scadenze_voci(json.loads(fetch_bytes(SCADENZE_URL, 300_000).decode("utf-8")))
        except Exception:
            pass
    try:
        with open(SCADENZE_FILE, encoding="utf-8") as f:
            return _scadenze_voci(json.load(f))
    except (OSError, ValueError):
        return []


def host_of(url):
    """Dominio leggibile di un indirizzo («www.mim.gov.it» -> «mim.gov.it»)."""
    try:
        return urlparse(url).netloc.lower().removeprefix("www.") or url
    except Exception:
        return url


def province_label(source):
    """'USP Bergamo' -> 'Bergamo' (per l'elenco dei filtri)."""
    return re.sub(r"^(?:USP|UST|AT|Ufficio\s+Scolastico\s+(?:Provinciale|Territoriale)(?:\s+di)?)\s+", "",
                  source or "", flags=re.I).strip() or (source or "")


def province_options(conn, region=""):
    """[(ufficio, etichetta)] degli uffici/province che hanno avvisi, ordinati per nome (filtrati per regione)."""
    sql, params = "SELECT DISTINCT source FROM interpelli WHERE source IS NOT NULL AND source != ''", []
    if region:
        sql += " AND region = ?"
        params.append(region)
    names = [r[0] for r in conn.execute(sql, params).fetchall()]
    return sorted(((n, province_label(n)) for n in names), key=lambda x: x[1].lower())


def month_events(conn, year, month, voci=(), mode="all", classes=(), saved=(), source=""):
    """Eventi del mese: {'AAAA-MM-GG': [evento, ...]} con evento = {kind, titolo, tipo, url, ora}.
    mode: 'all' tutti gli interpelli | 'mine' solo le classi dell'utente | 'saved' solo i salvati."""
    first = date(year, month, 1)
    last = (date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1))
    rows = conn.execute(
        "SELECT title, url, deadline, cdc FROM interpelli WHERE deadline IS NOT NULL AND deadline != '' "
        "AND substr(deadline, 1, 10) BETWEEN ? AND ? " + ("AND source = ? " if source else "") + "ORDER BY deadline",
        (first.isoformat(), last.isoformat()) + ((source,) if source else ())).fetchall()
    days = {}
    for title, url, deadline, cdc in rows:
        if mode == "mine" and not matches_classes(title, cdc, list(classes)):
            continue
        if mode == "saved" and url not in saved:
            continue
        days.setdefault((deadline or "")[:10], []).append(
            {"kind": "interpello", "titolo": title or "Interpello", "tipo": "Interpello", "url": url,
             "ora": to_time(deadline)})
    for v in voci:
        if first.isoformat() <= v["data"] <= last.isoformat():
            days.setdefault(v["data"], []).insert(
                0, {"kind": "data", "titolo": v["titolo"], "tipo": v["tipo"], "url": v["url"], "ora": None})
    for lst in days.values():
        lst.sort(key=lambda ev: (ev["kind"] != "data", ev["ora"] or "99:99"))
    return dict(sorted(days.items()))



def parse_score(text):
    """'85,5' o '85.5' -> 85.5; None se non è un punteggio plausibile."""
    try:
        value = float(str(text).strip().replace(",", "."))
    except ValueError:
        return None
    return value if 0 <= value <= 1000 else None


def fmt_score(value):
    """107.5 -> '107,5'; 98.0 -> '98'."""
    return f"{value:g}".replace(".", ",")


def gps_reserved_tail(ordered, quota):
    """Riservisti riconoscibili da un salto di posizione: i chiamati si seguono in ordine di posizione, quindi uno che
    arriva dopo un salto grande (es. dalla 79ª alla 144ª) è quasi certamente entrato dalla riserva.
    Restituisce da quale indice (in ordine di posizione) i chiamati sono riservisti, o None se non c'è un salto
    credibile. Il salto è una prova a sé: la coda può essere anche più grande della quota calcolata (che con pochi
    chiamati arrotonda a 0), ma al massimo max(quota, 3) persone e meno della metà dei chiamati."""
    by_pos = sorted(ordered, key=lambda x: x[1])
    if len(by_pos) < 3:
        return None, by_pos
    allgaps = [by_pos[i][1] - by_pos[i - 1][1] for i in range(1, len(by_pos))]
    gaps = sorted(allgaps)
    median = gaps[len(gaps) // 2]
    jump = max(20, 5 * max(1, median))
    cap = max(quota, min(3, len(by_pos) // 2))
    for j in range(1, len(by_pos)):
        if by_pos[j][1] - by_pos[j - 1][1] > jump and len(by_pos) - j <= cap:
            return j, by_pos
    # Pochi chiamati: un salto enorme alza la mediana e il controllo sopra non lo vede mai. Si riprova con la mediana
    # calcolata senza quel salto, chiedendo che sia almeno il triplo di ogni altro intervallo (solo aggiunte).
    for j in range(1, len(by_pos)):
        others = sorted(allgaps[:j - 1] + allgaps[j:])
        med = others[len(others) // 2] if others else 1
        gap = by_pos[j][1] - by_pos[j - 1][1]
        if gap > max(20, 5 * max(1, med)) and gap >= 3 * max(others or [1]) and len(by_pos) - j <= cap:
            return j, by_pos
    return None, by_pos


def gps_quotas(totals, pct):
    """Quota riservata per ogni bollettino. Il 15% si calcola sul totale dei posti della classe in provincia, non su
    ogni bollettino: si accumula turno dopo turno e ogni turno riceve la differenza (i posti riservati già dati nei
    turni precedenti contano). Es. 10+10+10 chiamati: 1, 2, 1 (4 su 30, non 1+1+1)."""
    out, cum, prev = {}, 0, 0
    for b in sorted(totals, key=lambda x: int(x) if str(x).isdigit() else 99):
        cum += totals[b]
        r = cum * pct // 100
        out[b] = r - prev
        prev = r
    return out


def gps_threshold(entry, riserva=0.0, totals=None):
    """(soglia, posizione, nomine, escluse, minima, rilevata).
    La riserva del 15% si calcola sul totale dei posti della classe in provincia, cumulato di bollettino in bollettino
    (tutte le fasce insieme, `totals` = {turno: chiamati}), arrotondato per difetto; i riservisti già nominati nei turni
    precedenti contano nella quota (vedi gps_quotas).
    Se tra i chiamati c'è un salto di posizione (es. dalla 20ª alla 80ª) chi sta dopo il salto è un riservista
    (`rilevata` = True) e si toglie quello; altrimenti non si sa chi sono e per prudenza si tolgono, in quel turno,
    i punteggi più bassi della fascia (mai tutti).
    soglia = punteggio dell'ultimo nominato rimasto; con più turni vale il più basso raggiunto.
    minima = punteggio dell'ultimo nominato in assoluto. Senza elenco dei punteggi soglia = minima."""
    n = int(entry["n"])
    minima = float(entry["min"])
    turns = entry.get("t") or ([{"b": "1", "s": entry["s"]}] if entry.get("s") else [])
    if not turns or riserva <= 0:
        return minima, int(entry.get("pos", 0)), n, 0, minima, False
    pct = int(round(riserva * 100))
    best, escluse, rilevata = None, 0, False
    quote = gps_quotas(totals or {str(t.get("b")): len(t["s"]) for t in turns}, pct)
    for t in turns:
        ordered = sorted(t["s"], key=lambda x: (-x[0], x[1]))
        quota = min(quote.get(t.get("b"), 0), len(ordered) - 1)   # interi: nessun errore di arrotondamento
        cut, by_pos = gps_reserved_tail(ordered, quota)
        if cut is not None:
            kept = sorted(by_pos[:cut], key=lambda x: (-x[0], x[1]))
            rilevata = True
        else:
            kept = ordered[:len(ordered) - quota]
        escluse += len(ordered) - len(kept)
        last = kept[-1]
        if best is None or last[0] < best[0]:
            best = last
    return float(best[0]), int(best[1]), n, escluse, minima, rilevata


SCHOOL_RE = re.compile(
    r"\b((?:I\.?\s?C\.?|I\.?I\.?S\.?S?\.?|I\.?P\.?S\.?E?\.?O?\.?A?\.?|I\.?T\.?[CIG]\.?|I\.?T\.?E\.?|CPIA|ISIS|IPSIA|IPSSAR|"
    r"Liceo|Istituto|Circolo|Direzione\s+Didattica|D\.?D\.?|Convitto)\b[^,;:()\n]{3,70})", re.I)


def school_of(title):
    """Nome della scuola dal titolo di un interpello (meglio possibile), o None."""
    m = SCHOOL_RE.search((title or "").replace("“", " ").replace("”", " ").replace('"', " "))
    if not m:
        return None
    name = re.split(r"\s[-–—]\s|\s+(?:prot|interpell\w*|avviso|del|n\.|per|posto|posti|cdc|classe|cl\.|a\.s|di\s+tipo)\b|\s+\d",
                    m.group(1), 1, flags=re.I)[0]
    name = re.sub(r"\s+", " ", name).strip(" .-–")
    return name.upper()[:50] if len(name) >= 5 else None


def storico_stats(rows, classes=None):
    """rows: [(titolo, ufficio, data 'YYYY-MM-DD', classi)]. Con `classes` tiene solo gli interpelli di quelle classi.
    Restituisce {"totale", "mesi": [(YYYY-MM, n)], "classi": [(cdc, n)], "scuole": [(nome, n)], "uffici": [(nome, n)]}."""
    from collections import Counter
    mesi, cl, scuole, uffici = Counter(), Counter(), Counter(), Counter()
    tot = 0
    for title, source, published, cdc in rows:
        if classes and not matches_classes(title, cdc, classes):
            continue
        tot += 1
        if published and len(published) >= 7:
            mesi[published[:7]] += 1
        for c in [x.strip() for x in (cdc or "").split(",") if x.strip()]:
            cl[c] += 1
        sc = school_of(title)
        if sc:
            scuole[sc] += 1
        if source:
            uffici[source] += 1
    return {"totale": tot, "mesi": sorted(mesi.items()), "classi": cl.most_common(12),
            "scuole": scuole.most_common(10), "uffici": uffici.most_common(15)}


def gps_turn_thresholds(entry, riserva=0.0, totals=None):
    """[(turno, soglia, minima)] per ogni bollettino: soglia = punteggio dell'ultimo nominato di quel turno (tolta la
    quota riservata), minima = ultimo nominato in assoluto del turno. In ordine di turno."""
    turns = entry.get("t") or ([{"b": "1", "s": entry["s"]}] if entry.get("s") else [])
    pct = int(round(riserva * 100))
    out = []
    quote = gps_quotas(totals or {str(t.get("b")): len(t.get("s") or []) for t in turns}, pct)
    for t in turns:
        ordered = sorted(t.get("s") or [], key=lambda x: (-x[0], x[1]))
        if not ordered:
            continue
        quota = min(quote.get(t.get("b"), 0), len(ordered) - 1) if riserva > 0 else 0
        cut, by_pos = gps_reserved_tail(ordered, quota) if riserva > 0 else (None, ordered)
        kept = sorted(by_pos[:cut], key=lambda x: (-x[0], x[1])) if cut is not None else ordered[:len(ordered) - quota]
        out.append((str(t.get("b")), float(kept[-1][0]), float(ordered[-1][0])))
    out.sort(key=lambda x: int(x[0]) if x[0].isdigit() else 99)
    return out


def gps_turn_outlook(thresholds, score):
    """(primo turno in cui il punteggio basta, primo turno in cui basta solo senza riserva, turni letti)."""
    si = next((b for b, soglia, _m in thresholds if score >= soglia), None)
    forse = next((b for b, _s, minima in thresholds if score >= minima), None)
    return si, forse, len(thresholds)


def gps_rank(data, cdc, fascia, score, region="", riserva=0.0, tipo="GPS"):
    """Confronta il punteggio con quello dell'ultimo nominato di ogni provincia.
    esito: "si" (ci saresti anche con la riserva piena), "forse" (dipende da quanti riservisti sono entrati),
    "no". Prima i "si" (margine maggiore per primi), poi i "forse", poi i "no" (i più vicini per primi)."""
    cdc = (cdc or "").strip().upper()
    if tipo == "GUI" and cdc.startswith("AD"):
        cdc += "#GUI"              # sostegno: la graduatoria GUI (incrocio) è separata dalla GPS
    key = f"{cdc}:{fascia}"
    rows = []
    for prov, info in data.get("province", {}).items():
        reg = info.get("regione", "")
        if region and reg != region:
            continue
        classi = info.get("classi", {})
        entry = classi.get(key)
        if not entry or not entry.get("n"):
            continue
        # chiamati della classe per bollettino, con tutte le fasce: su questo totale si calcola il 15%
        totals = {}
        for f in GPS_FASCE:
            for t in (classi.get(f"{cdc}:{f}") or {}).get("t", []):
                totals[t.get("b")] = totals.get(t.get("b"), 0) + len(t["s"])
        soglia, ultima, n, escluse, minima, rilevata = gps_threshold(entry, riserva, totals)
        chiamati = sum(totals.values())
        margin = round(score - soglia, 3)
        esito = "si" if margin >= 0 else ("forse" if score >= minima else "no")
        turni = [(t.get("b"), min(sc for sc, _ in t["s"])) for t in entry.get("t", []) if t.get("s")]
        soglie = gps_turn_thresholds(entry, riserva, totals)
        turno_si, turno_forse, n_turni = gps_turn_outlook(soglie, score)
        rows.append({"provincia": prov, "regione": reg, "soglia": soglia, "minima": minima, "turni": turni, "chiamati": chiamati,
                     "massimo": float(entry["max"]), "nomine": n, "escluse": escluse, "ultima": ultima, "rilevata": rilevata,
                     "margine": margin, "mancano": round(max(0.0, minima - score), 3),
                     "esito": esito, "ok": esito == "si", "soglie": soglie,
                     "turno_si": turno_si, "turno_forse": turno_forse, "n_turni": n_turni})
    order = {"si": 0, "forse": 1, "no": 2}
    rows.sort(key=lambda r: (order[r["esito"]], -r["margine"], -r["nomine"], r["provincia"]))
    return rows


# Punteggio GPS: regole dell'OM 27/2026 come indicate dall'utente (titolo d'accesso, titoli aggiuntivi, servizio).
GPS_TITOLI_EXTRA = [("dott", "Dottorato di ricerca", 14), ("asn", "Abilitazione Scientifica Nazionale", 15),
                    ("assegni", "Assegni di ricerca", 13), ("sost", "Specializzazione sul sostegno", 9)]
GPS_LINGUE = {"": 0, "B2": 3, "C1": 4, "C2": 6}
GPS_MASTER_MAX = 3
GPS_INFORMATICHE_MAX = 4
GPS_SERVIZIO = [(16, 45, 2), (46, 75, 4), (76, 105, 6), (106, 135, 8), (136, 165, 10), (166, 10 ** 6, 12)]


def gps_points_access(voto, lode=False):
    """Titolo di accesso: fino a 76/110 sono 12 punti, poi +0,50 per ogni punto sopra 76 (110 = 29); la lode dà +4."""
    if voto is None or voto < 1:
        return 0.0
    pts = 12.0 if voto <= 76 else 12.0 + (min(voto, 110) - 76) * 0.5
    if lode and voto >= 110:
        pts += 4
    return pts


# Abilitazione dei percorsi da 30/60 CFU (DPCM 4 agosto 2023), prima fascia: 24 punti di base più i punti del voto della
# prova finale (in decimi). Dalle GPS 2026/28 vale anche per gli ITP: la loro abilitazione è equiparata a quella dei teorici.
GPS_ABIL_VOTI = [(10.0, 12), (9.5, 11), (9.0, 9), (8.5, 8), (8.0, 7), (7.5, 6), (7.0, 5)]
GPS_ABIL_BASE = 24


def gps_points_abil(voto, itp=False):      # «itp» resta per compatibilità con i dati salvati: non cambia più il punteggio
    """Punti dell'abilitazione 60 CFU: voto in decimi (7-10, a mezzi punti) -> base 24 + punti del voto."""
    if voto is None:
        return 0.0
    pts = dict(GPS_ABIL_VOTI).get(round(float(voto) * 2) / 2)
    if pts is None:
        return 0.0
    return float(pts + GPS_ABIL_BASE)


def gps_points_service(days, specific=True):
    """Un anno scolastico: servizio specifico 2-12 punti in base ai giorni, aspecifico la metà (massimo 6)."""
    for lo, hi, pts in GPS_SERVIZIO:
        if lo <= days <= hi:
            return float(pts) if specific else pts / 2
    return 0.0


def _place_slug(text):
    import unicodedata
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    t = re.sub(r"\b(e|di|del|della|d)\b", " ", t)
    return re.sub(r"[^a-z]", "", t)


def source_provinces(source, province_names):
    """Province GPS a cui corrisponde una fonte («USP Chieti e Pescara» -> Chieti, Pescara)."""
    name = re.sub(r"^(USP|AT|UST|Ambito territoriale)\s+", "", source or "", flags=re.I)
    slug = _place_slug(name)
    return [p for p in province_names if len(_place_slug(p)) >= 4 and _place_slug(p) in slug]


def gps_stats(data, cdc):
    """Nomine di una classe di concorso in tutta Italia: totali, per fascia e le province con più chiamati."""
    cdc = (cdc or "").strip().upper()
    per_fascia = {f: 0 for f in GPS_FASCE}
    per_prov = {}
    for prov, info in data.get("province", {}).items():
        for f in GPS_FASCE:
            e = info.get("classi", {}).get(f"{cdc}:{f}")
            if e and e.get("n"):
                per_fascia[f] += int(e["n"])
                per_prov[prov] = per_prov.get(prov, 0) + int(e["n"])
    top = sorted(per_prov.items(), key=lambda x: (-x[1], x[0]))[:5]
    return {"totale": sum(per_fascia.values()), "fasce": per_fascia, "province": len(per_prov), "top": top}


def build_mail_parts(title, cdc, name, phone, allegati=False):
    subject = f"Disponibilità supplenza {('classe ' + cdc) if cdc else ''} - {name}".replace("  ", " ").strip(" -")
    body = (
        "Gentile Dirigente Scolastico,\n\n"
        f"con riferimento all'interpello \"{title}\", comunico la mia disponibilità "
        "ad accettare la supplenza.\n\n"
        + ("In allegato il documento d'identità e il curriculum vitae.\n\n" if allegati else "")
        + f"{name}\n{('Tel. ' + phone) if phone else ''}\n"
    )
    return subject, body


def build_mailto(email, title, cdc, name, phone):
    from urllib.parse import quote
    subject, body = build_mail_parts(title, cdc, name, phone)
    return f"mailto:{email}?subject={quote(subject)}&body={quote(body)}"


# ----------------------------------------------------------------------------
# Interfaccia
# ----------------------------------------------------------------------------
def build(page: ft.Page, raw_prefs=None):
    try:
        page.title = "Interpelli Scuola Docenti ATA"
        page.theme_mode = ft.ThemeMode.SYSTEM
        page.theme = ft.Theme(color_scheme_seed=BRAND_LIGHT, use_material3=True)
        page.dark_theme = ft.Theme(color_scheme_seed=BRAND_LIGHT, use_material3=True)
        page.padding = 0
        page.spacing = 0
        try:
            page.window.width = 420
            page.window.height = 820
        except Exception:
            pass

        init_db()
        try:
            _c0 = db_connect()
            refresh_durate(_c0)
            _c0.close()
        except Exception:
            pass

        state = {"profile": "", "region": "", "province": "", "status": "", "sort": "new", "shown": 0, "refreshing": False}
        timers = {"search": None}

        # ---- Preferenze dell'utente (classi di concorso, dati per le candidature)
        prefs = {"classes": [], "name": "", "phone": "", "gps_class": "", "gps_score": "",
                 "fav": [], "applied": [], "profiles": [], "theme": "", "calc": {},
                 "sources": [], "src_status": {}, "deep": True, "dl_tried": [], "shared": True,
                 "last_auto": "", "shared_full": "", "ocr_urls": [], "intro_ok": "", "tutorial_ok": "", "gps_checked": "",
                 "opens": "0", "first_seen": "", "review": "", "review_asked": "",
                 "doc_identita": "", "doc_cv": "", "filters_hidden": "",
                 "push": "", "push_prov": [], "push_tags": [], "push_check": ""}

        store = ft.SharedPreferences()

        def show_dialog(d):
            try:
                page.show_dialog(d)
            except RuntimeError:             # era già nella pila: la riapro
                d.open = True
                d.update()

        def close_dialog(d):
            d.open = False
            try:
                d.update()
            except Exception:
                page.update()

        def load_prefs():
            try:
                raw = raw_prefs
                data = json.loads(raw) if isinstance(raw, str) else raw
                if isinstance(data, dict):
                    classes = data.get("classes", [])
                    if isinstance(classes, list):
                        prefs["classes"] = [c for c in classes if isinstance(c, str)]
                    for key in ("fav", "applied"):
                        if isinstance(data.get(key), list):
                            prefs[key] = [u for u in data[key] if isinstance(u, str)][-300:]
                    if isinstance(data.get("profiles"), list):
                        prefs["profiles"] = [p for p in data["profiles"] if isinstance(p, dict)
                                             and isinstance(p.get("c"), str) and isinstance(p.get("s"), str)][:8]
                    if isinstance(data.get("calc"), dict):
                        prefs["calc"] = data["calc"]
                    if isinstance(data.get("sources"), list):
                        prefs["sources"] = [{"n": str(x["n"])[:40], "u": str(x["u"])[:300]} for x in data["sources"]
                                            if isinstance(x, dict) and x.get("n") and x.get("u")][:30]
                    if isinstance(data.get("src_status"), dict):
                        prefs["src_status"] = {k: v for k, v in data["src_status"].items()
                                               if isinstance(k, str) and isinstance(v, dict)}
                    if isinstance(data.get("dl_tried"), list):
                        prefs["dl_tried"] = [u for u in data["dl_tried"] if isinstance(u, str)][-600:]
                    if isinstance(data.get("ocr_urls"), list):
                        prefs["ocr_urls"] = [u for u in data["ocr_urls"] if isinstance(u, str)][-800:]
                    for key in ("push_prov", "push_tags"):
                        if isinstance(data.get(key), list):
                            prefs[key] = [str(x)[:60] for x in data[key] if isinstance(x, str)][:60]
                    if isinstance(data.get("deep"), bool):
                        prefs["deep"] = data["deep"]
                    if isinstance(data.get("shared"), bool):
                        prefs["shared"] = data["shared"]
                    if data.get("theme") in ("light", "dark"):
                        prefs["theme"] = data["theme"]
                    for key in ("name", "phone", "gps_class", "gps_score", "last_auto", "shared_full", "intro_ok", "tutorial_ok", "gps_checked",
                                "opens", "first_seen", "review", "review_asked", "doc_identita", "doc_cv", "filters_hidden", "push"):
                        if isinstance(data.get(key), str):
                            prefs[key] = data[key]
            except Exception:
                pass

        def save_prefs():
            try:
                page.run_task(store.set, "prefs", json.dumps(prefs))
            except Exception:
                pass

        load_prefs()

        def apply_theme():
            page.theme_mode = {"light": ft.ThemeMode.LIGHT, "dark": ft.ThemeMode.DARK}.get(
                prefs["theme"], ft.ThemeMode.SYSTEM)

        apply_theme()

        # ---- Intestazione con logo e ricerca -------------------------------
        # I tre pulsanti stanno nella riga dei filtri, accanto a «Per me» (più comodi da raggiungere).
        def tool_button(icon, tooltip, visible=True):
            return ft.IconButton(
                icon=icon,
                icon_color=ft.Colors.ON_SURFACE_VARIANT,
                icon_size=22,
                tooltip=tooltip,
                visible=visible,
                style=ft.ButtonStyle(bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST),
            )

        settings_button = tool_button(ft.Icons.TUNE_ROUNDED, "Le mie classi e i miei dati")
        refresh_button = ft.IconButton(icon=ft.Icons.SYNC_ROUNDED, icon_size=22, tooltip="Cerca nuovi interpelli",
                                       style=ft.ButtonStyle(bgcolor=ft.Colors.SECONDARY_CONTAINER,
                                                            color=ft.Colors.ON_SECONDARY_CONTAINER))
        reset_button = tool_button(ft.Icons.FILTER_ALT_OFF_ROUNDED, "Azzera i filtri", visible=False)
        sources_button = tool_button(ft.Icons.RSS_FEED_ROUNDED, "Stato delle fonti")

        clear_button = ft.IconButton(icon=ft.Icons.CLOSE_ROUNDED, icon_size=18, visible=False,
                                     icon_color="#6B7280")

        search_input = ft.TextField(
            hint_text="Cerca classe di concorso, ruolo, ufficio…",
            hint_style=ft.TextStyle(color="#6B7280", size=14),
            text_style=ft.TextStyle(color="#111827", size=14),
            prefix_icon=ft.Icons.SEARCH_ROUNDED,
            suffix=clear_button,
            filled=True,
            fill_color=ft.Colors.with_opacity(0.96, ft.Colors.WHITE),
            border=ft.NoInputBorder(),
            border_radius=16,
            content_padding=ft.Padding.symmetric(horizontal=12, vertical=14),
            cursor_color=BRAND_LIGHT,
        )

        menu_button = ft.IconButton(icon=ft.Icons.MENU_ROUNDED, icon_color=ft.Colors.WHITE, icon_size=26,
                                    tooltip="Menù", on_click=lambda e: open_menu(e),
                                    style=ft.ButtonStyle(bgcolor=ft.Colors.with_opacity(0.18, ft.Colors.WHITE)))

        header = ft.Container(
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=[BRAND_DARK, BRAND_LIGHT],
            ),
            padding=ft.Padding.only(left=18, right=14, top=22, bottom=18),
            border_radius=ft.BorderRadius.only(bottom_left=28, bottom_right=28),
            content=ft.Column(
                spacing=14,
                controls=[
                    ft.Row(
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            menu_button,
                            ft.Image(src="logo.png", width=42, height=42, border_radius=12),
                            ft.Column(
                                expand=True, spacing=0,
                                controls=[
                                    ft.Text("Interpelli Scuola", size=21, weight=ft.FontWeight.W_800,
                                            color=ft.Colors.WHITE),
                                    ft.Text("Supplenze in tutta Italia, in un tocco",
                                            size=12, color=ft.Colors.with_opacity(0.85, ft.Colors.WHITE)),
                                ],
                            ),
                        ],
                    ),
                    search_input,
                ],
            ),
        )

        # ---- Filtri ---------------------------------------------------------
        pills = {}

        # Pulsanti-filtro: stesso tipo di controllo (ElevatedButton) già usato
        # dalla versione originale, quindi sicuro su tutti i dispositivi.
        def make_pill(key, label, icon):
            btn = ft.Button(
                content=label,
                icon=icon,
                on_click=lambda e, k=key: set_profile(k),
            )
            pills[key] = btn
            return btn

        def paint_pills():
            for key, btn in pills.items():
                active = state["profile"] == key
                btn.style = ft.ButtonStyle(
                    shape=ft.RoundedRectangleBorder(radius=20),
                    bgcolor=ft.Colors.PRIMARY if active else ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    color=ft.Colors.ON_PRIMARY if active else ft.Colors.ON_SURFACE_VARIANT,
                    padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                    elevation=0,
                )
            saved_tools.visible = state["profile"] == "SAVED"

        pills_row = ft.Row(
            wrap=False,
            scroll=ft.ScrollMode.AUTO,
            spacing=8,
            controls=[
                make_pill("", "Tutti", None),
                make_pill("DOCENTI", "Docenti", None),
                make_pill("ATA", "ATA", None),
                make_pill("ME", "Per me", ft.Icons.STAR_ROUNDED),
                make_pill("SAVED", "Salvati", ft.Icons.BOOKMARK_ROUNDED),
                reset_button,
            ],
        )

        region_options = [ft.DropdownOption(key="", text="Tutta Italia")]
        for reg in sorted(SOURCES.keys()):
            region_options.append(ft.DropdownOption(key=reg, text=reg))

        # Stessa configurazione del Dropdown originale (che funzionava),
        # direttamente in colonna e a larghezza piena.
        region_dropdown = ft.Dropdown(
            label="Regione",
            options=region_options,
            value="",
            expand=True,
            dense=True,
            border_radius=14,
            filled=True,
            border_color=ft.Colors.TRANSPARENT,
        )

        province_dropdown = ft.Dropdown(
            label="Provincia / ufficio",
            options=[ft.DropdownOption(key="", text="Tutte")],
            value="",
            expand=True,
            dense=True,
            border_radius=14,
            filled=True,
            border_color=ft.Colors.TRANSPARENT,
        )

        def fill_provinces(region=""):
            """Elenco delle province con avvisi (solo quelle della regione scelta); mantiene la scelta se ancora valida."""
            try:
                conn = db_connect()
                opts = province_options(conn, region)
                conn.close()
            except Exception:
                opts = []
            province_dropdown.options = [ft.DropdownOption(key="", text="Tutte")] + [
                ft.DropdownOption(key=n, text=label) for n, label in opts]
            if state["province"] and state["province"] not in {n for n, _ in opts}:
                state["province"] = ""
            province_dropdown.value = state["province"]

        status_dropdown = ft.Dropdown(
            label="Stato",
            expand=True,
            dense=True,
            options=[
                ft.DropdownOption(key="", text="Tutti"),
                ft.DropdownOption(key="active", text="Attivi"),
                ft.DropdownOption(key="soon", text="In scadenza"),
                ft.DropdownOption(key="expired", text="Scaduti"),
            ],
            value="",
            border_radius=14,
            filled=True,
            border_color=ft.Colors.TRANSPARENT,
        )

        sort_dropdown = ft.Dropdown(
            label="Ordina per", value="new", dense=True, border_radius=14, filled=True,
            border_color=ft.Colors.TRANSPARENT,
            options=[ft.DropdownOption(key="new", text="Più recenti"),
                     ft.DropdownOption(key="deadline", text="Scadenza più vicina"),
                     ft.DropdownOption(key="mine", text="Le mie classi prima")])

        def on_sort(e):
            state["sort"] = sort_dropdown.value or "new"
            load_results(reset=True)

        sort_dropdown.on_select = on_sort

        classes_text = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT)

        gps_button = ft.Container(
            ink=True,
            border_radius=20,
            padding=ft.Padding.symmetric(horizontal=16, vertical=14),
            gradient=ft.LinearGradient(
                begin=ft.Alignment.CENTER_LEFT, end=ft.Alignment.CENTER_RIGHT,
                colors=[BRAND_DARK, BRAND_LIGHT]),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=14,
                controls=[
                    ft.Container(
                        width=44, height=44, border_radius=14, alignment=ft.Alignment.CENTER,
                        bgcolor=ft.Colors.with_opacity(0.18, ft.Colors.WHITE),
                        content=ft.Icon(ft.Icons.TRAVEL_EXPLORE_ROUNDED, color=ft.Colors.WHITE, size=26)),
                    ft.Column(expand=True, spacing=1, controls=[
                        ft.Text("Dove mi conviene fare le GPS?", size=15, weight=ft.FontWeight.W_800,
                                color=ft.Colors.WHITE),
                        ft.Text("Confronta il tuo punteggio con i bollettini di nomina di ogni provincia",
                                size=11.5, color=ft.Colors.with_opacity(0.88, ft.Colors.WHITE)),
                    ]),
                    ft.Icon(ft.Icons.CHEVRON_RIGHT_ROUNDED, color=ft.Colors.WHITE, size=26),
                ],
            ),
        )

        saved_tools = ft.Row(wrap=True, spacing=0, visible=False)

        radar_button = ft.FilledTonalButton(
            content="Radar: interpelli aperti per te, provincia per provincia",
            icon=ft.Icons.RADAR_ROUNDED, expand=True, height=46)

        def saved_text():
            """Elenco degli interpelli salvati o a cui hai già risposto, da copiare o mandare a qualcuno."""
            urls = list(dict.fromkeys(prefs["fav"] + prefs["applied"]))
            if not urls:
                return ""
            conn = db_connect()
            found = {}
            for u in urls:
                row = conn.execute("SELECT title, deadline FROM interpelli WHERE url = ?", (u,)).fetchone()
                if row:
                    found[u] = row
            conn.close()
            lines = []
            for u in urls:
                if u not in found:
                    continue
                title, deadline = found[u]
                tag = " [candidatura inviata]" if u in prefs["applied"] else ""
                lines.append(f"• {title}{tag}\n  Scadenza: {fmt_deadline(deadline) if deadline else 'non indicata'}\n  {u}")
            return "I miei interpelli\n\n" + "\n\n".join(lines)

        def saved_copy(e=None):
            text = saved_text()
            if not text:
                notify("Non hai ancora salvato nessun interpello.")
                return
            try:
                page.run_task(clipboard.set, text)
                notify("Elenco copiato.")
            except Exception:
                notify("Copia non riuscita.")

        def saved_whatsapp(e=None):
            text = saved_text()
            if not text:
                notify("Non hai ancora salvato nessun interpello.")
                return
            open_url("https://wa.me/?text=" + quote(text))

        saved_tools.controls = [
            ft.TextButton(content="Copia elenco", icon=ft.Icons.CONTENT_COPY_ROUNDED, on_click=saved_copy),
            ft.TextButton(content="Invia su WhatsApp", icon=ft.Icons.SHARE_ROUNDED, on_click=saved_whatsapp)]

        def shortcut(icon, label, handler):
            return ft.Container(
                expand=True, ink=True, border_radius=16, height=62, on_click=handler,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(spacing=4, alignment=ft.MainAxisAlignment.CENTER,
                                  horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ft.Container(bgcolor=ft.Colors.with_opacity(0.13, BRAND_LIGHT), border_radius=12,
                                 padding=ft.Padding.symmetric(horizontal=10, vertical=2),
                                 content=ft.Icon(icon, size=21, color=BRAND_LIGHT)),
                    ft.Text(label, size=11, weight=ft.FontWeight.W_700, text_align=ft.TextAlign.CENTER,
                            max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)]))

        shortcuts_row = ft.Row(spacing=10, controls=[
            shortcut(ft.Icons.TRAVEL_EXPLORE_ROUNDED, "GPS", lambda e: open_menu_item(open_gps)),
            shortcut(ft.Icons.NOTIFICATIONS_ACTIVE_ROUNDED, "Notifiche", lambda e: open_push()),
            shortcut(ft.Icons.CALCULATE_ROUNDED, "Punteggio", lambda e: open_menu_item(lambda: open_calc(from_home=True))),
            shortcut(ft.Icons.GRID_VIEW_ROUNDED, "Funzioni", lambda e: open_menu(e)),
        ])

        stat_texts = {k: ft.Text("–", size=24, weight=ft.FontWeight.W_800, color=c)
                      for k, c in (("open", BRAND_LIGHT), ("soon", "#E8590C"), ("mine", GREEN))}

        stat_icons = {"soon": ft.Icons.TIMER_ROUNDED, "mine": ft.Icons.STAR_ROUNDED, "open": ft.Icons.EVENT_AVAILABLE_ROUNDED}
        stat_colors = {"open": BRAND_LIGHT, "soon": "#E8590C", "mine": GREEN}

        def stat_tile(key, label, handler):
            col = stat_colors[key]
            return ft.Container(
                expand=True, ink=True, border_radius=16, padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                on_click=handler, bgcolor=ft.Colors.with_opacity(0.10, col),
                border=ft.Border.all(1, ft.Colors.with_opacity(0.30, col)),
                content=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ft.Icon(stat_icons[key], size=22, color=col),
                    ft.Column(spacing=0, tight=True, controls=[
                        stat_texts[key], ft.Text(label, size=11.5, color=ft.Colors.ON_SURFACE_VARIANT)])]))

        def stat_filter(status):
            state["profile"] = ""
            state["status"] = status
            status_dropdown.value = status
            paint_pills()
            load_results(reset=True)

        stats_row = ft.Row(spacing=10, controls=[
            stat_tile("soon", "In scadenza", lambda e: stat_filter("soon")),
            stat_tile("mine", "Per te", lambda e: set_profile("ME")),
        ])

        def paint_stats():
            try:
                today_s = date.today().strftime("%Y-%m-%d")
                soon_s = (date.today() + timedelta(days=SOON_DAYS)).strftime("%Y-%m-%d")
                conn = db_connect()
                rows = conn.execute("SELECT title, cdc, deadline FROM interpelli "
                                    "WHERE deadline IS NOT NULL AND deadline >= ?", (today_s,)).fetchall()
                conn.close()
                stat_texts["open"].value = str(len(rows))
                stat_texts["soon"].value = str(sum(1 for r in rows if r[2][:10] <= soon_s
                                                   and status_of(r[2]) != "expired"))
                if prefs["classes"]:
                    # stessi criteri della lista «Per te» (classe nel titolo o nel campo classi, avviso ancora aperto)
                    parts, params = [], []
                    for c in prefs["classes"]:
                        parts.append("(cdc LIKE ? OR title LIKE ?)")
                        params += [f"%{c}%", f"%{c}%"]
                    conn = db_connect()
                    mine_rows = conn.execute("SELECT deadline FROM interpelli WHERE (" + " OR ".join(parts) + ") "
                                             "AND deadline IS NOT NULL AND deadline >= ?",
                                             params + [today_s]).fetchall()
                    conn.close()
                    # solo avvisi non scaduti (anche con l'ora: scadenza di oggi già passata = scaduto)
                    stat_texts["mine"].value = str(sum(1 for r in mine_rows if status_of(r[0]) != "expired"))
                else:
                    stat_texts["mine"].value = "–"
            except Exception as ex:
                print(f"Contatori non aggiornati: {ex}")

        filters_panel = ft.Column(spacing=10, visible=False, controls=[
            ft.Row(spacing=10, controls=[region_dropdown, province_dropdown]),
            ft.Row(spacing=10, controls=[status_dropdown]), sort_dropdown])
        filters_toggle = ft.TextButton(content="Filtri", icon=ft.Icons.TUNE_ROUNDED)

        def toggle_filters(e=None):
            filters_panel.visible = not filters_panel.visible
            filters_toggle.icon = (ft.Icons.KEYBOARD_ARROW_UP_ROUNDED if filters_panel.visible
                                   else ft.Icons.TUNE_ROUNDED)
            page.update()

        filters_toggle.on_click = toggle_filters

        filters = ft.Container(
            padding=ft.Padding.only(left=16, right=16, top=14, bottom=4),
            content=ft.Column(
                spacing=10,
                controls=[
                    shortcuts_row,
                    stats_row,
                    ft.Row(spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                           controls=[ft.Container(expand=True, content=pills_row), refresh_button, filters_toggle]),
                    classes_text,
                    saved_tools,
                    filters_panel,
                ],
            ),
        )

        # ---- Stato / progresso ---------------------------------------------
        status_text = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT, weight=ft.FontWeight.W_500,
                              expand=True)
        progress_bar = ft.ProgressBar(value=0, visible=False, bar_height=3, border_radius=3)
        # Tasto piccolo per nascondere/mostrare scorciatoie, contatori e filtri: più spazio agli avvisi.
        hide_filters_btn = ft.TextButton(
            content="Nascondi filtri", icon=ft.Icons.KEYBOARD_ARROW_UP_ROUNDED,
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=8, vertical=0)))

        def toggle_filters_block(e=None):
            filters.visible = not filters.visible
            prefs["filters_hidden"] = "" if filters.visible else "1"
            save_prefs()
            hide_filters_btn.content = "Nascondi filtri" if filters.visible else "Mostra filtri"
            hide_filters_btn.icon = (ft.Icons.KEYBOARD_ARROW_UP_ROUNDED if filters.visible
                                     else ft.Icons.KEYBOARD_ARROW_DOWN_ROUNDED)
            page.update()

        hide_filters_btn.on_click = toggle_filters_block
        if prefs.get("filters_hidden") == "1":              # ricorda la scelta anche dopo aver chiuso l'app
            filters.visible = False
            hide_filters_btn.content = "Mostra filtri"
            hide_filters_btn.icon = ft.Icons.KEYBOARD_ARROW_DOWN_ROUNDED

        status_row = ft.Container(
            padding=ft.Padding.symmetric(horizontal=18, vertical=6),
            content=ft.Column(spacing=6, controls=[progress_bar, ft.Row([status_text, hide_filters_btn])]),
        )

        # ---- Lista risultati -----------------------------------------------
        results = ft.Column(spacing=10)
        results_box = ft.Container(padding=ft.Padding.only(left=16, right=16, top=4, bottom=28), content=results)

        more_button = ft.Container(
            alignment=ft.Alignment.CENTER,
            padding=ft.Padding.only(top=6, bottom=6),
            content=ft.FilledTonalButton(
                content="Mostra altri", icon=ft.Icons.EXPAND_MORE_ROUNDED,
                on_click=lambda e: load_results(reset=False),
            ),
        )

        def empty_state(db_empty):
            if state["refreshing"]:
                return ft.Container(
                    alignment=ft.Alignment.CENTER,
                    padding=ft.Padding.only(top=48, left=24, right=24),
                    content=ft.Column(
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=14,
                        controls=[
                            ft.ProgressRing(width=34, height=34, stroke_width=4),
                            ft.Text("Sto cercando gli interpelli…", size=16, weight=ft.FontWeight.W_700,
                                    text_align=ft.TextAlign.CENTER),
                            ft.Text("I risultati compaiono qui man mano che li trovo.", size=13,
                                    color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER),
                        ],
                    ),
                )
            if db_empty:
                title, sub = "Nessun interpello scaricato", "Tocca il pulsante per scaricare gli avvisi di tutta Italia."
                action = ft.FilledButton("Scarica interpelli", icon=ft.Icons.CLOUD_DOWNLOAD_ROUNDED,
                                         on_click=lambda e: refresh())
            else:
                title, sub = "Nessun risultato", "Prova a cambiare ricerca o filtri."
                action = ft.TextButton("Azzera filtri", on_click=lambda e: reset_filters())
            return ft.Container(
                alignment=ft.Alignment.CENTER,
                padding=ft.Padding.only(top=48, left=24, right=24),
                content=ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10,
                    controls=[
                        ft.Icon(ft.Icons.SEARCH_OFF_ROUNDED, size=56, color=ft.Colors.OUTLINE),
                        ft.Text(title, size=16, weight=ft.FontWeight.W_700, text_align=ft.TextAlign.CENTER),
                        ft.Text(sub, size=13, color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER),
                        action,
                    ],
                ),
            )

        def badge(text, bgcolor, color, icon=None):
            row = []
            if icon:
                row.append(ft.Icon(icon, size=13, color=color))
            row.append(ft.Text(text, size=11, weight=ft.FontWeight.W_700, color=color))
            return ft.Container(
                content=ft.Row(row, spacing=4, tight=True),
                bgcolor=bgcolor,
                padding=ft.Padding.symmetric(horizontal=9, vertical=4),
                border_radius=8,
            )

        def meta_row(icon, text):
            return ft.Row(
                spacing=6, vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Icon(icon, size=14, color=ft.Colors.OUTLINE),
                    ft.Text(text, size=12, color=ft.Colors.ON_SURFACE_VARIANT, expand=True,
                            max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                ],
            )

        launcher = ft.UrlLauncher()

        def open_url(url):
            try:
                page.run_task(launcher.launch_url, url)
            except Exception:
                pass

        def build_card(row):
            title, url, region, source, target, published, deadline, cdc, post_type, doc_url, email, verified = row
            title = display_title(title)
            is_ata = target == "ATA"
            d_text, d_bg, d_fg, d_icon = deadline_info(deadline)
            if deadline and url in prefs["ocr_urls"]:
                d_text += " ⚠"                       # scadenza letta da un'immagine: da verificare nell'avviso
            status = status_of(deadline)
            mine = matches_classes(title, cdc, prefs["classes"])

            chips = [
                badge("ATA" if is_ata else "Docenti",
                      ft.Colors.SECONDARY_CONTAINER if is_ata else ft.Colors.PRIMARY_CONTAINER,
                      ft.Colors.ON_SECONDARY_CONTAINER if is_ata else ft.Colors.ON_PRIMARY_CONTAINER,
                      ft.Icons.WORK_ROUNDED if is_ata else ft.Icons.SCHOOL_ROUNDED),
            ]
            for code in [c.strip() for c in (cdc or "").split(",") if c.strip()]:
                chips.append(badge(cdc_label(code), ft.Colors.SURFACE_CONTAINER_HIGHEST, ft.Colors.ON_SURFACE_VARIANT))
            if mine:
                chips.append(badge("PER TE", GOLD, "#3B2A00", ft.Icons.STAR_ROUNDED))
            if url in prefs["applied"]:
                chips.append(badge("CANDIDATO", GREEN, ft.Colors.WHITE, ft.Icons.CHECK_ROUNDED))
            if is_new(published):
                chips.append(badge("NUOVO", GREEN, ft.Colors.WHITE))
            if verified:
                chips.append(badge("Date verificate", ft.Colors.SURFACE_CONTAINER_HIGHEST, GREEN, ft.Icons.VERIFIED_ROUNDED))

            hero = ft.Container(
                border_radius=14, bgcolor=d_bg, padding=ft.Padding.symmetric(horizontal=12, vertical=9),
                content=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ft.Icon(d_icon, size=22, color=d_fg),
                    ft.Column(spacing=0, tight=True, expand=True, controls=[
                        ft.Text(d_text, size=14, weight=ft.FontWeight.W_800, color=d_fg),
                        ft.Text(f"Pubblicato il {fmt_date(published)}" if published
                                else "Tocca per controllare sull'avviso", size=11, color=d_fg, opacity=0.8),
                    ]),
                ]),
            )
            body = [
                ft.Row(chips, spacing=6, wrap=True, run_spacing=6),
                ft.Text(title, size=15, weight=ft.FontWeight.W_700, max_lines=4,
                        overflow=ft.TextOverflow.ELLIPSIS),
                hero,
                meta_row(ft.Icons.PLACE_ROUNDED, f"{source} · {region}"),
            ]
            if post_type and post_type != "Non specificato":
                body.append(meta_row(ft.Icons.WORK_OUTLINE_ROUNDED, post_type))
            durata_txt = fmt_duration(DURATE.get(url))
            if durata_txt:
                body.append(meta_row(ft.Icons.TIMELAPSE_ROUNDED, durata_txt.replace("Incarico: ", "")))

            # Azioni come sul sito: documento originale e candidatura via email
            def tool_icon(icon, tip, **kw):
                return ft.IconButton(icon=icon, icon_size=20, icon_color=ft.Colors.OUTLINE, tooltip=tip, width=34, height=34, **kw)

            actions = []
            actions_head = [tool_icon(ft.Icons.LINK_ROUNDED, f"Fonte: {host_of(url)}", url=url)]
            if doc_url:
                actions_head.append(tool_icon(ft.Icons.DOWNLOAD_ROUNDED, "Documento originale", url=doc_url))
            candidati = None
            if email and status != "expired":
                mailto = build_mailto(email, title, cdc, prefs["name"] or "Candidato", prefs["phone"])
                candidati = ft.TextButton(content="Candidati", icon=ft.Icons.MAIL_OUTLINE_ROUNDED,
                                          style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=8)),
                                          on_click=lambda e, em=email, t=title, c=cdc, mt=mailto: apply_now(em, t, c, mt))
            def toggle(key, btn, on_icon, off_icon, color):
                lst = prefs[key]
                if url in lst:
                    lst.remove(url)
                else:
                    lst.append(url)
                    del lst[:-300]
                on = url in lst
                btn.icon = on_icon if on else off_icon
                btn.icon_color = color if on else ft.Colors.OUTLINE
                save_prefs()
                btn.update()

            def mark_button(key, on_icon, off_icon, color, tip):
                on = url in prefs[key]
                btn = ft.IconButton(icon=on_icon if on else off_icon, icon_size=21, tooltip=tip, width=34, height=34,
                                    icon_color=color if on else ft.Colors.OUTLINE)
                btn.on_click = lambda e, b=btn: toggle(key, b, on_icon, off_icon, color)
                return btn

            def share(e):
                open_url("https://wa.me/?text=" + quote(f"{title}\n{url}"))

            remind = reminder_url(title, url, deadline)
            if remind:
                actions.append(ft.IconButton(
                    icon=ft.Icons.ALARM_ADD_ROUNDED, icon_size=20, icon_color=ft.Colors.OUTLINE, width=34, height=34,
                    tooltip="Promemoria sul calendario (il giorno prima alle 18:00)",
                    on_click=lambda e, u=remind: open_url(u)))
            actions += [
                mark_button("fav", ft.Icons.BOOKMARK_ROUNDED, ft.Icons.BOOKMARK_BORDER_ROUNDED, GOLD, "Salva"),
                mark_button("applied", ft.Icons.CHECK_CIRCLE_ROUNDED, ft.Icons.CHECK_CIRCLE_OUTLINE_ROUNDED, GREEN,
                            "Candidatura inviata"),
                ft.IconButton(icon=ft.Icons.SHARE_ROUNDED, icon_size=19, icon_color=ft.Colors.OUTLINE, width=34, height=34,
                              tooltip="Condividi su WhatsApp", on_click=share),
            ]
            actions = ([candidati] if candidati else []) + actions_head + actions
            body.append(ft.Row(actions, spacing=0, wrap=True, run_spacing=0))

            return ft.Container(
                content=ft.Column(body, spacing=8),
                padding=ft.Padding.only(left=16, right=14, top=14, bottom=6),
                border_radius=22,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                border=ft.Border.all(1.5, STATUS_COLORS[status]) if status in ("active", "soon")
                else ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                shadow=ft.BoxShadow(blur_radius=14, offset=ft.Offset(0, 3),
                                    color=ft.Colors.with_opacity(0.10, ft.Colors.BLACK)),
                opacity=0.7 if status == "expired" else 1,
                ink=True,
                data=url,
                on_click=lambda e, u=url: open_interpello(u),
            )

        # ---- Apertura di un interpello: rilegge le date sulla pagina ----------
        detail_title = ft.Text("", size=15, weight=ft.FontWeight.W_700, max_lines=4,
                               overflow=ft.TextOverflow.ELLIPSIS)
        detail_body = ft.Column(tight=True, spacing=10)
        detail_open_btn = ft.FilledButton("Apri avviso", icon=ft.Icons.OPEN_IN_NEW_ROUNDED)
        detail_close_btn = ft.TextButton("Chiudi")
        detail_dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Controllo dell'avviso"),
            content=ft.Column(tight=True, spacing=12, controls=[detail_title, detail_body]),
            actions=[detail_close_btn, detail_open_btn],
        )

        def close_detail(e=None):
            close_dialog(detail_dlg)

        def go_to_notice(url):
            close_detail()
            open_url(url)

        detail_close_btn.on_click = close_detail

        def date_line(icon, label, value_text, note, color=None):
            col = [ft.Text(value_text, size=14, weight=ft.FontWeight.W_700, color=color)]
            if note:
                col.append(ft.Text(note, size=11, color=ft.Colors.ON_SURFACE_VARIANT, italic=True))
            return ft.Row(
                spacing=10, vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Icon(icon, size=20, color=ft.Colors.PRIMARY),
                    ft.Column(spacing=1, tight=True, expand=True,
                              controls=[ft.Text(label, size=11, color=ft.Colors.ON_SURFACE_VARIANT)] + col),
                ],
            )

        def replace_card(url):
            """Ricostruisce solo la scheda toccata, senza perdere la posizione nella lista."""
            try:
                conn = db_connect()
                row = conn.execute(
                    "SELECT title, url, region, source, target, published, deadline, cdc, post_type, doc_url, email, verified "
                    "FROM interpelli WHERE url = ?", (url,)).fetchone()
                conn.close()
                if not row:
                    return
                for i, ctl in enumerate(results.controls):
                    if getattr(ctl, "data", None) == url:
                        results.controls[i] = build_card(row)
                        break
            except Exception:
                pass

        def show_verification(url, row_title, stored_pub, stored_deadline, info, stored_target=None, stored_cdc=None):
            if info is None:
                detail_body.controls = [
                    date_line(ft.Icons.CALENDAR_TODAY_ROUNDED, "Pubblicazione",
                              fmt_date(stored_pub) if stored_pub else "Non indicata",
                              "Non verificata: la pagina non risponde"),
                    date_line(ft.Icons.EVENT_BUSY_ROUNDED, "Scadenza",
                              fmt_deadline(stored_deadline) if stored_deadline else "Non indicata",
                              "Non verificata: la pagina non risponde"),
                    ft.Text("Controlla la connessione e riprova, oppure apri l'avviso e verifica le date.",
                            size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ]
                return

            pub, deadline = info["published"], info["deadline"]
            d_text, _, _, _ = deadline_info(deadline)
            lines = [
                date_line(ft.Icons.CALENDAR_TODAY_ROUNDED, "Data di pubblicazione",
                          fmt_date(pub) if pub else "Non trovata nella pagina",
                          f"Letta da: {info['published_src']}" if pub else "Controllala nell'avviso"),
                date_line(ft.Icons.EVENT_BUSY_ROUNDED, "Scadenza per la candidatura",
                          fmt_deadline(deadline) if deadline else "Non trovata nella pagina",
                          (f"«…{info['deadline_src']}…»" if "OCR" not in (info.get("deadline_src") or "") else
                           "Letta da un'immagine con il riconoscimento del testo: controlla nell'avviso") if deadline else
                          "Potrebbe essere scritta solo nell'allegato: aprilo per controllare",
                          color=STATUS_COLORS[status_of(deadline)] if deadline else None),
            ]
            if deadline:
                lines.append(ft.Text(d_text, size=12, weight=ft.FontWeight.W_600))

            # profilo e classe riletti dall'avviso (correggono l'elenco se serve)
            profile = "Personale ATA" if info.get("target") == "ATA" else "Docenti"
            cdc_txt = ", ".join(cdc_label(c.strip()) for c in (info.get("cdc") or "").split(",") if c.strip())
            note = None
            if stored_target and stored_target != info.get("target"):
                was = "Personale ATA" if stored_target == "ATA" else "Docenti"
                note = f"Corretto: nell'elenco risultava «{was}»"
            lines.append(date_line(ft.Icons.BADGE_ROUNDED, "Profilo e classe di concorso",
                                   profile + (f" · {cdc_txt}" if cdc_txt else ""), note))
            if info.get("doc_url"):
                lines.append(ft.Text("Nell'avviso è presente un allegato: se la scadenza è indicata solo lì, "
                                     "controllala nel documento.", size=11, color=ft.Colors.ON_SURFACE_VARIANT))
            detail_body.controls = lines

        def open_interpello(url):
            try:
                conn = db_connect()
                row = conn.execute("SELECT title, published, deadline, target, cdc FROM interpelli WHERE url = ?",
                                   (url,)).fetchone()
                conn.close()
            except sqlite3.Error:
                row = None
            row_title, stored_pub, stored_deadline, stored_target, stored_cdc = row if row else ("", "", None, None, None)

            detail_title.value = row_title
            detail_body.controls = [
                ft.Row(spacing=12, controls=[
                    ft.ProgressRing(width=20, height=20, stroke_width=3),
                    ft.Text("Controllo le date sulla pagina dell'avviso…", size=13),
                ])
            ]
            detail_open_btn.on_click = lambda e, u=url: go_to_notice(u)
            show_dialog(detail_dlg)

            def worker():
                info = verify_interpello(url, stored_pub or None, row_title)
                if info is not None and info.get("not_interpello"):
                    # bollettino delle nomine o simili: non è un interpello, via dall'elenco
                    try:
                        conn = db_connect()
                        conn.execute("DELETE FROM interpelli WHERE url = ?", (url,))
                        conn.commit()
                        conn.close()
                    except sqlite3.Error:
                        pass
                    results.controls[:] = [c for c in results.controls if getattr(c, "data", None) != url]
                    detail_body.controls = [ft.Text(
                        "Questo avviso non è un interpello (bollettino delle nomine): l'ho tolto dall'elenco.",
                        size=13)]
                    page.update()
                    return
                if info is not None:
                    try:
                        conn = db_connect()
                        conn.execute(
                            "UPDATE interpelli SET published = ?, deadline = ?, doc_url = ?, email = ?, "
                            "target = ?, cdc = ?, verified = 1 WHERE url = ?",
                            (info["published"], info["deadline"], info["doc_url"] or "", info["email"] or "",
                             info["target"], info["cdc"], url))
                        conn.commit()
                        conn.close()
                    except sqlite3.Error:
                        pass
                    replace_card(url)
                show_verification(url, row_title, stored_pub, stored_deadline, info, stored_target, stored_cdc)
                page.update()

            threading.Thread(target=worker, daemon=True).start()

        # ---- Query ----------------------------------------------------------
        def build_query():
            where = ["1=1"]
            params = []

            for token in state_search_tokens():
                clause = "title LIKE ? OR cdc LIKE ? OR source LIKE ? OR region LIKE ?"
                params.extend([f"%{token}%"] * 4)
                alias = CDC_SEARCH_ALIASES.get(token.lower())
                if alias:                      # cercando "motoria" trova anche la classe EEEM
                    clause += " OR cdc LIKE ?"
                    params.append(f"%{alias}%")
                where.append("(" + clause + ")")

            if state["profile"] == "ME":
                if prefs["classes"]:
                    parts = []
                    for c in prefs["classes"]:
                        parts.append("(cdc LIKE ? OR title LIKE ?)")
                        params.extend([f"%{c}%", f"%{c}%"])
                    where.append("(" + " OR ".join(parts) + ")")
                else:
                    where.append("1=0")
            elif state["profile"] == "SAVED":
                saved = list(dict.fromkeys(prefs["fav"] + prefs["applied"]))
                if saved:
                    where.append("url IN (" + ",".join("?" * len(saved)) + ")")
                    params.extend(saved)
                else:
                    where.append("1=0")
            elif state["profile"]:
                where.append("target = ?")
                params.append(state["profile"])
            if state["region"]:
                where.append("region = ?")
                params.append(state["region"])
            if state["province"]:
                where.append("source = ?")
                params.append(state["province"])

            today = date.today()
            today_s = today.strftime("%Y-%m-%d")
            if state["status"] == "active":
                where.append("(deadline IS NULL OR deadline = '' OR deadline >= ?)")
                params.append(today_s)
            elif state["status"] == "soon":
                where.append("(deadline >= ? AND substr(deadline, 1, 10) <= ?)")
                params.extend([today_s, (today + timedelta(days=SOON_DAYS)).strftime("%Y-%m-%d")])
            elif state["status"] == "expired":
                where.append("(deadline IS NOT NULL AND deadline != '' AND deadline < ?)")
                params.append(today_s)
            return " AND ".join(where), params

        def order_clause():
            # una data di pubblicazione nel futuro (errore di lettura) non deve portare l'avviso in cima
            pub_desc = f"MIN(published, '{date.today().isoformat()}') DESC"
            if state["sort"] == "deadline":
                today_s = date.today().strftime("%Y-%m-%d")      # prima i aperti per scadenza più vicina, poi senza data, poi scaduti
                return (f"CASE WHEN deadline >= '{today_s}' THEN 0 WHEN deadline IS NULL OR deadline = '' THEN 1 "
                        "ELSE 2 END, deadline ASC, " + pub_desc + ", id DESC")
            if state["sort"] == "mine":
                # prima gli avvisi ancora aperti per le mie classi (scadenza più vicina), poi tutti gli altri per data
                today_s = date.today().strftime("%Y-%m-%d")
                cls = [c for c in prefs["classes"] if re.fullmatch(r"[A-Za-z0-9]{2,6}", str(c))]
                if cls:
                    cond = " OR ".join(f"cdc LIKE '%{c}%' OR title LIKE '%{c}%'" for c in cls)
                    return (f"CASE WHEN ({cond}) AND deadline >= '{today_s}' THEN 0 ELSE 1 END, "
                            f"CASE WHEN ({cond}) AND deadline >= '{today_s}' THEN deadline END ASC, {pub_desc}, id DESC")
            if state["profile"] == "ME":
                # «Per me»: prima gli avvisi ancora aperti, con la scadenza più vicina (anche se senza data di
                # pubblicazione), poi gli altri per data
                today_s = date.today().strftime("%Y-%m-%d")
                return (f"CASE WHEN deadline >= '{today_s}' THEN 0 ELSE 1 END, "
                        f"CASE WHEN deadline >= '{today_s}' THEN deadline END ASC, {pub_desc}, id DESC")
            return pub_desc + ", id DESC"

        def state_search_tokens():
            return [t for t in (search_input.value or "").strip().split() if t]

        load_lock = threading.RLock()

        # Il diff di Flet può andare in errore («list index out of range») se un altro thread cambia la lista dei
        # risultati proprio mentre la pagina si aggiorna (digitando nella ricerca mentre si carica). Tutti gli
        # aggiornamenti passano dallo stesso lucchetto con cui load_results modifica la lista.
        try:
            _page_update = page.update

            def _locked_update(*args, **kwargs):
                with load_lock:
                    return _page_update(*args, **kwargs)

            page.update = _locked_update
        except Exception:
            pass

        def load_results(reset=True, live=False):
            """reset: riparte dall'inizio · live: ricarica quanto già mostrato (durante la ricerca) · altrimenti 'mostra altri'."""
            with load_lock:
                try:
                    if reset:
                        state["shown"] = 0
                        offset, limit = 0, PAGE_SIZE
                    elif live:
                        offset, limit = 0, max(state["shown"], PAGE_SIZE)
                    else:
                        offset, limit = state["shown"], PAGE_SIZE

                    where, params = build_query()
                    conn = db_connect()
                    total_filtered = conn.execute(f"SELECT COUNT(*) FROM interpelli WHERE {where}", params).fetchone()[0]
                    total_in_db = conn.execute("SELECT COUNT(*) FROM interpelli").fetchone()[0]
                    rows = conn.execute(
                        "SELECT title, url, region, source, target, published, deadline, cdc, post_type, doc_url, email, verified "
                        f"FROM interpelli WHERE {where} ORDER BY {order_clause()} LIMIT ? OFFSET ?",
                        params + [limit, offset],
                    ).fetchall()
                    conn.close()

                    if reset or live:
                        results.controls.clear()
                        state["shown"] = 0
                    elif results.controls and results.controls[-1] is more_button:
                        results.controls.pop()

                    for row in rows:
                        results.controls.append(build_card(row))
                    state["shown"] += len(rows)

                    if not results.controls:
                        results.controls.append(empty_state(total_in_db == 0))
                    elif state["shown"] < total_filtered:
                        results.controls.append(more_button)

                    if not state["refreshing"]:
                        if total_filtered:
                            status_text.value = f"{total_filtered} interpelli · mostrati {state['shown']}"
                        else:
                            status_text.value = ""
                    if reset and not live:
                        try:
                            page.run_task(home_view.scroll_to, offset=0, duration=0)
                        except Exception:
                            pass
                    update_reset_visibility()
                    paint_stats()
                    page.update()
                except Exception as ex:
                    status_text.value = f"Errore nel caricamento: {ex}"
                    page.update()

        # ---- Eventi filtri --------------------------------------------------
        def update_reset_visibility():
            reset_button.visible = bool(state["profile"] or state["region"] or state["province"] or state["status"]
                                        or (search_input.value or "").strip())

        reset_button.on_click = lambda e: reset_filters()

        def refresh_classes_text():
            if prefs["classes"]:
                classes_text.value = "Le mie classi: " + ", ".join(prefs["classes"])
            else:
                classes_text.value = "Apri il menù ☰ → «Le mie classi» per scegliere le tue classi"

        def set_profile(key):
            if key == "ME" and not prefs["classes"]:
                open_settings()
                return
            state["profile"] = key
            paint_pills()
            load_results(reset=True)

        def reset_filters():
            state["profile"] = ""
            state["region"] = ""
            state["province"] = ""
            state["status"] = ""
            search_input.value = ""
            clear_button.visible = False
            region_dropdown.value = ""
            fill_provinces("")
            status_dropdown.value = ""
            paint_pills()
            load_results(reset=True)

        # ---- Impostazioni: classi di concorso e dati per le candidature ----
        classes_field = ft.TextField(
            label="Classi di concorso",
            hint_text="es. A028, A022, ADSS",
            helper="Separale con virgole o spazi",
        )
        name_field = ft.TextField(label="Nome e cognome (per le candidature)")
        phone_field = ft.TextField(label="Telefono (facoltativo)")
        theme_dropdown = ft.Dropdown(
            label="Aspetto", value="",
            options=[ft.DropdownOption(key="", text="Come il telefono"),
                     ft.DropdownOption(key="light", text="Chiaro"),
                     ft.DropdownOption(key="dark", text="Scuro")])

        def close_settings(e=None):
            close_dialog(dlg)

        clipboard = ft.Clipboard()

        def copy_classes():
            text = ", ".join(parse_classes(classes_field.value))
            if not text:
                notify("Scrivi prima almeno una classe di concorso.")
                return
            try:
                page.run_task(clipboard.set, text)
                notify(f"Copiato: {text}")
            except Exception:
                notify("Copia non riuscita: seleziona e copia il testo a mano.")

        # ---- Documenti allegati alle candidature (restano sul telefono, nella memoria privata dell'app) -----------
        DOC_KINDS = (("identita", "Documento d'identità"), ("cv", "Curriculum vitae"))
        doc_picker = ft.FilePicker()
        doc_share = ft.Share()
        doc_labels = {k: ft.Text("", size=12, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
                      for k, _ in DOC_KINDS}
        doc_pick_btns = {k: ft.TextButton(content="Scegli") for k, _ in DOC_KINDS}
        doc_del_btns = {k: ft.TextButton(content="Rimuovi") for k, _ in DOC_KINDS}

        def doc_info(kind):
            v = prefs.get("doc_" + kind) or ""
            path, _, name = v.partition("\n")
            return (path, name or os.path.basename(path)) if path and os.path.exists(path) else None

        def attached_docs():
            return [d for d in (doc_info(k) for k, _ in DOC_KINDS) if d]

        def paint_docs():
            for k, _ in DOC_KINDS:
                d = doc_info(k)
                doc_labels[k].value = d[1] if d else "nessun file"
                doc_pick_btns[k].content = "Cambia" if d else "Scegli"
                doc_del_btns[k].visible = bool(d)
            page.update()

        async def pick_doc(kind):
            try:
                files = await doc_picker.pick_files(dialog_title="Scegli il file", with_data=True, allow_multiple=False)
            except Exception:
                notify("Non riesco ad aprire la scelta del file.")
                return
            if not files:
                return
            f = files[0]
            data = f.bytes
            try:
                if data is None and f.path:
                    with open(f.path, "rb") as fh:
                        data = fh.read()
            except Exception:
                data = None
            if not data:
                notify("Non sono riuscito a leggere il file.")
                return
            if len(data) > 15_000_000:
                notify("File troppo grande (massimo 15 MB).")
                return
            try:
                base = await ft.StoragePaths().get_application_support_directory()
                folder = os.path.join(base, "documenti")
                os.makedirs(folder, exist_ok=True)
                old = doc_info(kind)
                ext = os.path.splitext(f.name or "")[1].lower()[:6]
                dest = os.path.join(folder, kind + ext)
                with open(dest, "wb") as fh:
                    fh.write(data)
                if old and old[0] != dest:
                    try:
                        os.remove(old[0])
                    except OSError:
                        pass
                prefs["doc_" + kind] = dest + "\n" + (f.name or kind + ext)
                save_prefs()
            except Exception:
                notify("Non sono riuscito a salvare il file sul telefono.")
                return
            paint_docs()

        def remove_doc(kind):
            d = doc_info(kind)
            if d:
                try:
                    os.remove(d[0])
                except OSError:
                    pass
            prefs["doc_" + kind] = ""
            save_prefs()
            paint_docs()

        for _k, _ in DOC_KINDS:
            doc_pick_btns[_k].on_click = lambda e, k=_k: page.run_task(pick_doc, k)
            doc_del_btns[_k].on_click = lambda e, k=_k: remove_doc(k)

        def docs_section():
            rows = [ft.Text("Allegati per «Candidati»", size=13, weight=ft.FontWeight.W_600),
                    ft.Text("Restano solo sul tuo telefono. Con «Candidati» si apre la condivisione con i file già "
                            "allegati: scegli l'app di posta e invia.", size=11, color=ft.Colors.ON_SURFACE_VARIANT)]
            for k, label in DOC_KINDS:
                rows.append(ft.Text(label, size=12.5))
                rows.append(ft.Row(spacing=4, controls=[doc_labels[k], doc_pick_btns[k], doc_del_btns[k]]))
            return ft.Column(tight=True, spacing=2, controls=rows)

        async def send_with_docs(email, title, cdc, docs):
            subject, body = build_mail_parts(title, cdc, prefs["name"] or "Candidato", prefs["phone"], allegati=True)
            try:
                await ft.Clipboard().set(email)
                notify(f"Indirizzo copiato: incollalo nel campo «A» ({email})")
            except Exception:
                notify(f"Scrivi a: {email}")
            try:
                await doc_share.share_files([ft.ShareFile.from_path(p, name=n) for p, n in docs],
                                            title="Candidati", text=body, subject=subject)
            except Exception:
                notify("Non riesco ad aprire la condivisione: usa «Candidati» senza allegati o allega a mano.")

        def apply_now(email, title, cdc, mailto):
            docs = attached_docs()
            if docs:
                page.run_task(send_with_docs, email, title, cdc, docs)
            else:
                open_url(mailto)

        def save_settings(e=None):
            prefs["classes"] = parse_classes(classes_field.value)
            prefs["name"] = (name_field.value or "").strip()
            prefs["phone"] = (phone_field.value or "").strip()
            prefs["theme"] = theme_dropdown.value or ""
            apply_theme()
            save_prefs()
            if prefs.get("push") == "1":
                page.run_task(push_resync)               # le classi sono cambiate: si aggiornano i tag
            refresh_classes_text()
            if state["profile"] == "ME" and not prefs["classes"]:
                state["profile"] = ""
                paint_pills()
            close_dialog(dlg)
            load_results(reset=True)

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Le mie classi"),
            content=ft.Column(
                tight=True, spacing=12,
                controls=[
                    ft.Text("Servono al filtro «Per me»: vedi solo gli interpelli di queste classi.",
                            size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    classes_field, name_field, phone_field, docs_section(), theme_dropdown,
                ],
            ),
            actions=[ft.TextButton("Annulla", on_click=close_settings),
                     ft.FilledButton("Salva", on_click=save_settings)],
        )

        def open_settings(e=None):
            classes_field.value = ", ".join(prefs["classes"])
            name_field.value = prefs["name"]
            phone_field.value = prefs["phone"]
            theme_dropdown.value = prefs["theme"]
            paint_docs()
            show_dialog(dlg)

        settings_button.on_click = open_settings

        # ---- «Dove mi conviene fare le GPS?» ---------------------------------
        gps_class_field = ft.TextField(label="Classe di concorso", hint_text="es. A028", max_length=6, expand=True,
                                       capitalization=ft.TextCapitalization.CHARACTERS,
                                       prefix_icon=ft.Icons.SCHOOL_ROUNDED, border_radius=14)
        gps_score_field = ft.TextField(label="Il tuo punteggio GPS", hint_text="es. 42,5",
                                       keyboard_type=ft.KeyboardType.NUMBER,
                                       prefix_icon=ft.Icons.STAR_ROUNDED, border_radius=14)
        gps_hint = ft.Text("", size=12.5, color=ft.Colors.ERROR)

        def gps_values():
            cls = (gps_class_field.value or "").strip().upper()
            score = (gps_score_field.value or "").strip().replace(",", ".")
            try:
                num = float(score)
            except ValueError:
                num = None
            return cls, score, num

        def gps_open(url):
            open_url(url)

        gps_data = load_gps_best() or {}

        def gps_data_info():
            prov = (gps_data or {}).get("province", {})
            gui = sum(1 for v in prov.values() for k in v.get("classi", {}) if "#GUI" in k)
            return {"province": len(prov), "gui": gui, "agg": (gps_data or {}).get("aggiornato", "?")}

        def gps_data_text():
            i = gps_data_info()
            return f"dati del {i['agg']} · {i['province']} province · {i['gui']} graduatorie GUI"
        gps_fascia = ft.Dropdown(
            label="Fascia", value="II", expand=True, border_radius=14,
            options=[ft.DropdownOption(key=k, text=v) for k, v in GPS_FASCE.items()],
        )
        gps_region = ft.Dropdown(
            label="Regione", value="", border_radius=14,
            options=[ft.DropdownOption(key="", text="Tutta Italia")]
                    + [ft.DropdownOption(key=r, text=r) for r in sorted(SOURCES.keys())],
        )
        gps_province = ft.Dropdown(
            label="Provincia", value="", border_radius=14,
            options=[ft.DropdownOption(key="", text="Tutte le province")]
                    + [ft.DropdownOption(key=p, text=p) for p in sorted(gps_data.get("province", {}))])
        gps_riserva = ft.Switch(label="Considera la riserva del 15%", value=True)
        gps_tipo = ft.Dropdown(
            label="Graduatoria del sostegno", value="GPS", border_radius=14,
            options=[ft.DropdownOption(key="GPS", text="GPS (con specializzazione sul sostegno)"),
                     ft.DropdownOption(key="GUI", text="GUI (senza specializzazione: incrocio)")])
        gps_tipo_box = ft.Column(visible=False, spacing=6, controls=[
            gps_tipo,
            ft.Text("Per il sostegno i bollettini hanno due graduatorie: la GPS, di chi ha la specializzazione, e la "
                    "GUI (incrocio), dove entra chi non ce l'ha usando il punteggio della graduatoria di origine. "
                    "Hanno soglie diverse, quindi scegli quella in cui sei.", size=11.5,
                    color=ft.Colors.ON_SURFACE_VARIANT)])

        def sync_tipo(e=None):
            is_ad = (gps_class_field.value or "").strip().upper().startswith("AD")
            gps_tipo_box.visible = is_ad
            if not is_ad:
                gps_tipo.value = "GPS"
            try:
                page.update()
            except Exception:
                pass

        gps_class_field.on_change = sync_tipo

        def _keep(e=None):
            """Registra la scelta fatta nei menù a tendina (alcune versioni non la inviano senza un gestore)."""
            try:
                page.update()
            except Exception:
                pass

        for _dd in (gps_tipo, gps_fascia, gps_region, gps_province):
            _dd.on_select = _keep
        gps_riserva.on_change = _keep
        gps_profiles_row = ft.Row(wrap=True, spacing=6, run_spacing=6)
        gps_state = {"rows": {}}

        def profile_label(p):
            return (f"{p['c']}{' ' + p['t'] if p.get('t') else ''} · {GPS_FASCE.get(p['f'], p['f'])} · "
                    f"{p['s'].replace('.', ',')}")

        def use_profile(p):
            gps_class_field.value = p["c"]
            gps_fascia.value = p["f"]
            gps_score_field.value = p["s"]
            sync_tipo()
            if p["c"].startswith("AD"):
                gps_tipo.value = p.get("t", "GPS")
            run_gps()

        def drop_profile(p):
            prefs["profiles"] = [q for q in prefs["profiles"] if q != p]
            save_prefs()
            paint_profiles()
            page.update()

        def paint_profiles():
            chips = []
            for p in prefs["profiles"]:
                chips.append(ft.Container(
                    border_radius=18, bgcolor=ft.Colors.SECONDARY_CONTAINER, ink=True,
                    padding=ft.Padding.only(left=12, right=2, top=2, bottom=2),
                    on_click=lambda e, p=p: use_profile(p),
                    content=ft.Row(tight=True, spacing=0, controls=[
                        ft.Text(profile_label(p), size=12, weight=ft.FontWeight.W_600,
                                color=ft.Colors.ON_SECONDARY_CONTAINER),
                        ft.IconButton(icon=ft.Icons.CLOSE_ROUNDED, icon_size=15, tooltip="Elimina",
                                      on_click=lambda e, p=p: drop_profile(p))])))
            gps_profiles_row.controls = chips
            gps_profiles_row.visible = bool(chips)

        def save_profile(e=None):
            cls, score, num = gps_values()
            num = parse_score(score)
            if not re.fullmatch(r"[A-Z0-9]{3,5}", cls) or num is None:
                gps_hint.value = "Scrivi classe e punteggio prima di salvare il profilo."
                page.update()
                return
            p = {"c": cls, "f": gps_fascia.value or "II", "s": score}
            if cls.startswith("AD"):
                p["t"] = gps_tipo.value or "GPS"
            if p not in prefs["profiles"]:
                prefs["profiles"] = (prefs["profiles"] + [p])[-8:]
            gps_hint.value = ""
            save_prefs()
            paint_profiles()
            page.update()

        gps_compare_pick = [ft.Dropdown(label=f"Provincia {i}", value="", expand=True, dense=True, border_radius=14,
                                        options=[ft.DropdownOption(key="", text="—")]) for i in (1, 2, 3)]
        gps_compare_out = ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.START)
        gps_compare_card = ft.Container(visible=False)
        gps_stats_card = ft.Container(visible=False)

        def paint_compare(e=None):
            cols = []
            for dd in gps_compare_pick:
                r = gps_state["rows"].get(dd.value or "")
                if not r:
                    continue
                color = GREEN if r["esito"] == "si" else ("#E08A00" if r["esito"] == "forse" else ft.Colors.ERROR)
                label = {"si": "Ci saresti", "forse": "Forse", "no": "Troppo alto"}[r["esito"]]
                cols.append(ft.Container(
                    expand=True, padding=10, border_radius=14, bgcolor=ft.Colors.with_opacity(0.10, color),
                    content=ft.Column(spacing=3, controls=[
                        ft.Text(r["provincia"], size=13, weight=ft.FontWeight.W_800),
                        ft.Text(label, size=12, weight=ft.FontWeight.W_700, color=color),
                        ft.Text(f"Ultimo: {fmt_score(r['soglia'])}", size=11.5),
                        ft.Text(f"Nomine: {r['nomine']}", size=11.5),
                        ft.Text((f"Margine: +{fmt_score(r['margine'])}" if r["margine"] >= 0
                                 else f"Mancano: {fmt_score(r['mancano'] or abs(r['margine']))}"), size=11.5)])))
            gps_compare_out.controls = cols
            try:
                page.update()
            except Exception:
                pass

        for dd in gps_compare_pick:
            dd.on_select = paint_compare
        gps_results = ft.Column(spacing=10)
        gps_summary = ft.Container(visible=False)
        gps_info = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT, visible=False)

        def stat_tile(value, label, color):
            return ft.Container(
                expand=True, padding=ft.Padding.symmetric(horizontal=8, vertical=12), border_radius=16,
                bgcolor=ft.Colors.with_opacity(0.12, color),
                content=ft.Column(spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ft.Text(str(value), size=26, weight=ft.FontWeight.W_800, color=color),
                    ft.Text(label, size=11.5, weight=ft.FontWeight.W_600, color=color,
                            text_align=ft.TextAlign.CENTER),
                ]),
            )

        def outlook_text(r, score):
            """«Con X punti: nominato dal turno N» in base ai bollettini già usciti."""
            n = r.get("n_turni", 0)
            if not n:
                return ""
            if r.get("turno_si"):
                t = r["turno_si"]
                return (f"Con {fmt_score(score)} punti eri già nominabile al turno {t}" if t == r["soglie"][0][0]
                        else f"Con {fmt_score(score)} punti la nomina arriva dal turno {t} (letti {n} turni)")
            if r.get("turno_forse"):
                return f"Dal turno {r['turno_forse']} forse, a seconda dei riservisti (letti {n} turni)"
            return f"Finora nessun turno arriva a {fmt_score(score)} punti (letti {n} turni): serve aspettare i prossimi"

        def gps_row(i, r, score):
            if r["esito"] == "si":
                color, verdict, icon = GREEN, f"Ci saresti · +{fmt_score(r['margine'])} punti", ft.Icons.CHECK_CIRCLE_ROUNDED
            elif r["esito"] == "forse":
                color, verdict, icon = "#E08A00", "Forse · dipende dalla riserva", ft.Icons.HELP_ROUNDED
            else:
                color, verdict, icon = ft.Colors.ERROR, f"Ti mancano {fmt_score(r['mancano'])} punti", ft.Icons.CANCEL_ROUNDED
            soglia = r["soglia"] or 1
            fill = max(0.04, min(1.0, score / soglia)) if soglia else 1.0
            last = (f"Ultimo nominato: {fmt_score(r['soglia'])} punti (posiz. {r['ultima']})"
                    + (f" · con riserva piena {fmt_score(r['minima'])}" if r["escluse"] else ""))
            return ft.Container(
                border_radius=18, clip_behavior=ft.ClipBehavior.HARD_EDGE,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                shadow=ft.BoxShadow(blur_radius=8, offset=ft.Offset(0, 2),
                                    color=ft.Colors.with_opacity(0.07, ft.Colors.BLACK)),
                content=ft.Row(spacing=0, controls=[
                    ft.Container(width=6, bgcolor=color),
                    ft.Container(expand=True, padding=ft.Padding.symmetric(horizontal=14, vertical=12),
                                 content=ft.Column(spacing=6, controls=[
                        ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                            ft.Text(str(i), size=12, weight=ft.FontWeight.W_700, color=ft.Colors.OUTLINE),
                            ft.Column(expand=True, spacing=0, controls=[
                                ft.Text(r["provincia"], size=16, weight=ft.FontWeight.W_800),
                                ft.Text(f"{r['regione']} · {r['nomine']} nomine", size=11.5,
                                        color=ft.Colors.ON_SURFACE_VARIANT),
                            ]),
                            ft.Icon(icon, color=color, size=24),
                        ]),
                        ft.Text(verdict, size=13, weight=ft.FontWeight.W_700, color=color),
                        ft.ProgressBar(value=fill, color=color, bgcolor=ft.Colors.with_opacity(0.15, color),
                                       bar_height=6, border_radius=3),
                        ft.Text(last, size=11.5, color=ft.Colors.ON_SURFACE_VARIANT),
                        *([ft.Text(f"Riserva 15% (sul totale, cumulata): tolti {r['escluse']} posti su {r['chiamati']} chiamati della classe "
                                   + ("(riservisti riconosciuti dal salto di posizione)" if r.get("rilevata")
                                      else "(dai punteggi più bassi)"), size=11.5,
                                   color=ft.Colors.ON_SURFACE_VARIANT)] if r.get("escluse") else []),
                        ft.Text(outlook_text(r, score), size=12, weight=ft.FontWeight.W_700, color=color),
                        *([ft.Text("Per turno, ultimo nominato: " + " → ".join(
                            f"{b}° {fmt_score(v)}" for b, v in r["turni"]), size=11.5,
                            color=ft.Colors.ON_SURFACE_VARIANT)] if len(r.get("turni", [])) > 1 else []),
                    ])),
                ]),
            )

        def run_gps(e=None):
            gps_results.controls = []
            gps_summary.visible = False
            gps_info.visible = False
            gps_compare_card.visible = False
            gps_stats_card.visible = False
            gps_share_row.visible = False
            cls, score, num = gps_values()
            num = parse_score(score)
            if not re.fullmatch(r"[A-Z0-9]{3,5}", cls) or num is None:
                gps_hint.value = "Scrivi la classe di concorso (es. A028) e il punteggio (es. 42,5)."
            else:
                gps_hint.value = ""
                prefs["gps_class"], prefs["gps_score"] = cls, score
                save_prefs()
                fascia = gps_fascia.value or "II"
                tipo = gps_tipo.value if cls.startswith("AD") else "GPS"
                rows = gps_rank(gps_data, cls, fascia, num, gps_region.value or "",
                                riserva=GPS_RISERVA if gps_riserva.value else 0.0, tipo=tipo)
                if gps_province.value:
                    rows = [r for r in rows if r["provincia"] == gps_province.value]
                gps_info.visible = True
                if not rows and tipo == "GUI" and cls.startswith("AD") and not gps_data_info()["gui"]:
                    gps_info.value = ("I dati caricati nell'app non contengono le graduatorie GUI (" + gps_data_text()
                                      + "). Premi «Aggiorna i bollettini» qui sotto per scaricare i dati più recenti.")
                elif not rows:
                    gps_info.value = (f"Nessuna nomina trovata per {cls}{' · ' + tipo if cls.startswith('AD') else ''} "
                                      f"({GPS_FASCE.get(fascia, '')}) nelle province con dati. "
                                      "Controlla la sigla della classe o cambia fascia.")
                else:
                    yes = sum(1 for r in rows if r["esito"] == "si")
                    maybe = sum(1 for r in rows if r["esito"] == "forse")
                    no = len(rows) - yes - maybe
                    gps_summary.content = ft.Column(spacing=8, controls=[
                        ft.Text(f"{cls}{' · ' + tipo if cls.startswith('AD') else ''} · {GPS_FASCE.get(fascia, '')} · {fmt_score(num)} punti",
                                size=13, weight=ft.FontWeight.W_700),
                        ft.Row(spacing=8, controls=[stat_tile(yes, "Ci saresti", GREEN),
                                                    stat_tile(maybe, "Forse", "#E08A00"),
                                                    stat_tile(no, "Troppo alto", ft.Colors.ERROR)]),
                    ])
                    gps_summary.visible = True
                    gps_results.controls = [gps_row(i, r, num) for i, r in enumerate(rows[:80], 1)]
                    gps_state["rows"] = {r["provincia"]: r for r in rows}
                    gps_state["text"] = (f"GPS {cls}, {GPS_FASCE.get(fascia, '')}, {fmt_score(num)} punti:\n" + "\n".join(
                        f"• {r['provincia']}: " + {"si": "ci saresti", "forse": "forse",
                                                   "no": "troppo alto"}[r["esito"]]
                        + (f" (dal turno {r['turno_si']})" if r.get("turno_si") else "")
                        + f" (ultimo nominato {fmt_score(r['soglia'])})" for r in rows[:30]))
                    gps_share_row.visible = True
                    opts = [ft.DropdownOption(key="", text="—")] + [
                        ft.DropdownOption(key=r["provincia"], text=r["provincia"]) for r in rows]
                    for dd, r in zip(gps_compare_pick, rows):
                        dd.options, dd.value = opts, r["provincia"]
                    for dd in gps_compare_pick[len(rows):]:
                        dd.options, dd.value = opts, ""
                    paint_compare()
                    gps_compare_card.visible = len(rows) > 1
                    st = gps_stats(gps_data, cls)
                    if st["totale"]:
                        gps_stats_card.content = ft.Column(spacing=6, controls=[
                            ft.Text(f"Classe {cls} in tutta Italia", size=14, weight=ft.FontWeight.W_700),
                            ft.Text(f"{st['totale']} nomine in {st['province']} province "
                                    f"(I fascia {st['fasce'].get('I', 0)}, II fascia {st['fasce'].get('II', 0)}).",
                                    size=12.5),
                            ft.Text("Dove ne hanno chiamate di più: " + ", ".join(
                                f"{p} ({n})" for p, n in st["top"]), size=12.5,
                                color=ft.Colors.ON_SURFACE_VARIANT)])
                        gps_stats_card.visible = True
                    gps_info.value = (f"{len(rows)} province con dati" + (" (mostro le prime 80)" if len(rows) > 80 else "")
                                      + f" · Bollettino n. {gps_data.get('bollettino', '?')} {gps_data.get('anno', '')}, "
                                        f"aggiornato al {gps_data.get('aggiornato', '?')}.")
            page.update()

        gps_all_out = ft.Column(spacing=6)
        gps_share_row = ft.Row(visible=False, wrap=True, spacing=0)

        def run_all(e=None):
            _cls, score, _n = gps_values()
            num = parse_score(score)
            if num is None:
                gps_hint.value = "Scrivi il tuo punteggio per vedere l'esito su tutte le tue classi."
                gps_all_out.controls = []
            elif not prefs["classes"]:
                gps_all_out.controls = [ft.Text("Aggiungi le tue classi con il tasto in alto nella schermata "
                                                "principale (Le mie classi).", size=12.5)]
            else:
                gps_hint.value = ""
                fascia = gps_fascia.value or "II"
                lines = []
                for c in prefs["classes"]:
                    rows = gps_rank(gps_data, c, fascia, num, gps_region.value or "",
                                    riserva=GPS_RISERVA if gps_riserva.value else 0.0)
                    yes = sum(1 for r in rows if r["esito"] == "si")
                    maybe = sum(1 for r in rows if r["esito"] == "forse")
                    color = GREEN if yes else ("#E08A00" if maybe else ft.Colors.OUTLINE)
                    text = (f"ci saresti in {yes}, forse in {maybe}, su {len(rows)} province con dati"
                            if rows else "nessuna nomina trovata nei bollettini")
                    lines.append(ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                        ft.Container(padding=ft.Padding.symmetric(horizontal=10, vertical=4), border_radius=10,
                                     bgcolor=ft.Colors.with_opacity(0.14, color),
                                     content=ft.Text(c, size=13, weight=ft.FontWeight.W_800, color=color)),
                        ft.Text(text, size=12.5, expand=True)]))
                gps_all_out.controls = lines
            page.update()

        def gps_share_text():
            return gps_state.get("text", "")

        def gps_copy(e=None):
            try:
                page.run_task(clipboard.set, gps_share_text())
                notify("Elenco copiato.")
            except Exception:
                notify("Copia non riuscita.")

        def gps_whatsapp(e=None):
            open_url("https://wa.me/?text=" + quote(gps_share_text()))

        gps_share_row.controls = [
            ft.TextButton(content="Copia elenco", icon=ft.Icons.CONTENT_COPY_ROUNDED, on_click=gps_copy),
            ft.TextButton(content="Invia su WhatsApp", icon=ft.Icons.SHARE_ROUNDED, on_click=gps_whatsapp)]

        def section_card(controls):
            return ft.Container(
                padding=16, border_radius=22, bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(spacing=12, controls=controls))

        gps_compare_card.content = section_card([
            ft.Text("Confronta province", size=14, weight=ft.FontWeight.W_700),
            ft.Row(spacing=8, controls=gps_compare_pick), gps_compare_out])

        gps_calc_button = ft.FilledButton(content="Trova le province migliori", icon=ft.Icons.PLACE_ROUNDED,
                                          on_click=run_gps, visible=bool(gps_data), expand=True, height=50)
        gps_no_data = ft.Text(
            "I dati dei bollettini non sono ancora nell'app: usa i servizi esterni qui sotto.",
            size=12, color=ft.Colors.ON_SURFACE_VARIANT, visible=not gps_data)

        gps_data_label = ft.Text("Dati nell'app: " + gps_data_text(), size=11.5, weight=ft.FontWeight.W_700,
                                 color=ft.Colors.ON_SURFACE_VARIANT)
        gps_update_status = ft.Text("", size=11.5, color=ft.Colors.ON_SURFACE_VARIANT)
        gps_update_button = ft.OutlinedButton(content="Aggiorna i bollettini", icon=ft.Icons.REFRESH_ROUNDED)

        def update_gps(e=None, auto=False):
            """Scarica in secondo piano i dati GPS più recenti, senza aggiornare l'app."""
            def worker():
                gps_update_button.disabled = True
                gps_update_status.value = "Scarico i bollettini…"
                page.update()
                data, err = download_gps_data()
                try:
                    prefs["gps_checked"] = datetime.now().isoformat(timespec="minutes")
                    save_prefs()
                except Exception:
                    pass
                if data:
                    before = gps_data_text()
                    gps_data.clear()
                    gps_data.update(data)
                    gps_province.options = ([ft.DropdownOption(key="", text="Tutte le province")]
                                            + [ft.DropdownOption(key=p, text=p) for p in sorted(gps_data.get("province", {}))])
                    gps_data_label.value = "Dati nell'app: " + gps_data_text()
                    gps_calc_button.visible = bool(gps_data)
                    gps_no_data.visible = not gps_data
                    gps_update_status.value = ("Già aggiornato." if gps_data_text() == before
                                               else "Bollettini aggiornati.")
                elif not auto:
                    gps_update_status.value = f"Non riesco a scaricare i dati ({err}). Riprova più tardi."
                else:
                    gps_update_status.value = ""
                gps_update_button.disabled = False
                page.update()
            threading.Thread(target=worker, daemon=True).start()
        gps_update_button.on_click = update_gps

        def close_gps(e=None):
            gps_view.visible = False
            home_view.visible = True
            page.update()

        gps_header = ft.Container(
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                                       colors=[BRAND_DARK, BRAND_LIGHT]),
            padding=ft.Padding.only(left=6, right=18, top=18, bottom=18),
            border_radius=ft.BorderRadius.only(bottom_left=28, bottom_right=28),
            content=ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=4, controls=[
                ft.IconButton(icon=ft.Icons.ARROW_BACK_ROUNDED, icon_color=ft.Colors.WHITE, icon_size=26,
                              tooltip="Indietro", on_click=close_gps),
                ft.Column(expand=True, spacing=0, controls=[
                    ft.Text("Dove fare le GPS", size=20, weight=ft.FontWeight.W_800, color=ft.Colors.WHITE),
                    ft.Text("Il tuo punteggio contro i bollettini di nomina", size=12,
                            color=ft.Colors.with_opacity(0.88, ft.Colors.WHITE)),
                ]),
            ]),
        )

        gps_body = ft.Column(
            expand=True, scroll=ft.ScrollMode.AUTO, spacing=14,
            controls=[
                ft.Container(padding=ft.Padding.only(left=16, right=16, top=16, bottom=28), content=ft.Column(
                    spacing=14,
                    controls=[
                        section_card([
                            ft.Text("Inserisci classe, fascia e punteggio: l'app lo confronta con l'ultimo nominato "
                                    "dei bollettini di nomina di ogni provincia.", size=12.5,
                                    color=ft.Colors.ON_SURFACE_VARIANT),
                            ft.Row(spacing=10, controls=[gps_class_field, gps_fascia]),
                            gps_tipo_box,
                            gps_score_field,
                            ft.TextButton(content="Non so il mio punteggio: calcolalo", icon=ft.Icons.CALCULATE_ROUNDED,
                                          on_click=lambda e: open_calc(e)),
                            ft.Row(spacing=10, controls=[ft.Column(expand=True, controls=[gps_region]),
                                                         ft.Column(expand=True, controls=[gps_province])]),
                            gps_riserva,
                            gps_hint,
                            ft.Row(controls=[gps_calc_button]),
                            ft.TextButton(content="Salva questo profilo", icon=ft.Icons.BOOKMARK_ADD_ROUNDED,
                                          on_click=save_profile),
                            gps_profiles_row,
                            gps_no_data,
                        ]),
                        gps_summary,
                        gps_share_row,
                        gps_results,
                        gps_info,
                        gps_compare_card,
                        gps_stats_card,
                        section_card([
                            ft.Text("Le mie classi", size=14, weight=ft.FontWeight.W_700),
                            ft.Text("Con il punteggio e la fascia qui sopra, l'esito per tutte le classi che hai "
                                    "salvato in «Le mie classi».", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                            ft.FilledTonalButton(content="Esito su tutte le mie classi",
                                                 icon=ft.Icons.FACT_CHECK_ROUNDED, on_click=run_all),
                            gps_all_out]),
                        ft.Text("Riserva servizio civile: il 15% dei posti di ogni classe in provincia, calcolato sul totale e accumulato bollettino dopo bollettino (es. 10+10+10 chiamati: 1, 2, 1 riservati), non su ogni bollettino. I bollettini "
                                "non dicono chi sono, quindi «ci saresti» vale anche con la quota piena (tolgo quei posti "
                                "dai punteggi più bassi); «forse» se il tuo punteggio basta solo se i riservisti sono "
                                "stati meno.", size=11.5, color=ft.Colors.ON_SURFACE_VARIANT),
                        gps_data_label,
                        ft.Row(spacing=10, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                               controls=[gps_update_button, gps_update_status]),
                        ft.Text("Solo le province con bollettini già caricati. Nei bollettini successivi si scende "
                                "più in basso, quindi è una stima prudente. Fa fede l'Ufficio Scolastico della "
                                "provincia.", size=11.5, color=ft.Colors.ON_SURFACE_VARIANT),
                    ],
                )),
            ],
        )

        gps_view = ft.Column(expand=True, spacing=0, visible=False, controls=[gps_header, gps_body])

        def open_gps(e=None):
            first_class = prefs["classes"][0] if prefs["classes"] else ""
            gps_class_field.value = prefs["gps_class"] or first_class
            gps_score_field.value = prefs["gps_score"]
            gps_hint.value = ""
            sync_tipo()
            gps_info.visible = False
            gps_summary.visible = False
            gps_compare_card.visible = False
            gps_stats_card.visible = False
            gps_results.controls = []
            paint_profiles()
            home_view.visible = False
            gps_view.visible = True
            page.update()
            try:                                   # al massimo una volta ogni 6 ore, da solo
                last = datetime.fromisoformat(prefs.get("gps_checked", ""))
                due = (datetime.now() - last).total_seconds() > 6 * 3600
            except ValueError:
                due = True
            if due:
                update_gps(auto=True)

        gps_button.on_click = open_gps

        def go_back(e=None):
            """Indietro dalle pagine interne; True se ha gestito il gesto."""
            if calc_view.visible:
                close_calc()
                return True
            if gps_view.visible:
                close_gps()
                return True
            return False

        for _name in ("on_back_button", "on_view_pop"):
            try:
                setattr(page, _name, go_back)
            except Exception:
                pass

        # ---- Calcolo del punteggio GPS ------------------------------------------
        calc = {"serv": []}
        c_voto = ft.TextField(label="Voto di laurea / diploma (es. 98)", keyboard_type=ft.KeyboardType.NUMBER,
                              border_radius=14, prefix_icon=ft.Icons.SCHOOL_ROUNDED)
        c_lode = ft.Switch(label="110 e lode (+4)", value=False)
        c_tipo = ft.Dropdown(label="Con quale titolo sei in prima fascia?", value="lau", border_radius=14,
                             options=[ft.DropdownOption(key="lau", text="Laurea / diploma (vecchi percorsi)"),
                                      ft.DropdownOption(key="abil", text="Abilitazione 60 CFU (DPCM 4/8/2023)")])
        c_vabil = ft.Dropdown(label="Voto dell'abilitazione (in decimi)", value="", border_radius=14,
                              options=[ft.DropdownOption(key="", text="Scegli il voto")] + [
                                  ft.DropdownOption(key=f"{v:g}", text=f"{v:g}/10 → {GPS_ABIL_BASE + p} punti")
                                  for v, p in GPS_ABIL_VOTI])
        c_abil_note = ft.Text("L'abilitazione è titolo di accesso: vale 24 punti di base più fino a 12 in base al voto "
                              "(10/10 = 36, 9/10 = 33, 8/10 = 31, 7/10 = 29), anche per gli ITP. Il voto di laurea qui non conta.",
                              size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        c_extra = {k: ft.Switch(label=f"{label} ({pts} punti)", value=False) for k, label, pts in GPS_TITOLI_EXTRA}
        c_master = ft.Dropdown(label="Master (1 punto ciascuno, max 3)", value="0", border_radius=14,
                               options=[ft.DropdownOption(key=str(i), text=str(i)) for i in range(0, 4)])
        c_lingua = ft.Dropdown(label="Certificazione linguistica più alta", value="", border_radius=14,
                               options=[ft.DropdownOption(key="", text="Nessuna"),
                                        ft.DropdownOption(key="B2", text="B2 (3 punti)"),
                                        ft.DropdownOption(key="C1", text="C1 (4 punti)"),
                                        ft.DropdownOption(key="C2", text="C2 (6 punti)")])
        c_dig = ft.Switch(label="Certificazione DigComp 2.2 (1 punto)", value=False)
        c_digedu = ft.Switch(label="Certificazione DigCompEdu (2 punti)", value=False)
        c_serv_type = ft.Dropdown(label="Tipo", value="s", expand=True, dense=True, border_radius=14,
                                  options=[ft.DropdownOption(key="s", text="Specifico"),
                                           ft.DropdownOption(key="a", text="Aspecifico")])
        c_serv_days = ft.TextField(label="Giorni", keyboard_type=ft.KeyboardType.NUMBER, expand=True,
                                   dense=True, border_radius=14)
        c_serv_list = ft.Column(spacing=4)
        c_total = ft.Text("0", size=44, weight=ft.FontWeight.W_800, color=ft.Colors.WHITE)
        c_detail = ft.Text("", size=12, color=ft.Colors.with_opacity(0.9, ft.Colors.WHITE))

        def calc_total():
            try:
                voto = int((c_voto.value or "").strip())
            except ValueError:
                voto = None
            if voto is not None and not 1 <= voto <= 110:
                voto = None
            if c_tipo.value == "abil":
                try:
                    acc = gps_points_abil(float((c_vabil.value or "").replace(",", ".")))
                except ValueError:
                    acc = 0.0
            else:
                acc = gps_points_access(voto, c_lode.value)
            extra = sum(pts for k, _l, pts in GPS_TITOLI_EXTRA if c_extra[k].value)
            master = min(int(c_master.value or 0), GPS_MASTER_MAX)
            lingua = GPS_LINGUE.get(c_lingua.value or "", 0)
            info = min((1 if c_dig.value else 0) + (2 if c_digedu.value else 0), GPS_INFORMATICHE_MAX)
            serv = sum(gps_points_service(d, t == "s") for t, d in calc["serv"])
            parts = [("Titolo di accesso", acc), ("Titoli aggiuntivi", extra + master + lingua + info),
                     ("Servizio", serv)]
            return sum(v for _n, v in parts), parts

        def save_calc():
            prefs["calc"] = {
                "voto": c_voto.value or "", "lode": bool(c_lode.value),
                "tipo": c_tipo.value or "lau", "vabil": c_vabil.value or "",
                "extra": [k for k, sw in c_extra.items() if sw.value],
                "master": c_master.value or "0", "lingua": c_lingua.value or "",
                "dig": bool(c_dig.value), "digedu": bool(c_digedu.value),
                "serv": [[t, d] for t, d in calc["serv"]]}
            save_prefs()

        def restore_calc():
            c = prefs.get("calc") or {}
            try:
                c_voto.value = str(c.get("voto", ""))
                c_lode.value = bool(c.get("lode"))
                if c.get("tipo") in ("lau", "abil"):
                    c_tipo.value = c["tipo"]
                if c.get("vabil", "") in [""] + [f"{v:g}" for v, _p in GPS_ABIL_VOTI]:
                    c_vabil.value = c.get("vabil", "")
                for k, sw in c_extra.items():
                    sw.value = k in (c.get("extra") or [])
                if str(c.get("master", "0")) in ("0", "1", "2", "3"):
                    c_master.value = str(c.get("master", "0"))
                if c.get("lingua", "") in GPS_LINGUE:
                    c_lingua.value = c.get("lingua", "")
                c_dig.value = bool(c.get("dig"))
                c_digedu.value = bool(c.get("digedu"))
                calc["serv"] = [(t, int(d)) for t, d in (c.get("serv") or []) if t in ("s", "a")][:40]
            except Exception:
                calc["serv"] = []

        def paint_calc(e=None):
            ab = c_tipo.value == "abil"
            c_voto.visible = c_lode.visible = not ab
            c_vabil.visible = c_abil_note.visible = ab
            total, parts = calc_total()
            c_total.value = fmt_score(total)
            c_detail.value = "  ·  ".join(f"{n}: {fmt_score(v)}" for n, v in parts)
            rows = []
            for i, (t, d) in enumerate(calc["serv"]):
                pts = gps_points_service(d, t == "s")
                rows.append(ft.Row(spacing=4, controls=[
                    ft.Text(f"{'Specifico' if t == 's' else 'Aspecifico'} · {d} giorni → {fmt_score(pts)} punti",
                            size=13, expand=True),
                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE_ROUNDED, icon_size=20, tooltip="Togli",
                                  on_click=lambda ev, i=i: drop_service(i))]))
            c_serv_list.controls = rows
            save_calc()
            page.update()

        def drop_service(i):
            if 0 <= i < len(calc["serv"]):
                del calc["serv"][i]
            paint_calc()

        def add_service(e=None):
            try:
                days = int((c_serv_days.value or "").strip())
            except ValueError:
                days = 0
            if days < 16 or days > 366:
                notify("Servono almeno 16 giorni di servizio in un anno scolastico (massimo 366).")
                return
            calc["serv"].append((c_serv_type.value or "s", days))
            c_serv_days.value = ""
            paint_calc()

        for ctl in [c_voto, c_lode, c_dig, c_digedu, *c_extra.values()]:
            ctl.on_change = paint_calc
        for ctl in (c_master, c_lingua, c_tipo, c_vabil):
            ctl.on_select = paint_calc
        c_serv_days.on_submit = add_service

        calc_origin = {"home": False}

        def close_calc(e=None):
            calc_view.visible = False
            (home_view if calc_origin["home"] else gps_view).visible = True
            page.update()

        def use_score(e=None):
            total, _parts = calc_total()
            gps_score_field.value = fmt_score(total)
            calc_origin["home"] = False          # il punteggio si usa nella pagina «Dove fare le GPS»
            close_calc()

        restore_calc()

        def open_calc(e=None, from_home=False):
            calc_origin["home"] = from_home
            gps_view.visible = False
            home_view.visible = False
            calc_view.visible = True
            paint_calc()

        calc_header = ft.Container(
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                                       colors=[BRAND_DARK, BRAND_LIGHT]),
            padding=ft.Padding.only(left=6, right=18, top=18, bottom=18),
            border_radius=ft.BorderRadius.only(bottom_left=28, bottom_right=28),
            content=ft.Column(spacing=4, controls=[
                ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=4, controls=[
                    ft.IconButton(icon=ft.Icons.ARROW_BACK_ROUNDED, icon_color=ft.Colors.WHITE, icon_size=26,
                                  tooltip="Indietro", on_click=close_calc),
                    ft.Text("Calcola il tuo punteggio", size=20, weight=ft.FontWeight.W_800,
                            color=ft.Colors.WHITE)]),
                ft.Container(padding=ft.Padding.only(left=16), content=ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.END, spacing=8,
                    controls=[c_total, ft.Text("punti", size=15, color=ft.Colors.WHITE)])),
                ft.Container(padding=ft.Padding.only(left=16), content=c_detail),
            ]),
        )

        def calc_section(title, controls):
            return section_card([ft.Text(title, size=14, weight=ft.FontWeight.W_700), *controls])

        calc_body = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[
            ft.Container(padding=ft.Padding.only(left=16, right=16, top=16, bottom=28), content=ft.Column(
                spacing=14, controls=[
                    calc_section("1. Titolo di accesso", [c_tipo, c_voto, c_lode, c_vabil, c_abil_note]),
                    calc_section("2. Titoli aggiuntivi", [*c_extra.values(), c_master, c_lingua, c_dig, c_digedu]),
                    calc_section("3. Servizio prestato", [
                        ft.Text("Un inserimento per ogni anno scolastico (massimo 12 punti l'anno). Il servizio "
                                "aspecifico, su un'altra classe di concorso o tipologia di posto, vale la metà.",
                                size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Row(spacing=8, controls=[c_serv_type, c_serv_days]),
                        ft.FilledTonalButton(content="Aggiungi anno", icon=ft.Icons.ADD_ROUNDED,
                                             on_click=add_service),
                        c_serv_list]),
                    ft.FilledButton(content="Usa questo punteggio", icon=ft.Icons.CHECK_ROUNDED, height=50,
                                    on_click=use_score),
                    ft.Text("Calcolo indicativo con le regole dell'OM 27/2026 come riportate qui: controlla sempre "
                            "la domanda e i titoli valutabili sul sito del Ministero.", size=11.5,
                            color=ft.Colors.ON_SURFACE_VARIANT),
                ])),
        ])
        calc_view = ft.Column(expand=True, spacing=0, visible=False, controls=[calc_header, calc_body])

        def on_search_change(e):
            clear_button.visible = bool(search_input.value)
            page.update()
            if timers["search"]:
                timers["search"].cancel()
            # attende 300 ms dall'ultimo tasto: la digitazione resta fluida
            timers["search"] = threading.Timer(0.3, lambda: load_results(reset=True))
            timers["search"].daemon = True
            timers["search"].start()

        def on_clear(e):
            search_input.value = ""
            clear_button.visible = False
            load_results(reset=True)

        def on_region(e):
            state["region"] = region_dropdown.value or ""
            fill_provinces(state["region"])
            load_results(reset=True)

        def on_province(e):
            state["province"] = province_dropdown.value or ""
            load_results(reset=True)

        def on_status(e):
            state["status"] = status_dropdown.value or ""
            load_results(reset=True)

        search_input.on_change = on_search_change
        clear_button.on_click = on_clear
        region_dropdown.on_select = on_region
        province_dropdown.on_select = on_province
        status_dropdown.on_select = on_status

        # ---- Aggiornamento fonti -------------------------------------------
        def notify(message):
            try:
                page.show_dialog(ft.SnackBar(content=ft.Text(message), behavior=ft.SnackBarBehavior.FLOATING))
            except Exception:
                pass

        def refresh(e=None):
            if state["refreshing"]:
                return
            state["refreshing"] = True
            refresh_button.disabled = True
            progress_bar.visible = True
            progress_bar.value = None  # indeterminata finché non si conosce il totale
            region = state["region"]
            status_text.value = f"Download in corso per {region}…" if region else "Download in corso…"
            load_results(reset=False, live=True)   # mostra subito lo stato "sto cercando…"

            def background_task():
                new_count = 0
                mine_count = 0
                failed = 0
                try:
                    init_db()
                    known = known_urls()
                    conn = db_connect()
                    shared_ok = False
                    if not region and prefs.get("shared", True):
                        status_text.value = "Scarico l'elenco già pronto…"
                        page.update()
                        # Dopo il primo scaricamento completo basta l'elenco degli ultimi 7 giorni (pochi KB):
                        # quello completo si riscarica solo se sono passati più di 5 giorni.
                        try:
                            last_full = datetime.strptime(prefs.get("shared_full", ""), "%Y-%m-%d").date()
                            recent = (date.today() - last_full).days <= 5
                        except ValueError:
                            recent = False
                        got = load_shared(conn, known, recent)
                        if got is None and recent:
                            got, recent = load_shared(conn, known, False), False
                        if got is not None and not recent:
                            prefs["shared_full"] = date.today().isoformat()
                            save_prefs()
                        if got is not None:
                            prefs["ocr_urls"] = list(dict.fromkeys(prefs["ocr_urls"] + sorted(SHARED_INFO["ocr"])))[-800:]
                            save_prefs()
                            shared_ok = True
                            new_count += len(got)
                            mine_count += sum(1 for r in got if matches_classes(r[0], r[7], prefs["classes"]))
                            load_results(reset=False, live=True)

                    target_sources = {region: SOURCES[region]} if region and region in SOURCES else SOURCES
                    # elenco pronto e recente (meno di 90 minuti): non serve rileggere le fonti, si risparmiano dati e tempo
                    if shared_ok and (SHARED_INFO["age_min"] is not None and SHARED_INFO["age_min"] < 90):
                        target_sources = {}
                    tasks_info = []
                    for reg, sources in target_sources.items():
                        for src_tuple in sources:
                            source_name, base_url = src_tuple[0], src_tuple[1]
                            max_pages = src_tuple[2] if len(src_tuple) > 2 else 1
                            for p in range(1, max_pages + 1):
                                tasks_info.append((reg, source_name, get_page_url(base_url, p)))

                    tasks_info = [(r, n, u, False) for r, n, u in tasks_info]
                    if prefs.get("deep", True) and not shared_ok:      # con l'elenco pronto le pagine extra sono già lette
                        tasks_info += [(r, n, u, True) for r, n, u in deep_pages(target_sources.items())]
                    if not region or region == "Altre fonti":
                        for custom in prefs["sources"]:
                            tasks_info.append(("Altre fonti", custom["n"], custom["u"], False))
                    SOURCE_LOG.clear()
                    total = len(tasks_info)
                    completed = 0
                    last_ui = 0.0
                    last_live = 0.0
                    shown_new = 0

                    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                        futures = [executor.submit(parse_source_page, reg, src, url, known, deep)
                                   for reg, src, url, deep in tasks_info]
                        for future in as_completed(futures):
                            completed += 1
                            try:
                                items, ok = future.result()
                                if not ok:
                                    failed += 1
                                for item in items:
                                    try:
                                        cur = conn.execute(
                                            """INSERT INTO interpelli (title, url, region, source, target, published, deadline, cdc, post_type, doc_url, email)
                                               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                               ON CONFLICT(url) DO UPDATE SET title=excluded.title, target=excluded.target,
                                               published=excluded.published, deadline=excluded.deadline, post_type=excluded.post_type,
                                               doc_url=excluded.doc_url, email=excluded.email""",
                                            item)
                                        if cur.rowcount:
                                            new_count += 1
                                            if matches_classes(item[0], item[7], prefs["classes"]):
                                                mine_count += 1
                                        known.add(item[1])
                                    except sqlite3.Error:
                                        pass
                                conn.commit()
                            except Exception:
                                failed += 1

                            now = time.monotonic()
                            # i risultati si vedono subito: la lista si aggiorna mentre si cerca
                            if new_count != shown_new and now - last_live > 1.2:
                                last_live, shown_new = now, new_count
                                status_text.value = f"Analizzo le fonti… {completed}/{total} · {new_count} nuovi"
                                progress_bar.value = completed / total if total else 1
                                load_results(reset=False, live=True)
                                last_ui = now
                            elif now - last_ui > 0.2 or completed == total:
                                last_ui = now
                                progress_bar.value = completed / total if total else 1
                                status_text.value = f"Analizzo le fonti… {completed}/{total} · {new_count} nuovi"
                                page.update()
                    conn.commit()
                    try:                      # avvisi già salvati senza scadenza: la cerca negli allegati
                        status_text.value = "Cerco le scadenze negli allegati…"
                        page.update()
                        tried = set(prefs["dl_tried"])
                        recheck_deadlines(conn, tried)
                        prefs["dl_tried"] = list(tried)[-600:]
                    except Exception as ex:
                        print(f"Scadenze dagli allegati: {ex}")
                    conn.close()
                except Exception as ex:
                    print(f"Errore scraping: {ex}")
                    notify("Aggiornamento interrotto da un errore.")
                finally:
                    try:
                        prefs["src_status"].update({k: dict(v, t=date.today().isoformat())
                                                    for k, v in SOURCE_LOG.items()})
                        save_prefs()
                    except Exception:
                        pass
                    state["refreshing"] = False
                    progress_bar.visible = False
                    refresh_button.disabled = False
                    try:
                        if OCR_FOUND:
                            prefs["ocr_urls"] = list(dict.fromkeys(prefs["ocr_urls"] + sorted(OCR_FOUND)))[-800:]
                            save_prefs()
                    except Exception:
                        pass
                    fill_provinces(state["region"])
                    load_results(reset=False, live=True)
                    paint_stats()
                    page.update()
                    msg = f"{new_count} nuovi interpelli" if new_count else "Nessun nuovo interpello"
                    if mine_count:
                        msg = f"⭐ {mine_count} nuovi per te · " + msg
                    if failed:
                        msg += f" · {failed} fonti non raggiungibili"
                    notify(msg)

            threading.Thread(target=background_task, daemon=True).start()

        refresh_button.on_click = refresh

        # ---- Composizione pagina -------------------------------------------
        home_view = ft.Column(expand=True, spacing=0, scroll=ft.ScrollMode.AUTO,
                              controls=[header, filters, status_row, results_box])
        paint_pills()
        refresh_classes_text()
        # ---- Radar opportunità: interpelli aperti per le tue classi + esito GPS per provincia ----
        r_score = ft.TextField(label="Il tuo punteggio GPS (facoltativo)", hint_text="es. 42,5", expand=True,
                               keyboard_type=ft.KeyboardType.NUMBER, border_radius=14, dense=True)
        r_fascia = ft.Dropdown(label="Fascia", value="II", expand=True, dense=True, border_radius=14,
                               options=[ft.DropdownOption(key=k, text=v) for k, v in GPS_FASCE.items()])
        r_summary = ft.Text("", size=13, weight=ft.FontWeight.W_700, color=ft.Colors.WHITE)
        r_list = ft.Column(spacing=10)

        def close_radar(e=None):
            radar_view.visible = False
            home_view.visible = True
            page.update()

        def radar_see(name):
            state["profile"] = "ME"
            search_input.value = name
            clear_button.visible = True
            paint_pills()
            radar_view.visible = False
            home_view.visible = True
            load_results(reset=True)

        def paint_radar(e=None):
            num = parse_score(r_score.value or "")
            if num is not None:
                prefs["gps_score"] = (r_score.value or "").strip().replace(",", ".")
                save_prefs()
            classes = prefs["classes"]
            r_list.controls = []
            if not classes:
                r_summary.value = ""
                r_list.controls = [section_card([
                    ft.Text("Prima scegli le tue classi di concorso (tasto «Le mie classi» nella schermata "
                            "principale): il radar mostra solo gli interpelli per te.", size=13)])]
                page.update()
                return
            fascia = r_fascia.value or "II"
            ranks = {}
            if num is not None and gps_data:
                for c in classes:
                    ranks[c] = {r["provincia"]: r for r in gps_rank(gps_data, c, fascia, num, "",
                                                                    riserva=GPS_RISERVA)}
            province_names = sorted(gps_data.get("province", {}))
            today_s = date.today().strftime("%Y-%m-%d")
            conn = db_connect()
            rows = conn.execute(
                "SELECT title, source, cdc FROM interpelli WHERE target = 'DOCENTI' "
                "AND (deadline IS NULL OR deadline = '' OR deadline >= ?)", (today_s,)).fetchall()
            conn.close()
            groups = {}
            for title, source, cdc in rows:
                if not matches_classes(title, cdc, classes):
                    continue
                g = groups.setdefault(source, {"n": 0, "esiti": []})
                g["n"] += 1
                codes = [x.strip() for x in (cdc or "").upper().split(",")]
                mine = [c for c in classes if c in codes or re.search(rf"\b{re.escape(c)}\b", (title or "").upper())]
                for prov in source_provinces(source, province_names):
                    for c in mine:
                        r = ranks.get(c, {}).get(prov)
                        if r:
                            g["esiti"].append(r["esito"])
            order = {"si": 0, "forse": 1, "no": 2, None: 3}
            items = []
            for source, g in groups.items():
                best = min(g["esiti"], key=lambda x: order[x]) if g["esiti"] else None
                items.append((order[best], -g["n"], source, g["n"], best))
            items.sort()
            total = sum(i[3] for i in items)
            yes = sum(1 for i in items if i[4] == "si")
            r_summary.value = (f"{total} interpelli aperti per te in {len(items)} province"
                               + (f" · in {yes} ci saresti" if num is not None and gps_data else ""))
            if not items:
                r_list.controls = [section_card([ft.Text(
                    "Nessun interpello aperto per le tue classi. Aggiorna la ricerca dalla schermata principale.",
                    size=13)])]
            for _o, _n, source, n, best in items:
                label = re.sub(r"^(USP|AT)\s+", "", source, flags=re.I)
                color, verdict = {
                    "si": (GREEN, "Ci saresti"), "forse": ("#E08A00", "Forse"),
                    "no": (ft.Colors.ERROR, "Troppo alto"), None: (ft.Colors.OUTLINE, "Esito GPS non disponibile"),
                }[best]
                if num is None:
                    color, verdict = ft.Colors.OUTLINE, "Inserisci il punteggio per l'esito"
                r_list.controls.append(ft.Container(
                    border_radius=18, clip_behavior=ft.ClipBehavior.HARD_EDGE, ink=True,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                    on_click=lambda ev, name=label: radar_see(name),
                    content=ft.Row(spacing=0, controls=[
                        ft.Container(width=6, bgcolor=color, height=64),
                        ft.Container(expand=True, padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                                     content=ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                                         ft.Column(expand=True, spacing=1, controls=[
                                             ft.Text(label, size=15, weight=ft.FontWeight.W_800),
                                             ft.Text(verdict, size=12, weight=ft.FontWeight.W_700, color=color)]),
                                         ft.Column(spacing=0, horizontal_alignment=ft.CrossAxisAlignment.END,
                                                   controls=[ft.Text(str(n), size=22, weight=ft.FontWeight.W_800),
                                                             ft.Text("interpelli", size=11,
                                                                     color=ft.Colors.ON_SURFACE_VARIANT)]),
                                         ft.Icon(ft.Icons.CHEVRON_RIGHT_ROUNDED, color=ft.Colors.OUTLINE)]))])))
            page.update()

        def open_radar(e=None):
            r_score.value = prefs["gps_score"]
            r_fascia.value = gps_fascia.value or "II"
            home_view.visible = False
            radar_view.visible = True
            paint_radar()

        radar_button.on_click = open_radar
        r_score.on_submit = paint_radar
        r_fascia.on_select = paint_radar

        radar_header = ft.Container(
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                                       colors=[BRAND_DARK, BRAND_LIGHT]),
            padding=ft.Padding.only(left=6, right=18, top=18, bottom=18),
            border_radius=ft.BorderRadius.only(bottom_left=28, bottom_right=28),
            content=ft.Column(spacing=4, controls=[
                ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=4, controls=[
                    ft.IconButton(icon=ft.Icons.ARROW_BACK_ROUNDED, icon_color=ft.Colors.WHITE, icon_size=26,
                                  tooltip="Indietro", on_click=close_radar),
                    ft.Column(expand=True, spacing=0, controls=[
                        ft.Text("Radar opportunità", size=20, weight=ft.FontWeight.W_800, color=ft.Colors.WHITE),
                        ft.Text("Interpelli aperti per le tue classi + il tuo esito nelle GPS", size=12,
                                color=ft.Colors.with_opacity(0.88, ft.Colors.WHITE))])]),
                ft.Container(padding=ft.Padding.only(left=16), content=r_summary)]))

        radar_body = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[
            ft.Container(padding=ft.Padding.only(left=16, right=16, top=16, bottom=28), content=ft.Column(
                spacing=14, controls=[
                    section_card([
                        ft.Text("Con il tuo punteggio vedo in quali province, tra quelle con interpelli aperti, "
                                "saresti già chiamato dalle GPS. Tocca una provincia per vedere i suoi interpelli.",
                                size=12.5, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Row(spacing=10, controls=[r_score, r_fascia]),
                        ft.FilledTonalButton(content="Aggiorna", icon=ft.Icons.REFRESH_ROUNDED, on_click=paint_radar)]),
                    r_list]))])
        radar_view = ft.Column(expand=True, spacing=0, visible=False, controls=[radar_header, radar_body])

        _go_back_inner = go_back

        def go_back(e=None):
            if radar_view.visible:
                close_radar()
                return True
            return _go_back_inner(e)

        for _name in ("on_back_button", "on_view_pop"):
            try:
                setattr(page, _name, go_back)
            except Exception:
                pass

        # ---- Stato delle fonti e fonti personali -------------------------------------------
        sv_name = ft.TextField(label="Nome (es. IC Rossi)", dense=True, border_radius=14)
        sv_url = ft.TextField(label="Indirizzo della pagina o del feed RSS", dense=True, border_radius=14,
                              keyboard_type=ft.KeyboardType.URL)
        sv_summary = ft.Text("", size=13, weight=ft.FontWeight.W_700, color=ft.Colors.WHITE)
        sv_list = ft.Column(spacing=8)
        sv_hint = ft.Text("", size=12, color=ft.Colors.ERROR)

        def set_deep(e=None):
            prefs["deep"] = bool(sv_deep.value)
            save_prefs()

        def set_shared(e=None):
            prefs["shared"] = bool(sv_shared.value)
            save_prefs()

        sv_shared = ft.Switch(label="Usa l'elenco già pronto (più veloce)", value=prefs.get("shared", True),
                              on_change=set_shared)
        sv_deep = ft.Switch(label="Cerca anche nel resto del sito di ogni ufficio", value=prefs.get("deep", True),
                            on_change=set_deep)

        def source_state(name):
            st = prefs["src_status"].get(name)
            if not st:
                return 3, ft.Colors.OUTLINE, "Mai controllata: tocca «Cerca nuovi interpelli»"
            if not st.get("ok"):
                return 0, ft.Colors.ERROR, f"Non risponde: {st.get('err') or 'errore sconosciuto'}"
            if not st.get("found"):
                return 1, "#E08A00", "Risponde ma non trova avvisi (pagina cambiata o nessun interpello)"
            return 2, GREEN, f"{st['found']} avvisi trovati" + (f", {st['new']} nuovi" if st.get("new") else "")

        def sources_report():
            lines = []
            names = [n for srcs in SOURCES.values() for n, *_ in srcs] + [c["n"] for c in prefs["sources"]]
            for n in names:
                o, _c, msg = source_state(n)
                if o <= 1:
                    lines.append(f"- {n}: {msg}")
            return "Fonti con problemi:\n" + "\n".join(lines) if lines else "Tutte le fonti rispondono."

        def paint_sources():
            entries = []
            for reg, srcs in SOURCES.items():
                for n, u, *_ in srcs:
                    entries.append((n, u, False))
            entries += [(c["n"], c["u"], True) for c in prefs["sources"]]
            ranked = sorted(entries, key=lambda x: (source_state(x[0])[0], x[0]))
            counts = [0, 0, 0, 0]
            rows = []
            for n, u, is_custom in ranked:
                o, color, msg = source_state(n)
                counts[o] += 1
                trailing = []
                if is_custom:
                    trailing.append(ft.IconButton(icon=ft.Icons.DELETE_OUTLINE_ROUNDED, icon_size=20,
                                                  tooltip="Togli la fonte",
                                                  on_click=lambda e, n=n: remove_source(n)))
                rows.append(ft.Container(
                    border_radius=14, padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                    bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                    content=ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                        ft.Container(width=10, height=10, border_radius=5, bgcolor=color),
                        ft.Column(expand=True, spacing=0, controls=[
                            ft.Text(n + ("  (tua)" if is_custom else ""), size=13.5, weight=ft.FontWeight.W_700),
                            ft.TextButton(content=host_of(u), icon=ft.Icons.LINK_ROUNDED, url=u,
                                          style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=0, vertical=0))),
                            ft.Text(msg, size=11.5, color=ft.Colors.ON_SURFACE_VARIANT)]),
                        *trailing])))
            sv_list.controls = rows
            sv_summary.value = (f"{counts[2]} funzionano · {counts[1]} senza avvisi · {counts[0]} non rispondono"
                                + (f" · {counts[3]} da controllare" if counts[3] else ""))

        def add_source(e=None):
            name = (sv_name.value or "").strip()
            url = (sv_url.value or "").strip()
            if not name or not re.match(r"^https?://\S+\.\S+", url):
                sv_hint.value = "Scrivi un nome e un indirizzo completo che inizi con https://"
                page.update()
                return
            if any(c["n"].lower() == name.lower() for c in prefs["sources"]) or \
               any(name.lower() == n.lower() for srcs in SOURCES.values() for n, *_ in srcs):
                sv_hint.value = "Esiste già una fonte con questo nome."
                page.update()
                return
            prefs["sources"] = (prefs["sources"] + [{"n": name[:40], "u": url[:300]}])[:30]
            sv_name.value = sv_url.value = ""
            sv_hint.value = ""
            save_prefs()
            paint_sources()
            page.update()
            notify("Fonte aggiunta: la leggo al prossimo «Cerca nuovi interpelli».")

        def remove_source(name):
            prefs["sources"] = [c for c in prefs["sources"] if c["n"] != name]
            prefs["src_status"].pop(name, None)
            save_prefs()
            paint_sources()
            page.update()

        def copy_report(e=None):
            try:
                page.run_task(clipboard.set, sources_report())
                notify("Rapporto copiato.")
            except Exception:
                notify("Copia non riuscita.")

        def close_sources(e=None):
            sources_view.visible = False
            home_view.visible = True
            page.update()

        def open_sources(e=None):
            paint_sources()
            home_view.visible = False
            sources_view.visible = True
            page.update()

        sources_button.on_click = open_sources

        sources_header = ft.Container(
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                                       colors=[BRAND_DARK, BRAND_LIGHT]),
            padding=ft.Padding.only(left=6, right=18, top=18, bottom=18),
            border_radius=ft.BorderRadius.only(bottom_left=28, bottom_right=28),
            content=ft.Column(spacing=4, controls=[
                ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=4, controls=[
                    ft.IconButton(icon=ft.Icons.ARROW_BACK_ROUNDED, icon_color=ft.Colors.WHITE, icon_size=26,
                                  tooltip="Indietro", on_click=close_sources),
                    ft.Column(expand=True, spacing=0, controls=[
                        ft.Text("Fonti degli interpelli", size=20, weight=ft.FontWeight.W_800,
                                color=ft.Colors.WHITE),
                        ft.Text("Fonti ufficiali: ogni voce apre il sito originale", size=12,
                                color=ft.Colors.with_opacity(0.88, ft.Colors.WHITE))])]),
                ft.Container(padding=ft.Padding.only(left=16), content=sv_summary)]))

        sources_body = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[
            ft.Container(padding=ft.Padding.only(left=16, right=16, top=16, bottom=28), content=ft.Column(
                spacing=14, controls=[
                    section_card([
                        sv_shared,
                        ft.Text("Scarica in un colpo l'elenco che l'automazione di GitHub aggiorna ogni 30 minuti, "
                                "anche quando l'app è chiusa. Poi controlla da sola solo le fonti principali.",
                                size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                        sv_deep,
                        ft.Text("Oltre alle pagine degli interpelli, guarda la home, le notizie e le comunicazioni di "
                                "ogni ufficio e tiene solo gli avvisi che parlano di interpelli. La ricerca dura un po' "
                                "di più e usa più dati.", size=12, color=ft.Colors.ON_SURFACE_VARIANT)]),
                    section_card([
                        ft.Text("Aggiungi una fonte", size=14, weight=ft.FontWeight.W_700),
                        ft.Text("Incolla l'indirizzo della pagina degli interpelli di una scuola, di un ambito o di un "
                                "ufficio, meglio se è un feed RSS (di solito finisce con /feed/). L'app la leggerà "
                                "insieme alle altre.", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                        sv_name, sv_url, sv_hint,
                        ft.FilledButton(content="Aggiungi", icon=ft.Icons.ADD_ROUNDED, on_click=add_source)]),
                    ft.TextButton(content="Copia l'elenco delle fonti con problemi",
                                  icon=ft.Icons.CONTENT_COPY_ROUNDED, on_click=copy_report),
                    sv_list]))])
        sources_view = ft.Column(expand=True, spacing=0, visible=False, controls=[sources_header, sources_body])

        _go_back_radar = go_back

        def go_back(e=None):
            if sources_view.visible:
                close_sources()
                return True
            return _go_back_radar(e)

        for _name in ("on_back_button", "on_view_pop"):
            try:
                setattr(page, _name, go_back)
            except Exception:
                pass

        # ---- Storico: quanti interpelli, per quali classi e dove --------------------------
        st_office = ft.Dropdown(label="Ufficio / provincia", value="", border_radius=14,
                                options=[ft.DropdownOption(key="", text="Tutti gli uffici")])
        st_class = ft.TextField(label="Classe di concorso (facoltativa)", hint_text="es. A028, ADSS", border_radius=14,
                                capitalization=ft.TextCapitalization.CHARACTERS, prefix_icon=ft.Icons.SCHOOL_ROUNDED)
        st_summary = ft.Text("", size=13, weight=ft.FontWeight.W_700, color=ft.Colors.WHITE)
        st_out = ft.Column(spacing=14)

        def st_bars(title, items, color=BRAND_LIGHT, label=lambda k: k, hint=""):
            if not items:
                return None
            top = max(n for _k, n in items) or 1
            rows = [ft.Text(title, size=14, weight=ft.FontWeight.W_700)]
            if hint:
                rows.append(ft.Text(hint, size=11.5, color=ft.Colors.ON_SURFACE_VARIANT))
            for k, n in items:
                rows.append(ft.Column(spacing=2, controls=[
                    ft.Row(controls=[ft.Text(label(k), size=12.5, expand=True), ft.Text(str(n), size=12.5,
                                                                                         weight=ft.FontWeight.W_700)]),
                    ft.ProgressBar(value=n / top, color=color, bgcolor=ft.Colors.with_opacity(0.15, color),
                                   bar_height=6, border_radius=3)]))
            return section_card(rows)

        def month_label(k):
            try:
                return f"{MESI[int(k[5:7]) - 1].capitalize()} {k[:4]}"
            except Exception:
                return k

        def paint_storico(e=None):
            classes = parse_classes(st_class.value)
            office = st_office.value or ""
            conn = db_connect()
            q = "SELECT title, source, published, cdc FROM interpelli WHERE target = 'DOCENTI'"
            params = []
            if office:
                q += " AND source = ?"
                params.append(office)
            rows = conn.execute(q, params).fetchall()
            conn.close()
            st = storico_stats(rows, classes)
            st_out.controls = []
            if not st["totale"]:
                st_summary.value = ""
                st_out.controls = [section_card([ft.Text(
                    "Nessun interpello trovato con questi filtri. Lo storico si riempie con gli avvisi che l'app "
                    "scarica: aggiorna la ricerca dalla pagina principale e riprova.", size=13)])]
                page.update()
                return
            first = st["mesi"][0][0] if st["mesi"] else ""
            st_summary.value = (f"{st['totale']} interpelli"
                                + (f" · da {month_label(first)}" if first else "")
                                + (f" · {', '.join(classes)}" if classes else ""))
            blocks = [
                st_bars("Per mese", st["mesi"], label=month_label,
                        hint="Quanti interpelli sono stati pubblicati ogni mese."),
                st_bars("Per classe di concorso", st["classi"], "#7048E8",
                        hint="Le classi con più interpelli: dove la graduatoria si esaurisce più spesso."),
            ]
            if not office:
                blocks.append(st_bars(
                    "Dove ce ne sono di più", st["uffici"], GREEN,
                    label=lambda k: re.sub(r"^(USP|AT)\s+", "", k, flags=re.I),
                    hint="Più interpelli di solito vuol dire che dopo le GPS restano posti da coprire"
                         + (" per le tue classi." if classes else ".")))
            blocks.append(st_bars("Scuole che ne pubblicano di più", st["scuole"], "#E8590C",
                                  hint="Riconosciute dal titolo dell'avviso: possono mancarne alcune."))
            st_out.controls = [b for b in blocks if b]
            page.update()

        def close_storico(e=None):
            storico_view.visible = False
            home_view.visible = True
            page.update()

        def open_storico(e=None):
            try:
                conn = db_connect()
                offices = [r[0] for r in conn.execute(
                    "SELECT DISTINCT source FROM interpelli WHERE target = 'DOCENTI' ORDER BY source").fetchall() if r[0]]
                conn.close()
            except Exception:
                offices = []
            st_office.options = [ft.DropdownOption(key="", text="Tutti gli uffici")] + [
                ft.DropdownOption(key=o, text=o) for o in offices]
            if not st_class.value and prefs["classes"]:
                st_class.value = ", ".join(prefs["classes"])
            hide_all_pages()
            home_view.visible = False
            storico_view.visible = True
            paint_storico()

        st_office.on_select = paint_storico
        st_class.on_submit = paint_storico

        storico_header = ft.Container(
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                                       colors=[BRAND_DARK, BRAND_LIGHT]),
            padding=ft.Padding.only(left=6, right=18, top=18, bottom=18),
            border_radius=ft.BorderRadius.only(bottom_left=28, bottom_right=28),
            content=ft.Column(spacing=4, controls=[
                ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=4, controls=[
                    ft.IconButton(icon=ft.Icons.ARROW_BACK_ROUNDED, icon_color=ft.Colors.WHITE, icon_size=26,
                                  tooltip="Indietro", on_click=close_storico),
                    ft.Column(expand=True, spacing=0, controls=[
                        ft.Text("Storico interpelli", size=20, weight=ft.FontWeight.W_800, color=ft.Colors.WHITE),
                        ft.Text("Quanti interpelli e per quali classi, per ufficio", size=12,
                                color=ft.Colors.with_opacity(0.88, ft.Colors.WHITE))])]),
                ft.Container(padding=ft.Padding.only(left=16), content=st_summary)]))
        storico_body = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[
            ft.Container(padding=ft.Padding.only(left=16, right=16, top=16, bottom=28), content=ft.Column(
                spacing=14, controls=[
                    section_card([
                        ft.Text("Per capire dove conviene stare in graduatoria. Lo storico parte dai primi avvisi "
                                "scaricati dall'app, quindi cresce col tempo.", size=12,
                                color=ft.Colors.ON_SURFACE_VARIANT),
                        st_office, st_class,
                        ft.FilledTonalButton(content="Mostra", icon=ft.Icons.INSIGHTS_ROUNDED, on_click=paint_storico)]),
                    st_out]))])
        storico_view = ft.Column(expand=True, spacing=0, visible=False, controls=[storico_header, storico_body])

        # ---- Scadenze del mese: interpelli in scadenza + date utili ---------------------------------
        sc_state = {"y": date.today().year, "m": date.today().month, "voci": None}
        sc_mode = ft.Dropdown(value="all", border_radius=14, dense=True, expand=True, label="Mostra",
                              options=[ft.DropdownOption(key="all", text="Tutti gli interpelli"),
                                       ft.DropdownOption(key="mine", text="Solo le mie classi"),
                                       ft.DropdownOption(key="saved", text="Solo i salvati")])
        sc_prov = ft.Dropdown(value="", border_radius=14, dense=True, expand=True, label="Provincia / ufficio",
                              options=[ft.DropdownOption(key="", text="Tutte")])
        sc_month = ft.Text("", size=16, weight=ft.FontWeight.W_800, color=ft.Colors.WHITE)
        sc_out = ft.Column(spacing=10)

        def paint_scadenze(e=None):
            try:
                conn = db_connect()
                days = month_events(conn, sc_state["y"], sc_state["m"], sc_state["voci"] or [], sc_mode.value or "all",
                                    prefs["classes"], prefs["fav"], sc_prov.value or "")
                conn.close()
            except Exception:
                days = {}
            sc_month.value = f"{MESI_LUNGHI[sc_state['m'] - 1].capitalize()} {sc_state['y']}"
            today_s = date.today().isoformat()
            blocks = []
            for day, events in days.items():
                d = to_date(day)
                is_today, past = day == today_s, day < today_s
                rows = []
                for ev in events:
                    color = TIPI_SCADENZA.get(ev["tipo"], BRAND_LIGHT) if ev["kind"] == "data" else (
                        ft.Colors.OUTLINE if past else GREEN)
                    label = ev["tipo"] if ev["kind"] == "data" else (f"entro le {ev['ora']}" if ev["ora"] else "Interpello")
                    rows.append(ft.Container(
                        ink=bool(ev["url"]), border_radius=10, padding=ft.Padding.symmetric(vertical=4, horizontal=6),
                        on_click=(lambda x, ev=ev: (open_interpello(ev["url"]) if ev["kind"] == "interpello"
                                                    else open_url(ev["url"]))) if ev["url"] else None,
                        content=ft.Column(spacing=1, controls=[
                            ft.Text(label, size=11, weight=ft.FontWeight.W_700, color=color),
                            ft.Text(ev["titolo"], size=13, max_lines=3, overflow=ft.TextOverflow.ELLIPSIS)])))
                blocks.append(ft.Container(
                    border_radius=18, padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                    bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, opacity=0.65 if past else 1,
                    border=ft.Border.all(1.5 if is_today else 1, BRAND_LIGHT if is_today else ft.Colors.OUTLINE_VARIANT),
                    content=ft.Row(vertical_alignment=ft.CrossAxisAlignment.START, spacing=12, controls=[
                        ft.Column(spacing=0, width=44, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                            ft.Text(str(d.day), size=22, weight=ft.FontWeight.W_800),
                            ft.Text(GIORNI[d.weekday()], size=11, color=ft.Colors.ON_SURFACE_VARIANT)]),
                        ft.Column(expand=True, spacing=2, controls=rows)])))
            if not blocks:
                blocks = [section_card([ft.Text(
                    "Nessuna scadenza questo mese con i filtri scelti. Gli interpelli compaiono qui solo se l'app "
                    "ha trovato la scadenza nell'avviso o nel suo allegato.", size=13)])]
            sc_out.controls = blocks
            page.update()

        def sc_shift(delta):
            m = sc_state["m"] - 1 + delta
            sc_state["y"] += m // 12
            sc_state["m"] = m % 12 + 1
            paint_scadenze()

        def close_scadenze(e=None):
            scad_view.visible = False
            home_view.visible = True
            page.update()

        def open_scadenze(e=None):
            hide_all_pages()
            home_view.visible = False
            scad_view.visible = True
            sc_state["y"], sc_state["m"] = date.today().year, date.today().month
            try:
                conn = db_connect()
                opts = province_options(conn)
                conn.close()
            except Exception:
                opts = []
            sc_prov.options = [ft.DropdownOption(key="", text="Tutte")] + [
                ft.DropdownOption(key=n, text=label) for n, label in opts]
            if sc_prov.value not in {n for n, _ in opts}:
                sc_prov.value = ""
            if prefs["classes"] and sc_mode.value == "all":
                sc_mode.value = "mine"
            if sc_state["voci"] is None:
                sc_state["voci"] = load_scadenze(remote=False)       # subito quelle dell'app, poi aggiorna da GitHub

                def refresh_voci():
                    try:
                        voci = load_scadenze(remote=True)
                        if voci != sc_state["voci"]:
                            sc_state["voci"] = voci
                            if scad_view.visible:
                                paint_scadenze()
                    except Exception:
                        pass
                threading.Thread(target=refresh_voci, daemon=True).start()
            paint_scadenze()

        sc_mode.on_select = paint_scadenze
        sc_prov.on_select = paint_scadenze

        scad_header = ft.Container(
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                                       colors=[BRAND_DARK, BRAND_LIGHT]),
            padding=ft.Padding.only(left=6, right=18, top=18, bottom=14),
            border_radius=ft.BorderRadius.only(bottom_left=28, bottom_right=28),
            content=ft.Column(spacing=4, controls=[
                ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=4, controls=[
                    ft.IconButton(icon=ft.Icons.ARROW_BACK_ROUNDED, icon_color=ft.Colors.WHITE, icon_size=26,
                                  tooltip="Indietro", on_click=close_scadenze),
                    ft.Column(expand=True, spacing=0, controls=[
                        ft.Text("Scadenze del mese", size=20, weight=ft.FontWeight.W_800, color=ft.Colors.WHITE),
                        ft.Text("Interpelli in scadenza e date utili", size=12,
                                color=ft.Colors.with_opacity(0.88, ft.Colors.WHITE))])]),
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ft.IconButton(icon=ft.Icons.CHEVRON_LEFT_ROUNDED, icon_color=ft.Colors.WHITE, tooltip="Mese precedente",
                                  on_click=lambda e: sc_shift(-1)),
                    ft.Container(width=170, alignment=ft.Alignment.CENTER, content=sc_month),
                    ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT_ROUNDED, icon_color=ft.Colors.WHITE, tooltip="Mese successivo",
                                  on_click=lambda e: sc_shift(1))])]))
        scad_body = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[
            ft.Container(padding=ft.Padding.only(left=16, right=16, top=16, bottom=28), content=ft.Column(
                spacing=14, controls=[ft.Row(controls=[sc_mode]), ft.Row(controls=[sc_prov]), sc_out]))])
        scad_view = ft.Column(expand=True, spacing=0, visible=False, controls=[scad_header, scad_body])

        # ---- Menù: tutte le funzioni in una pagina ---------------------------------------
        info_dlg = ft.AlertDialog(
            title=ft.Text("Informazioni"),
            content=ft.Column(tight=True, spacing=10, controls=[
                ft.Text("Interpelli Scuola raccoglie gli avvisi pubblicati dagli Uffici Scolastici e dalle scuole, "
                        "e li mostra in un posto solo.", size=13),
                ft.Text("Le stime GPS (province, riserva del 15%, punteggio) sono indicative: fanno fede gli "
                        "Uffici Scolastici e i bollettini ufficiali.", size=13),
                ft.Text("Interpelli Scuola NON è un'app governativa e non rappresenta nessun ente pubblico: è "
                        "un'app indipendente, non collegata né affiliata al Ministero dell'Istruzione e del Merito né "
                        "agli Uffici Scolastici. Non raccoglie dati personali: classi e preferenze restano sul tuo "
                        "telefono.", size=13, weight=ft.FontWeight.W_600),
                ft.Text("Fonti ufficiali delle informazioni:", size=13, weight=ft.FontWeight.W_700),
                ft.TextButton(content="Ministero dell'Istruzione e del Merito (mim.gov.it)",
                              icon=ft.Icons.ACCOUNT_BALANCE_ROUNDED, url="https://www.mim.gov.it/"),
                ft.TextButton(content="Elenco di tutti i siti degli Uffici Scolastici letti dall'app",
                              icon=ft.Icons.LIST_ALT_ROUNDED, on_click=lambda e: (close_dialog(info_dlg), open_sources())),
                ft.Text("Gli avvisi sono pubblici e vengono letti dai siti ufficiali. "
                        "Ogni avviso rimanda all'originale, che fa sempre fede. Le date segnate con ⚠ sono lette da "
                        "un'immagine: controllale nell'avviso. Per correzioni o rimozioni usa il contatto indicato nella scheda dello store e nell'informativa privacy.",
                        size=13)]),
            actions=[ft.TextButton("Informativa sulla privacy", icon=ft.Icons.PRIVACY_TIP_OUTLINED,
                                   on_click=lambda e: open_url(PRIVACY_URL)),
                     ft.TextButton("Chiudi", on_click=lambda e: close_dialog(info_dlg))])

        theme_label = {"": "Come il telefono", "light": "Chiaro", "dark": "Scuro"}
        theme_sub = ft.Text(theme_label[prefs["theme"]], size=11.5, color=ft.Colors.ON_SURFACE_VARIANT)

        def cycle_theme(e=None):
            nxt = {"": "light", "light": "dark", "dark": ""}[prefs["theme"]]
            prefs["theme"] = nxt
            theme_sub.value = theme_label[nxt]
            apply_theme()
            save_prefs()
            page.update()

        def hide_all_pages():
            for v in (gps_view, calc_view, radar_view, sources_view, menu_view, storico_view, scad_view):
                v.visible = False

        def open_menu(e=None):
            hide_all_pages()
            home_view.visible = False
            menu_greeting.value = (f"Ciao {prefs['name'].split()[0]}!" if prefs["name"].strip() else "Cosa vuoi fare?")
            menu_view.visible = True
            page.update()

        def close_menu(e=None):
            menu_view.visible = False
            home_view.visible = True
            page.update()

        def open_menu_item(fn):
            """Apre una pagina partendo dalla home o dal menù."""
            menu_view.visible = False
            fn()

        def menu_goto_home(profile=""):
            menu_view.visible = False
            home_view.visible = True
            state["profile"] = profile
            paint_pills()
            page.update()
            load_results(reset=True)

        def menu_tile(icon, title, sub, handler, color=BRAND_LIGHT):
            return ft.Container(
                expand=True, ink=True, border_radius=22, height=122, on_click=handler,
                padding=14, bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(spacing=2, alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                    ft.Container(width=40, height=40, border_radius=13, alignment=ft.Alignment.CENTER,
                                 bgcolor=ft.Colors.with_opacity(0.14, color), content=ft.Icon(icon, size=24, color=color)),
                    ft.Column(spacing=0, controls=[
                        ft.Text(title, size=14.5, weight=ft.FontWeight.W_800),
                        sub if isinstance(sub, ft.Control) else
                        ft.Text(sub, size=11.5, color=ft.Colors.ON_SURFACE_VARIANT, max_lines=2)])]))

        menu_greeting = ft.Text("Cosa vuoi fare?", size=20, weight=ft.FontWeight.W_800, color=ft.Colors.WHITE)
        menu_header = ft.Container(
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                                       colors=[BRAND_DARK, BRAND_LIGHT]),
            padding=ft.Padding.only(left=6, right=18, top=18, bottom=18),
            border_radius=ft.BorderRadius.only(bottom_left=28, bottom_right=28),
            content=ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=4, controls=[
                ft.IconButton(icon=ft.Icons.ARROW_BACK_ROUNDED, icon_color=ft.Colors.WHITE, icon_size=26,
                              tooltip="Indietro", on_click=close_menu),
                ft.Column(expand=True, spacing=0, controls=[
                    menu_greeting,
                    ft.Text("Tutte le funzioni dell'app", size=12,
                            color=ft.Colors.with_opacity(0.88, ft.Colors.WHITE))])]))

        def menu_label(text):
            return ft.Text(text, size=12, weight=ft.FontWeight.W_700, color=ft.Colors.ON_SURFACE_VARIANT)

        menu_body = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[
            ft.Container(padding=ft.Padding.only(left=16, right=16, top=16, bottom=28), content=ft.Column(
                spacing=12, controls=[
                    menu_label("INTERPELLI"),
                    ft.Row(spacing=12, controls=[
                        menu_tile(ft.Icons.HOME_ROUNDED, "Interpelli", "Tutti gli avvisi, con ricerca e filtri",
                                  lambda e: menu_goto_home("")),
                        menu_tile(ft.Icons.STAR_ROUNDED, "Per me", "Solo le tue classi di concorso",
                                  lambda e: menu_goto_home("ME") if prefs["classes"] else (close_menu(), open_settings()),
                                  GOLD)]),
                    ft.Row(spacing=12, controls=[
                        menu_tile(ft.Icons.BOOKMARK_ROUNDED, "Salvati", "Preferiti e candidature inviate",
                                  lambda e: menu_goto_home("SAVED"), GREEN),
                        menu_tile(ft.Icons.RADAR_ROUNDED, "Radar opportunità", "Province con interpelli per te",
                                  lambda e: open_menu_item(open_radar), "#E8590C")]),
                    menu_label("GPS"),
                    ft.Row(spacing=12, controls=[
                        menu_tile(ft.Icons.TRAVEL_EXPLORE_ROUNDED, "Dove fare le GPS", "Province e riserva del 15%",
                                  lambda e: open_menu_item(open_gps)),
                        menu_tile(ft.Icons.CALCULATE_ROUNDED, "Calcola punteggio", "Titoli, servizio, certificazioni",
                                  lambda e: open_menu_item(lambda: open_calc(from_home=True)))]),
                    ft.Row(spacing=12, controls=[
                        menu_tile(ft.Icons.INSIGHTS_ROUNDED, "Storico interpelli", "Quanti e per quali classi, per ufficio",
                                  lambda e: open_menu_item(open_storico), "#7048E8"),
                        menu_tile(ft.Icons.EVENT_NOTE_ROUNDED, "Scadenze del mese", "Interpelli e date utili",
                                  lambda e: open_menu_item(open_scadenze), "#1C7ED6")]),
                    menu_label("APP"),
                    ft.Row(spacing=12, controls=[
                        menu_tile(ft.Icons.TUNE_ROUNDED, "Le mie classi", "Classi, nome per le candidature",
                                  lambda e: open_settings(), BRAND_DARK),
                        menu_tile(ft.Icons.RSS_FEED_ROUNDED, "Fonti", "Quali siti rispondono",
                                  lambda e: open_menu_item(open_sources), "#6B7280")]),
                    ft.Row(spacing=12, controls=[
                        menu_tile(ft.Icons.DARK_MODE_ROUNDED, "Aspetto", theme_sub, cycle_theme, "#7048E8"),
                        menu_tile(ft.Icons.INFO_OUTLINE_ROUNDED, "Informazioni", "Avvertenze e privacy",
                                  lambda e: show_dialog(info_dlg), "#6B7280")]),
                    ft.Row(spacing=12, controls=[
                        menu_tile(ft.Icons.TRAVEL_EXPLORE_ROUNDED, "Tutorial", "Come usare l'app, passo per passo",
                                  lambda e: (close_menu(), open_tutorial()), BRAND_DARK),
                        menu_tile(ft.Icons.STAR_ROUNDED, "Lascia una recensione", "Su Google Play, ci aiuti molto",
                                  lambda e: (close_menu(), open_review(manual=True)), GOLD)]),
                    ft.Row(spacing=12, controls=[
                        menu_tile(ft.Icons.SHARE_ROUNDED, "Condividi l'app", "Mandala a un collega",
                                  lambda e: (close_menu(), share_app()), BRAND_DARK),
                        menu_tile(ft.Icons.NOTIFICATIONS_ACTIVE_ROUNDED, "Notifiche", "Avvisi sui nuovi interpelli",
                                  lambda e: (close_menu(), open_push()), "#E8590C")]),
                ]))])
        menu_view = ft.Column(expand=True, spacing=0, visible=False, controls=[menu_header, menu_body])

        _go_back_sources = go_back

        def go_back(e=None):
            if scad_view.visible:
                close_scadenze()
                return True
            if storico_view.visible:
                close_storico()
                return True
            if menu_view.visible:
                close_menu()
                return True
            return _go_back_sources(e)

        for _name in ("on_back_button", "on_view_pop"):
            try:
                setattr(page, _name, go_back)
            except Exception:
                pass

        disclaimer = ft.Container(
            padding=ft.Padding.symmetric(horizontal=12, vertical=6),
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            content=ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Icon(ft.Icons.INFO_OUTLINE_ROUNDED, size=14, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text("App indipendente, non governativa: non è collegata al Ministero dell'Istruzione e del Merito "
                        "né agli Uffici Scolastici. Fanno sempre fede gli avvisi originali.",
                        size=10.5, color=ft.Colors.ON_SURFACE_VARIANT, expand=True),
                ft.TextButton(content="Fonti", icon=ft.Icons.LINK_ROUNDED, on_click=lambda e: open_sources(),
                              style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=4, vertical=0))),
            ]),
        )
        page.add(home_view, gps_view, calc_view, radar_view, sources_view, menu_view, storico_view, scad_view, disclaimer)

        # Tasto «indietro» di Android: l'app è una sola schermata (le pagine si mostrano e si nascondono), quindi
        # per Flet non c'è nessuna vista da chiudere e il sistema chiuderebbe l'app. Si blocca la chiusura automatica
        # della vista principale e ogni pressione passa da qui: se c'è una pagina aperta (menù, GPS, calcolo...) si
        # torna alla home e si annulla la chiusura; se si è già alla home si lascia uscire.
        def _confirm_pop(e):
            try:
                handled = bool(go_back(None))
            except Exception:
                handled = False
            try:
                (getattr(e, "control", None) or page.views[0]).confirm_pop(not handled)
            except Exception:
                pass

        try:
            _root_view = page.views[0]
            _root_view.can_pop = False
            _root_view.on_confirm_pop = _confirm_pop
            page.update()
        except Exception as ex:
            print(f"Tasto indietro non configurato: {ex}")
        fill_provinces(state["region"])
        load_results(reset=True)

        # All'avvio cerca subito i nuovi interpelli (prima dall'elenco già pronto su GitHub, poi, se serve,
        # dalle fonti). Si vede subito quello che c'è sul telefono e intanto l'elenco si aggiorna.
        # ...ma al massimo una volta ogni 60 minuti (sempre, se il telefono non ha ancora nulla).
        try:
            conn = db_connect()
            empty = conn.execute("SELECT COUNT(*) FROM interpelli").fetchone()[0] == 0
            conn.close()
        except sqlite3.Error:
            empty = True
        try:
            last = datetime.fromisoformat(prefs.get("last_auto", ""))
            recent = (datetime.now() - last).total_seconds() < 3600
        except ValueError:
            recent = False
        TUTORIAL = [
            (ft.Icons.TRAVEL_EXPLORE_ROUNDED, "Benvenuto",
             "Interpelli Scuola raccoglie in un solo elenco gli interpelli per supplenze (docenti e ATA) pubblicati "
             "dagli uffici scolastici di tutta Italia. L'elenco si aggiorna più volte al giorno."),
            (ft.Icons.TUNE_ROUNDED, "Scegli le tue classi",
             "Apri il menù ☰ e tocca «Le mie classi»: scegli le classi di concorso che ti interessano. "
             "Poi il filtro «Per me» mostrerà solo gli avvisi giusti per te."),
            (ft.Icons.STAR_ROUNDED, "Cerca e filtra",
             "In alto trovi Tutti, Docenti, ATA, Per me e Salvati. «Filtri» ti fa scegliere regione, provincia e stato "
             "(attivi, in scadenza, scaduti). Con «Nascondi filtri» hai più spazio per gli avvisi."),
            (ft.Icons.EVENT_NOTE_ROUNDED, "Controlla le scadenze",
             "Ogni avviso mostra la data di pubblicazione e la scadenza, anche con l'ora. Un ⚠ vuol dire che la data è "
             "stata letta da un'immagine o stimata: controllala sull'avviso. Fa sempre fede la fonte originale."),
            (ft.Icons.BOOKMARK_ROUNDED, "Salva e candidati",
             "Con il segnalibro salvi un avviso, con la spunta segni che hai inviato la candidatura. «Documento» apre "
             "l'avviso, «Candidati» prepara l'email e «Controlla e apri» ti porta al sito ufficiale."),
            (ft.Icons.RADAR_ROUNDED, "GPS e punteggio",
             "Nel menù ☰ trovi «Dove fare le GPS» (province e bollettini), «Calcola punteggio» e «Radar opportunità», "
             "che ti mostra le province con interpelli per le tue classi."),
        ]

        def open_tutorial(e=None):
            step = {"i": 0}
            t_icon = ft.Icon(TUTORIAL[0][0], size=26, color=BRAND_DARK)
            t_title = ft.Text(TUTORIAL[0][1], size=18, weight=ft.FontWeight.W_700, expand=True)
            t_body = ft.Text(TUTORIAL[0][2], size=13.5)
            t_count = ft.Text("", size=11.5, color=ft.Colors.ON_SURFACE_VARIANT)
            skip_btn = ft.TextButton(content="Salta tutorial")
            back_btn = ft.TextButton(content="Indietro")
            next_btn = ft.FilledButton("Avanti")

            def render():
                i = step["i"]
                icon, title, body = TUTORIAL[i]
                t_icon.icon = icon
                t_title.value = title
                t_body.value = body
                t_count.value = f"{i + 1} di {len(TUTORIAL)}"
                back_btn.visible = i > 0
                skip_btn.visible = i < len(TUTORIAL) - 1
                next_btn.content = "Inizia" if i == len(TUTORIAL) - 1 else "Avanti"
                page.update()

            def finish(ev=None):
                prefs["tutorial_ok"] = "1"
                save_prefs()
                close_dialog(tut_dlg)

            def go_next(ev=None):
                if step["i"] >= len(TUTORIAL) - 1:
                    finish()
                    return
                step["i"] += 1
                render()

            def go_back_step(ev=None):
                if step["i"] > 0:
                    step["i"] -= 1
                    render()

            skip_btn.on_click = finish
            back_btn.on_click = go_back_step
            next_btn.on_click = go_next
            tut_dlg = ft.AlertDialog(
                modal=True,
                title=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[t_icon, t_title]),
                content=ft.Column(tight=True, spacing=10, controls=[t_body, t_count]),
                actions=[skip_btn, back_btn, next_btn],
            )
            render()
            show_dialog(tut_dlg)

        PLAY_URL = "https://play.google.com/store/apps/details?id=it.interpelliscuola.interpelli_scuola"

        def open_review(manual=False):
            """Invito a lasciare una recensione su Google Play. Il negozio non dice se l'utente ha già recensito:
            si ricorda solo la risposta data qui («Recensisci» o «Non chiedere più»)."""
            def later(e=None):
                prefs["review_asked"] = date.today().isoformat()
                save_prefs()
                close_dialog(rev_dlg)

            def never(e=None):
                prefs["review"] = "never"
                save_prefs()
                close_dialog(rev_dlg)

            def go(e=None):
                prefs["review"] = "done"
                save_prefs()
                close_dialog(rev_dlg)
                open_url(PLAY_URL)

            rev_dlg = ft.AlertDialog(
                modal=True,
                title=ft.Text("Ti piace Interpelli Scuola?"),
                content=ft.Text("Se l'app ti è utile, lascia una recensione su Google Play: ci aiuta a farla conoscere "
                                "e a migliorarla. Bastano dieci secondi.", size=13.5),
                actions=[ft.TextButton(content="Non ora" if not manual else "Chiudi", on_click=later)]
                        + ([] if manual else [ft.TextButton(content="Non chiedere più", on_click=never)])
                        + [ft.FilledButton("Recensisci", on_click=go)],
            )
            show_dialog(rev_dlg)

        app_share = ft.Share()

        def share_app():
            text = ("Interpelli Scuola: tutti gli interpelli per le supplenze di docenti e ATA, con scadenze, "
                    f"filtri per classe di concorso e GPS.\n{PLAY_URL}")

            async def go():
                try:
                    await app_share.share_text(text, title="Condividi Interpelli Scuola", subject="Interpelli Scuola")
                except Exception:
                    try:
                        await ft.Clipboard().set(text)
                        notify("Testo copiato: incollalo dove vuoi.")
                    except Exception:
                        pass
            page.run_task(go)

        # ---- Notifiche push (OneSignal): solo Android; classi da «Le mie classi», province a scelta
        push_state = {"svc": None, "failed": False, "new": False}

        def is_android():
            return str(getattr(page, "platform", "")).lower().split(".")[-1] == "android"

        def push_service():
            if push_state["svc"] is None and not push_state["failed"]:
                try:
                    import flet_onesignal as fos
                    # require_consent: finché l'utente non attiva le notifiche l'SDK non raccoglie nulla
                    svc = fos.OneSignal(app_id=PUSH_APP_ID, require_consent=True)
                    try:
                        page.services.append(svc)
                        page.update()
                    except Exception:
                        pass
                    push_state["svc"] = svc
                    push_state["new"] = True
                except Exception:
                    push_state["failed"] = True
            return push_state["svc"]

        async def push_apply(enable):
            """Attiva o disattiva le notifiche e allinea i tag (classi e province) del telefono."""
            svc = push_service()
            if svc is None:
                return "Le notifiche non sono disponibili in questa versione dell'app."
            try:
                if enable:
                    if push_state["new"]:
                        await asyncio.sleep(1.5)            # il servizio deve essere pronto sul telefono
                        push_state["new"] = False
                    await svc.consent_given(True)
                    granted = await svc.notifications.request_permission()
                    if granted is False:
                        return "Per ricevere le notifiche consenti le notifiche dell'app nelle impostazioni del telefono."
                    tags = push_tags(prefs["classes"], prefs["push_prov"])
                    old = [k for k in prefs["push_tags"] if k not in tags]
                    if old:
                        await svc.user.remove_tags(old)
                    await svc.user.add_tags(tags)
                    await svc.user.opt_in_push()
                    prefs["push_tags"] = sorted(tags)
                    prefs["push"] = "1"
                    try:                                   # controllo: i tag devono risultare sul servizio
                        await asyncio.sleep(1.5)
                        got = await svc.user.get_tags(timeout=8)
                        if not any(k in (got or {}) for k in tags):
                            for k, v in tags.items():       # secondo tentativo, un tag alla volta
                                await svc.user.add_tag(k, v)
                            await asyncio.sleep(1.5)
                            got = await svc.user.get_tags(timeout=8)
                        prefs["push_check"] = f"{sum(1 for k in tags if k in (got or {}))}/{len(tags)}"
                    except Exception as ex2:
                        prefs["push_check"] = "?(" + type(ex2).__name__ + ")"
                    try:                                   # controllo sul SERVER di OneSignal (non solo sul telefono)
                        sid = await svc.user.get_onesignal_id(timeout=10)
                        if sid:
                            srv = None
                            for _ in range(4):               # l'SDK manda i tag a gruppi, dopo qualche secondo: si aspetta
                                srv = await asyncio.to_thread(os_get_tags, sid)
                                if srv is not None and all(srv.get(k) == v for k, v in tags.items()):
                                    break
                                await asyncio.sleep(4)
                            if srv is not None:
                                prefs["push_check"] += f" · sul server {sum(1 for k, v in tags.items() if srv.get(k) == v)}/{len(tags)}"
                            else:
                                prefs["push_check"] += " · server non verificabile"
                        else:
                            prefs["push_check"] += " · ID utente non pronto"
                    except Exception as ex3:
                        prefs["push_check"] += " · server ?(" + type(ex3).__name__ + ")"
                else:
                    if prefs["push_tags"]:
                        await svc.user.remove_tags(list(prefs["push_tags"]))
                    await svc.user.opt_out_push()
                    await svc.consent_given(False)
                    prefs["push_tags"] = []
                    prefs["push"] = ""
                save_prefs()
                return ""
            except Exception as ex:
                return f"Non sono riuscito a completare l'operazione ({type(ex).__name__}: {str(ex)[:90]}). Riprova tra poco."

        push_switch = ft.Switch(label="Ricevi le notifiche dei nuovi interpelli")
        push_prov_field = ft.TextField(label="Province (facoltativo)", hint_text="es. Milano, Piacenza",
                                       prefix_icon=ft.Icons.PLACE_ROUNDED, border_radius=14)
        push_info = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        push_msg = ft.Text("", size=12.5, color=ft.Colors.ERROR)

        def push_summary():
            classes = ", ".join(prefs["classes"]) if prefs["classes"] else "tutte le classi"
            return (f"Classi: {classes} (le cambi da «Le mie classi»). Province: scrivile qui sopra, oppure lasciale vuote "
                    "per tutta Italia. La notifica arriva anche ad app chiusa. Non vengono raccolti dati personali.")

        async def push_save(e=None):
            push_msg.value = ""
            if not is_android():
                push_msg.value = "Le notifiche funzionano solo sull'app Android."
                page.update()
                return
            prefs["push_prov"] = [x.strip() for x in re.split(r"[,;]", push_prov_field.value or "") if x.strip()][:20]
            err = await push_apply(bool(push_switch.value))
            if err:
                push_msg.value = err
                push_switch.value = prefs["push"] == "1"
                page.update()
                return
            close_dialog(push_dlg)
            notify(("Notifiche attivate. Etichette registrate: " + str(prefs.get("push_check") or "?"))
                   if prefs["push"] == "1" else "Notifiche disattivate.")

        push_dlg = ft.AlertDialog(
            modal=True, title=ft.Text("Notifiche"),
            content=ft.Column(tight=True, spacing=12, controls=[push_switch, push_prov_field, push_info, push_msg]),
            actions=[ft.TextButton("Chiudi", on_click=lambda e: close_dialog(push_dlg)),
                     ft.FilledButton("Salva", on_click=lambda e: page.run_task(push_save))])

        def open_push(e=None):
            push_switch.value = prefs["push"] == "1"
            push_prov_field.value = ", ".join(prefs["push_prov"])
            push_info.value = push_summary() if is_android() else "Le notifiche sono disponibili solo sull'app Android."
            push_msg.value = ""
            show_dialog(push_dlg)

        async def push_resync():
            """All'avvio, se le notifiche sono attive, riallinea i tag (le classi possono essere cambiate)."""
            if prefs.get("push") == "1" and is_android():
                await push_apply(True)

        def maybe_ask_review():
            """Una volta sola dopo qualche giorno d'uso su Android, poi al massimo ogni 14 giorni, mai se ha già
            risposto «Recensisci» o «Non chiedere più»."""
            try:
                prefs["opens"] = str(int(prefs.get("opens") or 0) + 1)
                if not prefs.get("first_seen"):
                    prefs["first_seen"] = date.today().isoformat()
                save_prefs()
                if str(getattr(page, "platform", "")).lower().split(".")[-1] != "android":
                    return
                if prefs.get("review") in ("done", "never") or int(prefs["opens"]) < 5:
                    return
                if (date.today() - date.fromisoformat(prefs["first_seen"])).days < 3:
                    return
                if prefs.get("review_asked") and (date.today() - date.fromisoformat(prefs["review_asked"])).days < 14:
                    return
                open_review()
            except Exception:
                pass

        first_time = prefs.get("intro_ok") != "1"
        if prefs.get("intro_ok") != "1":
            def intro_close(e=None, tutorial=True):
                prefs["intro_ok"] = "1"
                save_prefs()
                close_dialog(intro_dlg)
                if tutorial and prefs.get("tutorial_ok") != "1":
                    open_tutorial()
            intro_dlg = ft.AlertDialog(
                modal=True,
                title=ft.Text("Prima di iniziare"),
                content=ft.Column(tight=True, spacing=8, controls=[
                    ft.Text("Interpelli Scuola è un'app indipendente e NON rappresenta nessun ente governativo: non è "
                            "collegata al Ministero dell'Istruzione e del Merito né agli Uffici Scolastici.", size=13,
                            weight=ft.FontWeight.W_600),
                    ft.Text("Gli avvisi sono letti dai siti ufficiali; ogni avviso ha il link alla fonte originale, che "
                            "fa sempre fede. Controlla lì prima di candidarti.", size=13),
                    ft.TextButton(content="Ministero dell'Istruzione e del Merito", icon=ft.Icons.ACCOUNT_BALANCE_ROUNDED,
                                  url="https://www.mim.gov.it/"),
                    ft.TextButton(content="Elenco delle fonti ufficiali", icon=ft.Icons.LIST_ALT_ROUNDED,
                                  on_click=lambda e: (intro_close(tutorial=False), open_sources())),
                ]),
                actions=[ft.TextButton(content="Ho capito", on_click=intro_close)],
            )
            show_dialog(intro_dlg)
        if first_time:
            prefs["opens"] = "1"
            prefs["first_seen"] = date.today().isoformat()
            save_prefs()
        else:
            maybe_ask_review()
        if prefs.get("push") == "1":
            page.run_task(push_resync)
        if empty or not recent:
            prefs["last_auto"] = datetime.now().isoformat(timespec="seconds")
            save_prefs()
            refresh()

    except Exception as ex:
        print(f"Errore generale nell'app: {ex}")
        raise


async def main(page: ft.Page):
    raw = None
    try:
        raw = await ft.SharedPreferences().get("prefs")
    except Exception:
        pass
    build(page, raw)


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")

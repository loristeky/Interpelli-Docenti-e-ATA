#!/usr/bin/env python3
"""Pubblica l'elenco degli interpelli in un file JSON che l'app scarica in un colpo solo.

Gira su GitHub Actions (vedi .github/workflows/pubblica-interpelli.yml) ogni 30 minuti circa: legge le fonti come fa
l'app (pagine degli interpelli e notizie degli uffici), tiene gli avvisi dei giorni scorsi e scrive `interpelli.json`.
Contiene solo informazioni pubbliche degli avvisi (titolo, indirizzo, ufficio, date, classi, allegato, email della
scuola): nessun dato personale. L'elenco precedente (--prec) fa da memoria, così ad ogni giro si scaricano solo gli
avvisi nuovi.

Uso:  python tools/export_interpelli.py --prec prec.json --out interpelli.json
"""
import argparse
import json
import re
import os
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError
from datetime import date, datetime, timedelta
from importlib import util
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
DURATA_MAX = 200           # avvisi da cui leggere la durata a ogni giro
DURATA_SECONDS = 420
FILE_EXT_RE_P = re.compile(r"\.(?:pdf|docx?|odt)(?:\?.*)?$", re.I)
KEEP_DAYS = 60            # quanto indietro tenere gli avvisi
MAX_ROWS = 8000
RECHECK = 150             # avvisi senza scadenza da rileggere per giro
RECHECK_SECONDS = 600     # tempo massimo per quel lavoro (poi si prosegue e il resto va al giro dopo)


def load_app():
    os.environ.setdefault("FLET_APP_STORAGE_DATA", tempfile.mkdtemp())
    os.environ.setdefault("INTERPELLI_OCR", "1")        # sul server si leggono anche immagini e PDF scansionati (se c'è tesseract)
    sys.modules.setdefault("flet", MagicMock())
    spec = util.spec_from_file_location("interpelli_app", ROOT / "main.py")
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.HOST_GAP = float(os.environ.get("INTERPELLI_HOST_GAP", "1.5"))     # una richiesta alla volta per sito, con pausa
    return module


def read_prev(path, tried_path=None):
    rows, tried = [], set()
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        rows = [r for r in data.get("righe", []) if isinstance(r, list) and len(r) == 11]
        tried = set(data.get("provati", []))                  # vecchio formato: ancora dentro l'elenco
    except (OSError, ValueError, AttributeError):
        pass
    if tried_path:
        try:
            tried |= set(json.loads(Path(tried_path).read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError):
            pass
    return rows, tried


def read_prev_flag(path, name):
    try:
        return bool(json.loads(Path(path).read_text(encoding="utf-8")).get(name))
    except (OSError, ValueError, AttributeError, TypeError):
        return False


def read_prev_durate(path):
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8")).get("durate", {})
        return {u: v for u, v in d.items() if isinstance(u, str) and isinstance(v, str) and v}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def read_prev_ocr(path):
    try:
        return {u for u in json.loads(Path(path).read_text(encoding="utf-8")).get("ocr", []) if isinstance(u, str)}
    except (OSError, ValueError, AttributeError, TypeError):
        return set()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prec", default="prec.json")
    ap.add_argument("--out", default="interpelli.json")
    ap.add_argument("--prec-provati", default=None)
    ap.add_argument("--out-provati", default=None, help="dove scrivere l'elenco degli avvisi già provati (l'app non lo scarica)")
    args = ap.parse_args(argv)

    app = load_app()
    rows, tried = read_prev(args.prec, args.prec_provati)
    prev_ocr = read_prev_ocr(args.prec)
    durate = read_prev_durate(args.prec)
    date_fix_done = read_prev_flag(args.prec, "date_fix")
    date_fix2_done = read_prev_flag(args.prec, "date_fix2")
    by_url = {r[1]: r for r in rows}
    known = set(by_url)

    jobs = []
    for region, sources in app.SOURCES.items():
        for src in sources:
            pages = src[2] if len(src) > 2 else 1
            for p in range(1, pages + 1):
                jobs.append((region, src[0], app.get_page_url(src[1], p), False))
    jobs += [(r, n, u, True) for r, n, u in app.deep_pages(app.SOURCES.items())]

    reached = 0
    new = 0
    with ThreadPoolExecutor(max_workers=24) as pool:
        futures = [pool.submit(app.parse_source_page, r, n, u, known, d) for r, n, u, d in jobs]
        for fut in as_completed(futures):
            try:
                items, ok = fut.result()
            except Exception as ex:
                print(f"fonte in errore: {ex}")
                continue
            reached += 1 if ok else 0
            for it in items:
                if it[1] not in by_url:
                    by_url[it[1]] = list(it)
                    new += 1
    print(f"Fonti raggiunte: {reached}/{len(jobs)} · nuovi avvisi: {new}")
    if app.ROBOTS_SKIPPED:
        print("Siti non letti perché il loro robots.txt vieta l'accesso automatico: " + ", ".join(sorted(app.ROBOTS_SKIPPED)))
    for name in sorted(app.DIGEST_SOURCES):       # fonti con PDF riassuntivo: quante righe ci sono nell'elenco
        n = sum(1 for r in by_url.values() if r[3] == name)
        print(f"{name}: {n} interpelli nell'elenco (da PDF riassuntivo)")

    # avvisi senza scadenza: riprova a leggerla negli allegati (una volta sola per avviso)
    # con l'OCR attivo gli avvisi già provati senza scadenza si riprovano una volta (chiave con suffisso): ora si leggono
    # anche immagini e PDF scansionati
    if not hasattr(app, "ocr_available"):
        print("ATTENZIONE: main.py è una versione vecchia (senza OCR): caricalo su GitHub insieme agli altri file.")
        app.OCR_FOUND = set()
        app.ocr_available = lambda: False
    suffix = "|v3o" if app.ocr_available() else "|v3"      # v3: allegati Liferay (.pdf/codice), scadenze relative
    print(f"OCR: {'attivo (' + app.OCR_STATE['lang'] + ')' if app.ocr_available() else 'non disponibile (manca tesseract)'}")
    # scadenze impossibili (molto prima della pubblicazione, es. «20 maggio 2024» letto da un testo estraneo):
    # si cancellano e l'avviso si rilegge
    for r in by_url.values():
        try:
            if r[6] and r[5] and (date.fromisoformat(r[5][:10]) - date.fromisoformat(r[6][:10])).days > 365:
                r[6] = None
                if r[9] and r[9].lower().split("?")[0].endswith((".png", ".jpg", ".jpeg", ".webp", ".gif")):
                    r[9] = ""
                tried.discard(r[1] + suffix)
                tried.discard(r[1])
        except (ValueError, TypeError):
            pass
    # Albo Argo: letto ora dall'interfaccia pubblica (una volta, anche se già provato in passato); vanno per primi
    for r in by_url.values():
        if not r[6] and "portaleargo.it/albopretorio" in (r[1] or "") and r[1] + "|a1" not in tried:
            tried.discard(r[1] + suffix)
            tried.discard(r[1])
    # Pagine del Ministero senza scadenza: molte rimandano a Nuvola (Madisoft), letto ora dall'interfaccia pubblica
    for r in by_url.values():
        if not r[6] and "mim.gov.it" in (r[1] or "") and (r[1] + "|n1" not in tried or r[1] + "|x3" not in tried):
            tried.discard(r[1] + suffix)
            tried.discard(r[1])
    # Pagine del Ministero con titolo generico: si rilegge una volta il sottotitolo («IC di Nave, 1 posto sostegno, ... 12 h»)
    for r in by_url.values():
        if "mim.gov.it" in (r[1] or "") and not r[6] and r[1] + "|l3" not in tried:
            tried.discard(r[1] + suffix)
            tried.discard(r[1])
    todo = [r for r in by_url.values() if not r[6] and r[3] not in app.NO_RECHECK_SOURCES and r[1] + suffix not in tried]
    todo.sort(key=lambda r: 0 if "portaleargo.it/albopretorio" in (r[1] or "") else 1)
    todo = todo[:RECHECK]
    diag = 0
    diag_argo = 0
    diag_axios = [0]
    diag_nuvola = [0]
    diag_pc = [0]
    diag_lead = [0]

    def ricontrolla(r):
        """Cerca la scadenza (e la mail) di un avviso: allegato salvato, poi riapre la pagina (allegati, immagini, link)."""
        info = app.enrich_from_doc({"doc_url": r[9], "published": r[5] or "", "email": r[10] or "",
                                    "deadline": None, "text": ""})
        again = None
        if not info.get("deadline") and app.AXIOS_RE.search(r[9] or ""):
            ax = app.axios_details(r[9], r[0] or "")        # il link salvato è già quello di Axios: lo si legge subito
            if ax and ax.get("deadline"):
                info["deadline"], info["deadline_src"] = ax["deadline"], "piattaforma Axios"
            elif diag_axios[0] < 5:
                diag_axios[0] += 1
                print(f"Axios senza scadenza: {r[9][:90]} -> {app.AXIOS_WHY.get('last')}", flush=True)
        if not info.get("deadline") and (app.NUVOLA_RE.search(r[9] or "") or app.NUVOLA_LIST_RE.search(r[9] or "")):
            nv = app.nuvola_details(r[9], r[0] or "")      # il link salvato è già quello di Nuvola: lo si legge subito
            if nv and nv.get("deadline"):
                info["deadline"], info["deadline_src"] = nv["deadline"], "piattaforma Nuvola"
            elif diag_nuvola[0] < 8:
                diag_nuvola[0] += 1
                print(f"Nuvola senza scadenza: {r[9][:100]} -> {app.NUVOLA_WHY.get('last')}", flush=True)
        if not info.get("deadline"):                      # allegato salvato insufficiente: si riapre l'avviso (tutti gli allegati)
            try:
                again = app.fetch_page_details(r[1], r[5] or None)
            except Exception:
                again = None
        return info, again

    # In parallelo e con un tempo massimo: gli avvisi non finiti nel tempo restano da fare al giro successivo
    t0 = time.time()
    done = 0
    pool = ThreadPoolExecutor(max_workers=8)
    futs = {pool.submit(ricontrolla, r): r for r in todo}
    try:
        for fut in as_completed(futs, timeout=RECHECK_SECONDS):
            r = futs[fut]
            try:
                info, again = fut.result()
            except Exception:
                continue
            if again and again.get("deadline"):
                info["deadline"] = again["deadline"]
                info["ocr"] = bool(again.get("ocr"))
            if again and again.get("email") and not info.get("email"):
                info["email"] = again["email"]
            if again and again.get("doc_url") and not r[9]:
                r[9] = again["doc_url"]                   # avviso che rimanda a un'altra pagina: «Documento» apre quella
            if not info.get("deadline") and diag < 25:
                diag += 1
                print(f"Senza scadenza: {r[1]}" + (f" (pagina non letta: {app.FETCH_WHY.get(r[1])})" if again is None else
                                                  f" (pagina letta, {len(again.get('text',''))} caratteri, "
                                                  f"allegati: {len(again.get('doc_urls') or [])})"), flush=True)
            if not info.get("deadline") and again and "piacenza" in (r[1] or "") and diag_pc[0] < 3:
                diag_pc[0] += 1
                print(f"Piacenza dettaglio: testo «{again.get('text','')[:200]!r}» link {(again.get('link_urls') or [])[:6]} "
                      f"doc_url {again.get('doc_url')!r}", flush=True)
            tried.add(r[1])
            tried.add(r[1] + suffix)
            if "mim.gov.it" in (r[1] or ""):
                tried.add(r[1] + "|l3")
                lead = (again or {}).get("lead") or ""
                if not lead and "brescia" in (r[1] or "") and diag_lead[0] < 2:       # diagnostica: dov'è il sottotitolo nella pagina vera
                    diag_lead[0] += 1
                    try:
                        raw = app.fetch_url(r[1])
                        hh = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else str(raw)
                        k = re.search(r"pubblica\w*\s+l.interpell", hh, re.I)
                        h1 = re.search(r"<h1\b", hh, re.I)
                        print(f"DIAG sottotitolo: pagina {len(hh)} car., h1 in {h1.start() if h1 else None}, "
                              f"«Si pubblica» in {k.start() if k else None}: {hh[max(0, k.start() - 250):k.start() + 250]!r}" if k else
                              f"DIAG sottotitolo: pagina {len(hh)} car., h1 in {h1.start() if h1 else None}, frase non presente; "
                              f"dopo h1: {re.sub(chr(10) + '+', ' ', hh[h1.start():h1.start() + 700])!r}" if h1 else
                              f"DIAG sottotitolo: pagina {len(hh)} car., niente h1", flush=True)
                    except Exception as ex:
                        print(f"DIAG sottotitolo: errore {type(ex).__name__}", flush=True)
                if lead and lead.lower() not in (r[0] or "").lower():
                    r[0] = f"{r[0]} – {lead}"[:230]
                    if not r[7]:
                        r[7] = app.detect_cdc(r[0], "")
                    if r[8] in ("", "Non specificato", "Posto Ordinario / Altro") and "sostegno" in lead.lower():
                        r[8] = "Posto di Sostegno"
                tried.add(r[1] + "|n1")
                tried.add(r[1] + "|x3")
                if info.get("deadline") and "nuvola" in (info.get("deadline_src") or "").lower() and diag_argo < 6:
                    diag_argo += 1
                    print(f"Nuvola: {r[1]} -> scadenza {info.get('deadline')}", flush=True)
            if "portaleargo.it/albopretorio" in (r[1] or ""):
                tried.add(r[1] + "|a1")
                if diag_argo < 6:
                    diag_argo += 1
                    print(f"Argo: {r[1]} -> scadenza {info.get('deadline')}, pubblicazione {again.get('published') if again else '?'}", flush=True)
            if info.get("deadline"):
                r[6] = info["deadline"]
                if info.get("ocr"):
                    app.OCR_FOUND.add(r[1])
            if info.get("email") and not r[10]:
                r[10] = info["email"]
            done += 1
            if done % 10 == 0:
                print(f"Riletti {done}/{len(todo)} avvisi senza scadenza ({int(time.time() - t0)} s)", flush=True)
    except TimeoutError:
        print(f"Tempo massimo per rileggere le scadenze ({RECHECK_SECONDS} s): il resto al prossimo giro", flush=True)
    pool.shutdown(wait=False, cancel_futures=True)
    print(f"Riletti {done}/{len(todo)} avvisi senza scadenza in {int(time.time() - t0)} s", flush=True)

    # Diagnostica: per gli uffici con più avvisi senza scadenza si stampa cosa c'è nella pagina e negli allegati,
    # così si capisce come è scritta la scadenza (si legge nel log del giro, non cambia nessun dato)
    DIAG_OFFICES = ("Firenze", "Como", "Cremona", "Piacenza", "Pisa", "Modena", "Brescia", "Varese")
    KW = re.compile(r"scadenz|entro|termine|presentar|candidatur|disponibilit|manifestar", re.I)

    def spunti(txt, n=3, w=260):
        out = []
        for m in KW.finditer(txt or ""):
            a = max(0, m.start() - 40)
            frag = re.sub(r"\s+", " ", txt[a:m.start() + w]).strip()
            if all(frag[:30] not in o for o in out):
                out.append(frag)
            if len(out) >= n:
                break
        return out

    if os.environ.get("INTERPELLI_DIAG", "1") == "1":
        recent_lim = (date.today() - timedelta(days=20)).isoformat()
        picked = []
        try:                                      # Argo Mad-Interpello: dove prende i dati la pagina (solo file pubblici della pagina)
            base = "https://madinterpello.portaleargo.it/"
            raw = app.fetch_url(base + "index.html")
            idx = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else str(raw)
            srcs = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', idx, re.I)
            print(f"DIAG Argo Mad-Interpello: index {len(idx)} car., script {srcs[:6]}", flush=True)
            for sj in srcs[:3]:
                if sj.startswith("//") or ("://" in sj and "portaleargo.it" not in sj):
                    continue
                jr = app.fetch_url(sj if "://" in sj else base + sj.lstrip("/"))
                js = jr.decode("utf-8", "replace") if isinstance(jr, bytes) else str(jr)
                api = sorted(set(re.findall(r"https://[\w.-]*portaleargo\.it[\w./-]*", js)))[:12]
                rest = sorted(set(re.findall(r'["\'](/?(?:api|rest|public)[\w./-]*interpell[\w./-]*)["\']', js, re.I)))[:12]
                print(f"DIAG   {sj[:60]}: {len(js)} car., indirizzi {api}, percorsi {rest}", flush=True)
        except Exception as ex:
            print(f"DIAG Argo Mad-Interpello: errore {type(ex).__name__}: {str(ex)[:100]}", flush=True)
        for off in DIAG_OFFICES:
            cand = [r for r in by_url.values() if not r[6] and off in (r[3] or "") and (r[5] or "") >= recent_lim]
            cand.sort(key=lambda r: r[5] or "", reverse=True)
            picked += cand[:2]
        print(f"DIAGNOSI scadenze mancanti: {len(picked)} avvisi", flush=True)
        for r in picked:
            try:
                info = app.fetch_page_details(r[1], r[5] or None, follow=False, hint=r[0] or "") or {}
            except Exception as ex:
                print(f"DIAG {r[3]} | {r[1]} | errore {type(ex).__name__}", flush=True)
                continue
            txt = info.get("text") or ""
            if "Piacenza" in (r[3] or "") and not txt:
                try:
                    raw_pg = app.fetch_url(r[1])
                    print(f"   pagina grezza: {len(raw_pg)} car., anti-robot {app.is_bot_wall(raw_pg)}, "
                          f"wp-json {'api.w.org' in raw_pg}, inizio «{re.sub(chr(10), ' ', re.sub(r'<script.*?</script>', '', raw_pg, flags=re.S)[:300])}»", flush=True)
                except Exception as ex:
                    print(f"   pagina grezza: errore {type(ex).__name__}: {str(ex)[:100]}", flush=True)
            print(f"DIAG {r[3]} | {r[1]} | titolo «{(r[0] or '')[:70]}» | pagina {len(txt)} car., "
                  f"allegati {len(info.get('doc_urls') or [])}, doc_url {(r[9] or '')[:80]!r}", flush=True)
            for sp in spunti(txt):
                print(f"   pagina: …{sp}…", flush=True)
            if not spunti(txt):
                print(f"   testo pagina: «{re.sub(chr(10), ' ', txt[:900])}»", flush=True)
            if not (info.get("doc_urls") or r[9]):
                hrefs = [h for h in re.findall(r'href=["\']([^"\']+)["\']', info.get("html") or "", re.I)
                         if re.search(r"upload|allegat|download|signed|\.p7m|\.pdf|\.docx?|attach|file", h, re.I)]
                for h in list(dict.fromkeys(hrefs))[:6]:
                    print(f"   collegamento: {h[:140]}", flush=True)
            for u in ([r[9]] if r[9] else []) + list(info.get("doc_urls") or [])[:2]:
                try:
                    raw = app.fetch_bytes(u, 8_000_000)
                    kind = raw[:8]
                except Exception as ex:
                    print(f"   allegato {u[:90]}: NON SCARICATO ({type(ex).__name__}: {str(ex)[:80]})", flush=True)
                    continue
                try:
                    t, via_ocr = app.doc_text_ex(u, data=raw)
                except Exception as ex:
                    print(f"   allegato {u[:90]}: {len(raw)} byte {kind!r}, errore lettura {type(ex).__name__}", flush=True)
                    continue
                print(f"   allegato {u[:90]}: {len(raw)} byte {kind!r} -> {len(t)} car.{' (OCR)' if via_ocr else ''}", flush=True)
                if kind[:4] != b"%PDF" and len(t) == 0:               # pagina web (albo, Nuvola…): si guarda il suo testo
                    try:
                        sub = app.fetch_page_details(u, r[5] or None, follow=False, hint=r[0] or "") or {}
                        st = sub.get("text") or ""
                        print(f"      pagina web: {len(st)} car., scadenza letta {sub.get('deadline')!r}, "
                              f"allegati {len(sub.get('doc_urls') or [])}", flush=True)
                        for pl in (sub.get("platform_links") or []):
                            print(f"      collegamento a piattaforma: {pl[:140]}", flush=True)
                            try:
                                s2 = app.fetch_page_details(pl, r[5] or None, follow=False, hint=r[0] or "") or {}
                                print(f"         -> scadenza {s2.get('deadline')!r}, testo {len(s2.get('text') or '')} car., "
                                      f"motivo «{getattr(app, 'AXIOS_WHY', {}).get('last', '')}»", flush=True)
                            except Exception as ex:
                                print(f"         -> errore {type(ex).__name__}: {str(ex)[:100]}", flush=True)
                        if not sub.get("platform_links"):
                            hs = [h for h in re.findall(r'href=["\']([^"\']+)["\']', sub.get("html") or "", re.I)
                                  if re.search(r"axios|nuvola|argo|spaggiari|compila|accedi|modulo", h, re.I)]
                            for h in list(dict.fromkeys(hs))[:4]:
                                print(f"      collegamento (non riconosciuto): {h[:140]}", flush=True)
                        t = st
                    except Exception as ex:
                        print(f"      pagina web non letta: {type(ex).__name__}", flush=True)
                for sp in spunti(t):
                    print(f"      …{sp}…", flush=True)

    # Data di pubblicazione impossibile: un avviso non può uscire dopo la propria scadenza (la data era quella del primo
    # ritrovamento). Si porta al giorno della scadenza, così non risulta «nuovo» e finisce al suo posto in elenco.
    cap = 0
    for r in by_url.values():
        if r[6] and r[5] and str(r[5])[:10] > str(r[6])[:10]:
            r[5] = str(r[6])[:10]
            cap += 1
    if cap:
        print(f"Date di pubblicazione dopo la scadenza corrette: {cap}", flush=True)

    # Titoli presi per errore da una pagina di controllo anti-robot («One moment, please...»): si torna al titolo dell'indirizzo
    wall = 0
    for r in by_url.values():
        if app.BOT_WALL_RE.search(r[0] or "") and len(r[0] or "") < 60:
            r[0] = app.slug_title(r[1]) or r[0]
            for suf in ("", "|v2", "|v2o", "|v3", "|v3o", "|p1", "|p2", "|a1", "|n1", "|x3"):
                tried.discard(r[1] + suf)                # erano stati «provati» sulla pagina sbagliata: si rifanno
            wall += 1
    if wall:
        print(f"Titoli da pagine anti-robot ripristinati dall'indirizzo: {wall}", flush=True)

    # Titoli generici («Vai all'interpello ›»): si riapre la pagina e si prende il testo dell'avviso (a gruppi per giro)
    if hasattr(app, "GENERIC_TITLE_RE"):
        gen = [r for r in by_url.values()
               if app.GENERIC_TITLE_RE.match(r[0] or "") or app.URL_TITLE_RE.match(r[0] or "")][:300]
        if gen:
            def titolo(r):
                info = app.fetch_page_details(r[1], r[5] or None, follow=False)
                if not info:
                    return r, (app.file_title(r[0]) if app.URL_TITLE_RE.match(r[0] or "") else "")
                if app.URL_TITLE_RE.match(r[0] or ""):          # titolo = indirizzo: si usa il titolo vero della pagina
                    return r, (info.get("page_title") or app.title_from_html(info.get("html", ""))
                               or app.title_from_text(info.get("text", "")) or app.file_title(r[0]))
                return r, app.title_from_text(info.get("text", ""))
            fixed = 0
            pool2 = ThreadPoolExecutor(max_workers=8)
            futs2 = [pool2.submit(titolo, r) for r in gen]
            try:
                for fut in as_completed(futs2, timeout=240):
                    try:
                        r, t = fut.result()
                    except Exception:
                        continue
                    if t:
                        r[0] = t
                        fixed += 1
            except TimeoutError:
                pass
            pool2.shutdown(wait=False, cancel_futures=True)
            print(f"Titoli generici corretti: {fixed}/{len(gen)}", flush=True)

    # Data di pubblicazione REALE: gli avvisi con una data solo ipotizzata (trovati oggi) si riaprono e si prende la data
    # scritta nella pagina. Solo date lette davvero (metadati, <time>, testo); a gruppi per giro.
    pdone = set(tried)
    pcheck = sorted((r for r in by_url.values() if r[1] + "|p2" not in pdone and r[3] not in app.NO_RECHECK_SOURCES),
                    key=lambda r: (0 if not r[5] else 1, -int((r[5] or "0").replace("-", "")[:8] or 0)))[:400]
    if pcheck:
        def leggi_data(r):
            info = app.fetch_page_details(r[1], None, follow=False)
            return r, info
        pfix = 0
        pool3 = ThreadPoolExecutor(max_workers=8)
        futs3 = [pool3.submit(leggi_data, r) for r in pcheck]
        try:
            for fut in as_completed(futs3, timeout=300):
                try:
                    r, info = fut.result()
                except Exception:
                    continue
                if info is None:
                    continue
                tried.add(r[1] + "|p2")
                if info.get("published") and info.get("published_src") in (
                        "metadati della pagina", "data indicata nella pagina", "testo dell'avviso", "albo online"):
                    if info["published"] != r[5]:
                        r[5] = info["published"]
                        pfix += 1
        except TimeoutError:
            pass
        pool3.shutdown(wait=False, cancel_futures=True)
        print(f"Date di pubblicazione lette dalla pagina: {pfix} corrette su {len(pcheck)} controllate", flush=True)

    # Pagine-elenco prese per avvisi (indice di provincia, etichette, categorie): non sono avvisi
    for u in [u for u, r in by_url.items() if app.is_index_page(u, r[0])]:
        by_url.pop(u, None)

    # Avvisi già scartati perché vecchi (oltre KEEP_DAYS): se un sito li mostra ancora, non sono nuovi e non si rimettono
    for u in [u for u in by_url if (u + "|old") in tried]:
        by_url.pop(u, None)

    # Pagina non leggibile (controllo anti-robot): la data «di oggi» si sostituisce con quella ricavabile dagli indirizzi
    oggi_s = date.today().isoformat()
    for r in by_url.values():
        if (r[5] or "") >= (date.today() - timedelta(days=2)).isoformat():
            d = app.date_from_url(r[1], r[9] or "")
            if d and d < (r[5] or oggi_s):
                r[5] = d

    if hasattr(app, "sane_published"):                   # date di pubblicazione nel futuro (lette per errore) -> corrette
        for r in by_url.values():
            r[5] = app.sane_published(r[5], r[1], r[6])

    # Data di pubblicazione mancante.
    #  - avviso NUOVO (non era nell'elenco precedente) e ancora aperto: l'abbiamo trovato oggi;
    #  - avviso scaduto: il giorno prima della scadenza;
    #  - avviso VECCHIO già nell'elenco: mai «oggi» (la data di oggi data per errore si ripara con la data
    #    scritta nell'indirizzo /AAAA/MM/GG/, o con il giorno prima della scadenza).
    oggi = date.today().isoformat()

    def giorno_prima(dl):
        try:
            return (date.fromisoformat(dl[:10]) - timedelta(days=1)).isoformat()
        except ValueError:
            return ""

    for r in by_url.values():
        dl = (r[6] or "")[:10]
        m = re.search(r"/(\d{4})/(\d{2})/(\d{2})/", r[1] or "")
        url_date = f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else ""
        if not url_date:
            url_date = app.date_from_url(r[1], r[9] or "")
        if r[5] == oggi and r[1] in known:             # data di oggi messa per errore a un avviso già noto
            if url_date and url_date < oggi:
                r[5] = url_date
            elif dl and dl < oggi:
                r[5] = giorno_prima(dl) or r[5]
            elif not date_fix_done:
                r[5] = ""                                # riparazione una tantum: data sconosciuta, non «oggi»
            continue
        if not r[5]:
            if url_date and url_date <= oggi:
                r[5] = url_date
            elif dl and dl < oggi:
                r[5] = giorno_prima(dl) or oggi
            elif r[1] not in known and "piacenza.edu.it" not in (r[1] or ""):
                r[5] = oggi                              # (le scuole di Piacenza mostrano tutto l'archivio: senza data certa restano senza)

    # Riparazione una tantum: avvisi delle scuole di Piacenza (i siti non scrivono la data) segnati «oggi» o «ieri»
    # solo perché ritrovati: data sconosciuta (in fondo all'elenco), non «oggi».
    if not date_fix2_done:
        ieri = (date.today() - timedelta(days=1)).isoformat()
        for r in by_url.values():
            if r[1] in known and r[5] in (oggi, ieri) and "piacenza.edu.it" in (r[1] or "") \
                    and not app.date_from_url(r[1], r[9] or ""):
                r[5] = ""

    # Avvisi comparsi da poco senza data nell'indirizzo (siti che non scrivono la data nell'elenco, come le scuole di
    # Piacenza): la data «Pubblicato: gg.mm.aaaa» si legge dalla pagina, così non risultano pubblicati oggi.
    # Una prova sola per avviso (marcatore |p3), al massimo 60 a giro.
    p_from = (date.today() - timedelta(days=2)).isoformat()
    p_todo = [r for r in by_url.values()
              if ((r[5] or "") >= p_from or (not r[5] and "piacenza.edu.it" in (r[1] or "")))
              and (r[1] + "|p4") not in tried and not FILE_EXT_RE_P.search(r[1] or "")
              and not re.search(r"/\d{4}/\d{2}/\d{2}/", r[1] or "") and not app.date_from_url(r[1], r[9] or "")]
    p_todo.sort(key=lambda r: r[5] or "", reverse=True)
    p_todo = p_todo[:60]

    def leggi_data(r):
        try:
            info = app.fetch_page_details(r[1], None, follow=False, hint=r[0] or "") or {}
        except Exception:
            return None
        return info

    fixed_p = 0
    p_ok = set()
    if p_todo:
        pool_p = ThreadPoolExecutor(max_workers=6)
        futs_p = {pool_p.submit(leggi_data, r): r for r in p_todo}
        try:
            for fut in as_completed(futs_p, timeout=240):
                r = futs_p[fut]
                try:
                    info = fut.result()
                except Exception:
                    continue
                if not info or not (info.get("text") or info.get("published")):
                    continue                                 # pagina non leggibile adesso: si riprova al prossimo giro
                tried.add(r[1] + "|p4")
                pub = info.get("published") or ""
                if pub and (not r[5] or pub < r[5]) and pub <= oggi and info.get("published_src") != "elenco dell'ufficio":
                    r[5] = pub
                    p_ok.add(r[1])
                    fixed_p += 1
                if not r[6] and info.get("deadline"):
                    r[6] = info["deadline"]
        except TimeoutError:
            print("Tempo massimo per le date di pubblicazione: il resto al prossimo giro", flush=True)
        pool_p.shutdown(wait=False, cancel_futures=True)
    print(f"Date di pubblicazione dalla pagina: provati {len(p_todo)} avvisi, corrette {fixed_p}", flush=True)

    # Scuole di Piacenza: il server non legge la data dalla pagina e l'elenco mostra tutto l'archivio, quindi una data
    # «recente» è solo il giorno in cui l'avviso è stato ritrovato. Senza una data certa nell'indirizzo, resta vuota.
    for r in by_url.values():
        if "piacenza.edu.it" in (r[1] or "") and (r[5] or "") >= p_from and r[1] not in p_ok \
                and not app.date_from_url(r[1], r[9] or "") and not re.search(r"/\d{4}/\d{2}/\d{2}/", r[1] or ""):
            r[5] = ""

    if hasattr(app, "reclassify"):                       # regole nuove su classi e destinatario anche per gli avvisi già salvati
        for r in by_url.values():
            r[4], r[7] = app.reclassify(r[0], r[4], r[7] or "")

    if hasattr(app, "trento_assumed_deadline"):         # Trento senza scadenza: giorno di inizio incarico, con ⚠
        for r in by_url.values():
            if r[3] == "USP Trento":
                r[6] = app.trento_assumed_deadline(r[5], r[0]) or r[6]
                if r[6]:
                    app.OCR_FOUND.add(r[1])

    # Ultimo controllo, DOPO aver completato le date di pubblicazione (anche per gli avvisi nuovi): una scadenza molto
    # prima della pubblicazione (es. 30/09 su un avviso del 14/12) è di un testo estraneo alla pagina, non di questo avviso.
    for r in by_url.values():
        try:
            if r[6] and r[5] and (date.fromisoformat(r[5][:10]) - date.fromisoformat(r[6][:10])).days > 365:
                r[6] = None
        except (ValueError, TypeError):
            pass

    # Durata dell'incarico (inizio, fine, ore settimanali): solo per avvisi recenti e non scaduti, pochi per giro.
    # Ogni avviso si prova una volta sola (marcatore |d1); si salva solo se qualcosa è stato trovato.
    d_from = (date.today() - timedelta(days=30)).isoformat()
    d_today = date.today().isoformat()
    d_todo = [r for r in by_url.values()
              if r[1] not in durate and (r[1] + "|d1") not in tried
              and (r[5] or "") >= d_from and (not r[6] or r[6][:10] >= d_today)]
    d_todo.sort(key=lambda r: r[5] or "", reverse=True)
    d_todo = d_todo[:DURATA_MAX]

    def leggi_durata(r):
        try:
            info = app.fetch_page_details(r[1], r[5] or None, follow=False, hint=r[0] or "") or {}
        except Exception:
            return ""
        if info.get("duration"):
            return info["duration"]
        txt = (r[0] or "") + " " + (info.get("text") or "")
        st, en, ore = app.extract_duration(txt, r[5] or None)
        if not (st or en or ore):
            for u in ([r[9]] if r[9] else []) + list(info.get("doc_urls") or []):
                if not u:
                    continue
                try:
                    t = app.doc_text_ex(u)[0]
                except Exception:
                    continue
                st2, en2, ore2 = app.extract_duration(t, r[5] or None)
                st, en, ore = st or st2, en or en2, ore or ore2
                if st or en or ore:
                    break
        return app.pack_duration(st, en, ore)

    t1 = time.time()
    trovate = 0
    if d_todo:
        pool_d = ThreadPoolExecutor(max_workers=6)
        futs_d = {pool_d.submit(leggi_durata, r): r for r in d_todo}
        try:
            for fut in as_completed(futs_d, timeout=DURATA_SECONDS):
                r = futs_d[fut]
                try:
                    v = fut.result()
                except Exception:
                    continue
                tried.add(r[1] + "|d1")
                if v:
                    durate[r[1]] = v
                    trovate += 1
        except TimeoutError:
            print(f"Tempo massimo per le durate ({DURATA_SECONDS} s): il resto al prossimo giro", flush=True)
        pool_d.shutdown(wait=False, cancel_futures=True)
    print(f"Durata dell'incarico: provati {len(d_todo)} avvisi, trovata in {trovate} ({int(time.time() - t1)} s)", flush=True)

    # Avvisi che sono un file (PDF/Word) senza scadenza e che il sito ha tolto («404 non trovato»): non si possono più
    # leggere né aprire, quindi si tolgono dall'elenco. Un solo controllo per file (marcatore |e1), al massimo 80 a giro.
    FILE_URL = re.compile(r"\.(?:pdf|docx?|odt)(?:\?.*)?$", re.I)
    dead = 0
    e_todo = [r for r in by_url.values() if not r[6] and FILE_URL.search(r[1] or "")
              and (r[1] + "|e1") not in tried and (r[5] or "") >= (date.today() - timedelta(days=KEEP_DAYS)).isoformat()]
    e_todo.sort(key=lambda r: r[5] or "", reverse=True)
    for r in e_todo[:80]:
        try:
            app.fetch_bytes(r[1], 2000)
            tried.add(r[1] + "|e1")
        except Exception as ex:
            code = getattr(ex, "code", 0)
            if code in (404, 410):
                tried.add(r[1] + "|e1")
                tried.add(r[1] + "|gone")
            elif code:
                tried.add(r[1] + "|e1")
    for r in list(by_url.values()):
        if (r[1] + "|gone") in tried and not r[6]:
            by_url.pop(r[1], None)
            dead += 1
    if e_todo or dead:
        print(f"File spariti dal sito (404): tolti {dead} avvisi, controllati {min(len(e_todo), 80)}", flush=True)

    limit = (date.today() - timedelta(days=KEEP_DAYS)).isoformat()
    grace = (date.today() - timedelta(days=14)).isoformat()
    keep = [r for r in by_url.values() if (r[5] or "9") >= limit or (r[6] or "") >= grace]
    keep.sort(key=lambda r: r[5] or "", reverse=True)
    keep = keep[:MAX_ROWS]
    alive = {r[1] for r in keep}
    for r in by_url.values():
        if r[1] not in alive and (r[5] or "") and (r[5] or "") < limit:
            tried.add(r[1] + "|old")
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        import push_onesignal
        push_onesignal.notify_new(app, keep, tried)       # notifiche push per i nuovi avvisi (se c'è la chiave)
    except Exception as ex:                               # le notifiche non devono mai bloccare la pubblicazione
        print(f"Notifiche push: non riuscite ({type(ex).__name__}: {str(ex)[:100]})", flush=True)
    proved = sorted({t for t in tried if t.endswith('|old')} | tried & (alive | {u + x for u in alive for x in ('|v2', '|v2o', '|v3', '|v3o', '|p1', '|p2', '|a1', '|n1', '|x3', '|d1', '|e1', '|gone', '|p3', '|p4', '|push')}))[-40000:]
    with_deadline = {r[1] for r in keep if r[6]}
    ocr_urls = sorted(((prev_ocr | app.OCR_FOUND) & alive) & with_deadline)       # scadenze lette da immagini: da verificare
    out = {"aggiornato": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), "righe": keep, "ocr": ocr_urls, "date_fix": 1, "date_fix2": 1,
           "durate": {u: v for u, v in sorted(durate.items()) if u in alive}}
    if args.out_provati:                      # file a parte: l'app scarica solo l'elenco, non questo
        Path(args.out_provati).write_text(json.dumps(proved, separators=(",", ":")), encoding="utf-8")
    else:
        out["provati"] = proved
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    week = (date.today() - timedelta(days=7)).isoformat()
    recent_rows = [r for r in keep if (r[5] or "") >= week]
    recent = {"aggiornato": out["aggiornato"], "righe": recent_rows,
              "ocr": [u for u in ocr_urls if u in {r[1] for r in recent_rows}],
              "durate": {r[1]: durate[r[1]] for r in recent_rows if r[1] in durate}}
    Path(args.out).with_name("recenti.json").write_text(json.dumps(recent, ensure_ascii=False, separators=(",", ":")),
                                                        encoding="utf-8")
    print(f"Scritti {len(keep)} avvisi in {args.out}")
    return 0


if __name__ == "__main__":
    _code = main()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(_code or 0)   # niente attese su eventuali letture rimaste appese

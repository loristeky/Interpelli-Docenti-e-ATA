#!/usr/bin/env python3
"""Invio delle notifiche push (OneSignal) per i nuovi interpelli.

Chiamato da tools/export_interpelli.py a fine giro. Ogni avviso nuovo viene mandato solo ai telefoni che hanno i
tag giusti (classe di concorso e provincia scelte nell'app, oppure «tutte»). Nessun dato personale: OneSignal
conosce solo i tag e un identificativo anonimo del telefono.

Variabili d'ambiente:
  ONESIGNAL_API_KEY   chiave REST (segreto di GitHub). Se manca non si invia nulla e non è un errore.
  ONESIGNAL_APP_ID    facoltativa: di default quella dell'app (main.PUSH_APP_ID)
  PUSH_DRY_RUN=1      stampa cosa invierebbe senza inviare

Il «già notificato» è ricordato con un marcatore «|push» accanto all'indirizzo (nello stesso elenco degli avvisi già
provati): al primo giro si segnano tutti gli avvisi presenti senza inviare nulla, per non mandare centinaia di
notifiche vecchie.
"""
import json
import os
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta

API = "https://api.onesignal.com/notifications"
MARK = "|push"
PLAYERS_FOR_TEST = None   # solo per i test: elenco telefoni finto
MAX_PER_RUN = 30          # oltre questa soglia gli altri restano per il giro dopo
RECENT_DAYS = 2           # si avvisa solo per avvisi pubblicati negli ultimi giorni


def notice_codes(row):
    """Classi dell'avviso (r[7]); per gli ATA il codice «ATA»; vuoto se non si capisce."""
    codes = [c.strip() for c in str(row[7] or "").split(",") if c.strip()]
    if not codes and str(row[4] or "").upper() == "ATA":
        codes = ["ATA"]
    return codes


def phone_prefs(tags):
    """(classi, province) scelte da un telefono, dai suoi tag. Due formati:
    - nuovo: c_tutte = «|a028|adee|» e p_tutte = «|piacenza|» (elenco dentro il valore), «1» = tutte;
    - vecchio (app fino alla 1.1.4): un tag per classe/provincia (c_a028 = 1, p_piacenza = 1, c_tutte = 1)."""
    tags = tags or {}

    def leggi(prefix):
        tutte = str(tags.get(prefix + "tutte") or "")
        if tutte.startswith("|"):
            return {x for x in tutte.split("|") if x}
        found = {k[len(prefix):] for k, v in tags.items() if k.startswith(prefix) and str(v) == "1"}
        return found

    return leggi("c_"), leggi("p_")


def recipients(app, row, players):
    """Id dei telefoni a cui mandare questo avviso. `players` = [(id, classi, province)]."""
    codes = {app.push_slug(c) for c in notice_codes(row)} - {""}
    prov = app.push_slug(app.push_province(row[3]))
    out = []
    for pid, classes, provinces in players:
        ok_class = "tutte" in classes or bool(codes & classes)
        ok_prov = "tutte" in provinces or (bool(prov) and prov in provinces)
        if ok_class and ok_prov:
            out.append(pid)
    return out


def list_players(key, app_id):
    """Tutti i telefoni registrati: [(id, classi, province)]. None se l'elenco non si può leggere adesso."""
    players, offset = [], 0
    while True:
        url = f"https://api.onesignal.com/players?app_id={app_id}&limit=300&offset={offset}"
        req = urllib.request.Request(url, headers={"Authorization": f"Key {key}", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.loads(r.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as ex:
            print(f"Notifiche push: elenco telefoni HTTP {ex.code} {ex.read().decode('utf-8', 'replace')[:120]}", flush=True)
            return None
        except Exception as ex:
            print(f"Notifiche push: elenco telefoni {type(ex).__name__}", flush=True)
            return None
        chunk = d.get("players") or []
        for pl in chunk:
            c, p = phone_prefs(pl.get("tags"))
            if pl.get("id") and (c or p):
                players.append((pl["id"], c, p))
        offset += 300
        if len(chunk) < 300 or offset >= (d.get("total_count") or 0):
            return players


def build_payloads(app, row, app_id, ids):
    """Un invio per ogni gruppo di 1000 telefoni destinatari (OneSignal non ne accetta di più per volta)."""
    title_cdc = ", ".join(notice_codes(row)[:3])
    title = f"Nuovo interpello{' · ' + title_cdc if title_cdc else ''}"
    body = f"{(row[0] or '').strip()[:140]} — {row[3]}"
    if row[6]:
        body += f". Scadenza: {fmt_deadline(row[6])}"
    payloads = []
    for i in range(0, len(ids), 1000):
        payloads.append({
            "app_id": app_id,
            "target_channel": "push",
            "include_subscription_ids": ids[i:i + 1000],
            "headings": {"en": title, "it": title},
            "contents": {"en": body, "it": body},
            "url": row[1],
            "collapse_id": app.push_slug(row[1])[-60:] or "interpello",
        })
    return payloads


def fmt_deadline(iso):
    try:
        if " " in iso:
            d = datetime.strptime(iso, "%Y-%m-%d %H:%M")
            return d.strftime("%d/%m ore %H:%M")
        return datetime.strptime(iso, "%Y-%m-%d").strftime("%d/%m")
    except ValueError:
        return str(iso)


def post(payload, key):
    req = urllib.request.Request(API, data=json.dumps(payload).encode("utf-8"), method="POST", headers={
        "Content-Type": "application/json; charset=utf-8", "Authorization": f"Key {key}", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8") or "{}")


def notify_new(app, rows, tried):
    """Invia le notifiche per gli avvisi nuovi e segna in `tried` quelli già trattati. Restituisce quante ne ha inviate."""
    key = os.environ.get("ONESIGNAL_API_KEY", "").strip()
    app_id = os.environ.get("ONESIGNAL_APP_ID", "").strip() or app.PUSH_APP_ID
    dry = os.environ.get("PUSH_DRY_RUN") == "1"
    if not key and not dry:
        print("Notifiche push: nessuna chiave (ONESIGNAL_API_KEY), salto.", flush=True)
        return 0
    baseline = not any(t.endswith(MARK) for t in tried)
    if baseline:
        for r in rows:
            tried.add(r[1] + MARK)
        print(f"Notifiche push: primo giro, segnati {len(rows)} avvisi senza inviare nulla.", flush=True)
        return 0
    today = date.today()
    since = (today - timedelta(days=RECENT_DAYS)).isoformat()
    todo = [r for r in rows if r[1] + MARK not in tried]
    players = None                                   # si legge una volta sola, e solo se c'è qualcosa da inviare
    sent = 0
    for r in sorted(todo, key=lambda x: x[5] or "", reverse=True):
        if sent >= MAX_PER_RUN:
            break
        recent = (r[5] or "") >= since
        expired = bool(r[6]) and r[6][:10] < today.isoformat()
        if not recent or expired:
            tried.add(r[1] + MARK)                  # vecchio o già scaduto: non si avvisa
            continue
        if players is None:
            players = PLAYERS_FOR_TEST if dry and PLAYERS_FOR_TEST is not None else list_players(key, app_id)
            if players is None:
                print("Notifiche push: elenco telefoni non disponibile, si riprova al giro dopo.", flush=True)
                break
        ids = recipients(app, r, players)
        payloads = build_payloads(app, r, app_id, ids) if ids else []
        if dry:
            print(f"Notifiche push (prova): {r[0][:70]!r} -> {len(ids)} telefoni", flush=True)
            tried.add(r[1] + MARK)
            sent += 1 if ids else 0
            continue
        ok = True
        for p in payloads:
            try:
                post(p, key)
            except urllib.error.HTTPError as ex:
                detail = ex.read().decode("utf-8", "replace")[:200]
                print(f"Notifiche push: errore HTTP {ex.code} {detail}", flush=True)
                if ex.code in (400, 404, 409, 422):      # es. nessun iscritto con quei tag: l'avviso è comunque trattato
                    continue
                ok = False                                # chiave errata o servizio giù: si riprova al giro dopo
                break
            except Exception as ex:                  # rete: si riprova al giro dopo
                print(f"Notifiche push: errore {type(ex).__name__}", flush=True)
                ok = False
                break
        if ok:
            tried.add(r[1] + MARK)
            sent += 1 if ids else 0
        else:
            break                                    # non insistere se l'invio non funziona
    print(f"Notifiche push: inviate per {sent} avvisi.", flush=True)
    return sent

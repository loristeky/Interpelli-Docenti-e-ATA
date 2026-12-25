#!/usr/bin/env python3
"""Manda una notifica di prova a tutti i telefoni iscritti (solo per verificare che le notifiche arrivino).

Variabili: ONESIGNAL_API_KEY (segreto di GitHub), PROVA_TITOLO, PROVA_TESTO.
"""
import json
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP_ID = "25c7dcc9-f110-43d4-8c35-d9df9100b631"       # identificativo pubblico dell'app su OneSignal
API = "https://api.onesignal.com/notifications"


def prova_mirata(key, classe, ufficio):
    """Stesso percorso dell'invio vero: avviso finto con quella classe e quell'ufficio, filtri sui tag del telefono."""
    import push_onesignal
    from importlib import util
    from pathlib import Path
    from unittest.mock import MagicMock
    import tempfile
    os.environ.setdefault("FLET_APP_STORAGE_DATA", tempfile.mkdtemp())
    sys.modules.setdefault("flet", MagicMock())
    spec = util.spec_from_file_location("interpelli_app", Path(__file__).resolve().parent.parent / "main.py")
    app = util.module_from_spec(spec)
    spec.loader.exec_module(app)
    riga = ["Interpello di prova", "https://www.mim.gov.it/", "", ufficio, "DOCENTI", "", None, classe, "", "", ""]
    esiti = 0
    for p in push_onesignal.build_payloads(app, riga, APP_ID):
        p["headings"] = p["contents"] = {"en": "PROVA mirata", "it": "PROVA mirata"}
        p["contents"] = {"en": f"Avviso finto per {classe} - {ufficio}", "it": f"Avviso finto per {classe} - {ufficio}"}
        p["collapse_id"] = "prova-mirata"
        filtri = ", ".join(f["key"] for f in p["filters"])
        try:
            r = push_onesignal.post(p, key)
            print(f"Filtri [{filtri}] -> {json.dumps(r)[:200]}")
            esiti += 1 if r.get("id") else 0
        except urllib.error.HTTPError as ex:
            print(f"Filtri [{filtri}] -> HTTP {ex.code} {ex.read().decode('utf-8', 'replace')[:200]}")
    print("Invii accettati con destinatari:", esiti)
    return 0 if esiti else 1


def main():
    key = os.environ.get("ONESIGNAL_API_KEY", "").strip()
    if not key:
        print("Manca il segreto ONESIGNAL_API_KEY su GitHub (Settings > Secrets and variables > Actions).")
        return 1
    if os.environ.get("PROVA_CLASSE"):
        return prova_mirata(key, os.environ["PROVA_CLASSE"].strip(), os.environ.get("PROVA_UFFICIO") or "USP Piacenza")
    titolo = os.environ.get("PROVA_TITOLO") or "Prova notifica"
    testo = os.environ.get("PROVA_TESTO") or "Se leggi questo messaggio, le notifiche di Interpelli Scuola funzionano."
    ultimo = ""
    for segmento in ("Total Subscriptions", "Subscribed Users", "All"):
        body = {"app_id": APP_ID, "target_channel": "push", "included_segments": [segmento],
                "headings": {"en": titolo, "it": titolo}, "contents": {"en": testo, "it": testo}}
        req = urllib.request.Request(API, data=json.dumps(body).encode(), method="POST", headers={
            "Content-Type": "application/json; charset=utf-8", "Authorization": f"Key {key}", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                risposta = json.loads(r.read().decode() or "{}")
        except urllib.error.HTTPError as ex:
            ultimo = f"HTTP {ex.code}: {ex.read().decode('utf-8', 'replace')[:300]}"
            if ex.code in (401, 403):
                print("Chiave non accettata da OneSignal: " + ultimo)
                return 1
            continue
        print(f"Segmento «{segmento}»: risposta {json.dumps(risposta)[:300]}")
        if risposta.get("id"):
            print("Notifica inviata. Controlla il telefono (anche con app chiusa).")
            return 0
        ultimo = json.dumps(risposta)[:300]
    print("Nessun telefono iscritto raggiunto. Dettaglio: " + ultimo)
    print("Apri l'app, attiva le notifiche da «Notifiche» e riprova.")
    return 1


if __name__ == "__main__":
    sys.exit(main())

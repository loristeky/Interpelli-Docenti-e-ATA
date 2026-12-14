#!/usr/bin/env python3
"""Rapporto di qualità sull'elenco pubblicato (interpelli.json) e sui dati GPS.

Uso:  python tools/controllo_qualita.py [percorso/interpelli.json] [percorso/gps_data.json]
Senza argomenti scarica l'elenco dal ramo «dati». Scrive il rapporto in Markdown (anche nel riepilogo del giro su
GitHub) e termina con errore solo per i problemi gravi: JSON illeggibile, elenco quasi vuoto, date impossibili.
"""
import json
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

URL = "https://raw.githubusercontent.com/loristeky/Interpelli-Docenti-e-ATA/dati/interpelli.json"
ROOT = Path(__file__).resolve().parents[1]
GENERICO = re.compile(r"^\s*(vai\s+all\W{0,2}\s*interpello|leggi\s+(tutto|di\s+più|ancora)|scarica|clicca\s+qui|dettagli|visualizza|apri)\b\W*$", re.I)


def carica(percorso):
    if percorso:
        return json.loads(Path(percorso).read_text(encoding="utf-8"))
    req = Request(URL, headers={"User-Agent": "InterpelliScuola-controllo/1.0"})
    with urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def iso(s):
    try:
        return date.fromisoformat((s or "")[:10])
    except ValueError:
        return None


def main():
    elenco = carica(sys.argv[1] if len(sys.argv) > 1 else None)
    righe = elenco.get("righe", [])
    oggi = date.today()
    gravi, avvisi, info = [], [], []

    if len(righe) < 1000:
        gravi.append(f"Elenco quasi vuoto: {len(righe)} avvisi")
    imposs, futuri, generici, senza_cdc, senza_scad, senza_pub, dsga = [], [], [], 0, 0, 0, []
    for r in righe:
        titolo, url, reg, fonte, target, pub, scad, cdc = r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7]
        p, s = iso(pub), iso(scad)
        if p and s and (p - s).days > 365:
            imposs.append((fonte, titolo[:60], pub, scad))
        if p and p > oggi + timedelta(days=1):
            futuri.append((fonte, titolo[:60], pub))
        if GENERICO.match(titolo or ""):
            generici.append(fonte)
        if target == "DOCENTI" and not cdc:
            senza_cdc += 1
        if not scad:
            senza_scad += 1
        if not pub:
            senza_pub += 1
        if re.search(r"\bD\.?\s?S\.?\s?G\.?\s?A\b", titolo or "", re.I) and target != "ATA":
            dsga.append((fonte, titolo[:60]))

    if imposs:
        gravi.append(f"{len(imposs)} avvisi con scadenza più di un anno prima della pubblicazione (es. {imposs[0]})")
    if futuri:
        gravi.append(f"{len(futuri)} avvisi con data di pubblicazione nel futuro (es. {futuri[0]})")
    if dsga:
        avvisi.append(f"{len(dsga)} avvisi D.S.G.A. non classificati come ATA (es. {dsga[0]})")
    n = len(righe)
    if generici:
        avvisi.append(f"{len(generici)} titoli generici («Vai all'interpello»), soprattutto: " +
                      ", ".join(f"{k} ({v})" for k, v in __import__('collections').Counter(generici).most_common(4)))
    avvisi.append(f"{senza_scad} avvisi su {n} senza scadenza ({100 * senza_scad // max(n, 1)}%)")
    avvisi.append(f"{senza_pub} avvisi senza data di pubblicazione")
    avvisi.append(f"{senza_cdc} avvisi per docenti senza classe di concorso")
    aperti = sum(1 for r in righe if iso(r[6]) and iso(r[6]) >= oggi)
    info.append(f"Aggiornato: {elenco.get('aggiornato')} · {n} avvisi · {aperti} ancora aperti")

    gps = ROOT / "assets" / "gps_data.json"
    if gps.exists():
        g = json.loads(gps.read_text(encoding="utf-8"))
        prov = g.get("province", {})
        info.append(f"GPS: {len(prov)} province con dati")
        if len(prov) < 85:
            gravi.append(f"Dati GPS: solo {len(prov)} province (erano 97): qualcosa si è rotto")

    out = ["# Rapporto di qualità", ""] + [f"- {x}" for x in info]
    out += ["", "## Problemi gravi"] + ([f"- ❌ {x}" for x in gravi] or ["- nessuno ✅"])
    out += ["", "## Da tenere d'occhio"] + [f"- {x}" for x in avvisi]
    testo = "\n".join(out)
    print(testo)
    riepilogo = os.environ.get("GITHUB_STEP_SUMMARY")
    if riepilogo:
        Path(riepilogo).write_text(testo + "\n", encoding="utf-8")
    sys.exit(1 if gravi else 0)


if __name__ == "__main__":
    main()

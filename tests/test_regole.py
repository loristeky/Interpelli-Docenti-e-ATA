"""Prove delle regole dell'app (date, scadenze, classi di concorso). Si lanciano con:  python tests/test_regole.py

Ogni caso viene da un errore segnalato davvero: se una modifica lo rompe di nuovo, la prova fallisce.
Non serve Flet: viene sostituito da un finto modulo.
"""
import importlib.util
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import MagicMock

sys.modules.setdefault("flet", MagicMock())
spec = importlib.util.spec_from_file_location("app", Path(__file__).resolve().parents[1] / "main.py")
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)

T = date.today()
falliti, totale = [], 0


def verifica(nome, ottenuto, atteso):
    global totale
    totale += 1
    if ottenuto != atteso:
        falliti.append(f"{nome}: ottenuto {ottenuto!r}, atteso {atteso!r}")


def dl(testo, pub):
    return app.find_deadline(testo, pub)[0]


# --- classi di concorso -------------------------------------------------------------------------------------------
verifica("AS2D (lingue straniere)", app.detect_cdc("Interpello classe di concorso AS2D"), "AS2D")
verifica("AK 55 con spazio", app.detect_cdc("classe AK 55 (Sassofono)"), "AK55")
verifica("A22 -> A022", app.detect_cdc("classi A22 – A26"), "A022, A026")
verifica("trattino basso", app.detect_cdc("avviso_interpello_primaria_EEEE e ADEE 10 dicembre 2026_cuveglio"), "EEEE, ADEE")
verifica("AL non è una classe", app.detect_cdc("supplenza FINO AL 08/06/2027 classe AS48"), "AS48")
verifica("posto comune primaria", app.detect_cdc("posto comune scuola primaria"), "EEEE")
verifica("sostegno primaria", app.detect_cdc("sostegno scuola primaria"), "ADEE")
verifica("Montessori", app.detect_cdc("AAHN montessori"), "AAHN")
verifica("area tecnica ATA", app.detect_cdc("AR26 odontotecnica"), "")
verifica("DSGA solo ATA", app.detect_target("Interpello D.S.G.A.", ""), "ATA")
verifica("DSGA anche se il testo dice docenti", app.detect_target("DSGA docenti", "DOCENTI"), "ATA")
verifica("titolo generico", bool(app.GENERIC_TITLE_RE.match("Vai all’interpello ›")), True)
verifica("titolo vero non generico", bool(app.GENERIC_TITLE_RE.match("Interpello IC Rossi A041")), False)

# --- scadenze nel testo --------------------------------------------------------------------------------------------
verifica("scadenza con ora", dl("entro le ore 08.00 del giorno 10/12/2026", "2026-12-09"), "2026-12-10 08:00")
verifica("scadenza semplice", dl("domande entro il 15/11/2026", "2026-11-10"), "2026-11-15")
verifica("senza anno", dl("entro il 5 dicembre", "2026-12-01"), "2026-12-05")
verifica("fine contratto non è scadenza", dl("scadenza contratto 30/06/2027", "2026-12-01"), None)
verifica("fino al non è scadenza", dl("incarico fino al 08/06/2027", "2026-12-14"), None)
verifica("avviso del 2024 estraneo", dl("entro il 20 maggio 2024 ore 12:00", "2026-12-02"), None)
verifica("scadenza esplicita su avviso riproposto", dl("scadenza 27/03/2026 ore 12:00", "2026-12-14"), "2026-03-27 12:00")
# relative (pubblicazione giovedì 10/12/2026)
verifica("giorno successivo", dl("entro il giorno successivo alla pubblicazione del presente avviso", "2026-12-10"), "2026-12-11")
verifica("entro N giorni", dl("inviare la disponibilità entro 3 giorni dalla pubblicazione", "2026-12-10"), "2026-12-13")
verifica("entro lunedì", dl("entro le ore 10:30 di lunedì", "2026-12-10"), "2026-12-14 10:30")
verifica("senza pubblicazione niente relative", dl("entro il giorno successivo alla pubblicazione", None), None)

# --- date di pubblicazione ------------------------------------------------------------------------------------------
fut = (T + timedelta(days=200)).isoformat()
verifica("data futura -> data nell'indirizzo", app.sane_published(fut, "https://x.it/2026/11/25/a/", ""), "2026-11-25")
verifica("data futura -> giorno prima della scadenza",
         app.sane_published(fut, "https://x.it/a", (T - timedelta(days=3)).isoformat()), (T - timedelta(days=4)).isoformat())
verifica("pubblicazione dopo la scadenza (avviso riproposto)", app.sane_published("2026-12-14", "u", "2026-03-27 12:00"), "2026-03-26")
verifica("scadenza di anni fa non tocca la pubblicazione", app.sane_published("2026-12-14", "u", "2024-05-20"), "2026-12-14")
verifica("scadenza futura non tocca la pubblicazione", app.sane_published("2026-12-14", "u", "2026-12-15"), "2026-12-14")

# --- Trento ---------------------------------------------------------------------------------------------------------
verifica("Trento: scadenza = inizio incarico", app.trento_assumed_deadline("2026-12-01", "Scuola · 2026-12-07 - 2026-12-09"), "2026-12-07")

# --- GPS: riserva del 15% (cumulativa) --------------------------------------------------------------------------------
q1 = app.gps_quotas({"1": 10, "2": 10, "3": 10}, 15)
verifica("riserva 15%: non supera il totale", sum(q1.values()) <= round(30 * 0.15) + 1, True)

# --- database locale dell'app ---------------------------------------------------------------------------------------
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE interpelli (id INTEGER PRIMARY KEY, title TEXT, url TEXT UNIQUE, region TEXT, source TEXT, "
             "target TEXT, published TEXT, deadline TEXT, cdc TEXT, post_type TEXT, doc_url TEXT, email TEXT)")
# riga salvata dall'app con scadenza sbagliata (24/09) e pubblicazione di oggi
conn.execute(app.INSERT_SQL, ("A028", "u1", "Lombardia", "USP Cremona", "DOCENTI", "2026-12-14", "2026-09-24", "A028", "", "", ""))
# il server manda pubblicazione 10/12 e nessuna scadenza: la scadenza locale impossibile deve sparire
conn.execute(app.INSERT_SQL, ("A028", "u1", "Lombardia", "USP Cremona", "DOCENTI", "2026-12-10", None, "A028", "", "", ""))
verifica("scadenza locale impossibile tolta", conn.execute("SELECT deadline FROM interpelli WHERE url='u1'").fetchone()[0], None)
# scadenza locale valida (dopo la pubblicazione) conservata se il server non ne manda
conn.execute(app.INSERT_SQL, ("B", "u2", "Lombardia", "USP X", "DOCENTI", "2026-12-10", "2026-12-12 10:00", "A041", "", "", ""))
conn.execute(app.INSERT_SQL, ("B", "u2", "Lombardia", "USP X", "DOCENTI", "2026-12-10", None, "A041", "", "", ""))
verifica("scadenza locale valida conservata", conn.execute("SELECT deadline FROM interpelli WHERE url='u2'").fetchone()[0], "2026-12-12 10:00")
# senza data di pubblicazione dal server non si toglie nulla
conn.execute(app.INSERT_SQL, ("C", "u3", "Lombardia", "USP Y", "DOCENTI", "", "2026-12-12", "A041", "", "", ""))
conn.execute(app.INSERT_SQL, ("C", "u3", "Lombardia", "USP Y", "DOCENTI", "", None, "A041", "", "", ""))
verifica("senza pubblicazione la scadenza resta", conn.execute("SELECT deadline FROM interpelli WHERE url='u3'").fetchone()[0], "2026-12-12")
# riparazione delle righe già salvate
conn.execute("INSERT INTO interpelli (title,url,published,deadline) VALUES ('D','u4','2026-12-14','2026-03-27 12:00')")
conn.execute("INSERT INTO interpelli (title,url,published,deadline) VALUES ('E','u5','2026-12-14','2024-05-20 12:00')")
verifica("righe riparate", app.fix_impossible_dates(conn), 2)
verifica("pubblicazione riportata prima della scadenza", conn.execute("SELECT published FROM interpelli WHERE url='u4'").fetchone()[0], "2026-03-26")
verifica("scadenza del 2024 tolta", conn.execute("SELECT deadline FROM interpelli WHERE url='u5'").fetchone()[0], None)

# GPS: con pochi chiamati un riservista (salto enorme di posizione) si riconosce comunque (caso PPPP Foggia II)
foggia = {"n": 4, "min": 16.0, "s": [], "t": [{"b": "2", "s": [[131.0, 19], [131.0, 20], [16.0, 891]]},
                                              {"b": "4", "s": [[84.0, 137], [66.0, 254]]}]}
sg, _, _, _, mn, rilev = app.gps_threshold(foggia, 0.15)
verifica("riservista con pochi chiamati riconosciuto", (sg, rilev), (66.0, True))
fitto = {"n": 4, "min": 60.0, "s": [], "t": [{"b": "1", "s": [[90.0, 10], [80.0, 20], [70.0, 30], [60.0, 40]]}]}
verifica("nessun falso riservista su posizioni regolari", app.gps_threshold(fitto, 0.15)[0], 60.0)

# Axios: tabella con «Periodo validità» (inizio e fine, con l'ora)
_axios_html = ("<table><tr><td>22/12/2026 11:08</td><td>INTERPELLO ADEE posto sostegno alla PRIMARIA 12 ORE FINO AL 30/06/2027</td>"
               "<td>22/12/2026 11:10 23/12/2026 13:00</td></tr></table>")
_vecchio_fetch = app.axios_fetch
app.axios_fetch = lambda u: _axios_html
try:
    _ax = app.axios_details("https://serviziweb.axioscloud.it/Pages/Interpelli/gestioneinterpelli.aspx?cid=x", "interpello")
finally:
    app.axios_fetch = _vecchio_fetch
verifica("Axios: scadenza dalla tabella", (_ax or {}).get("deadline"), "2026-12-23 13:00")
verifica("Axios: pubblicazione dalla tabella", (_ax or {}).get("published"), "2026-12-22")

# risposta vera di Axios (INT_DASHBOARD) di un istituto: pubblicazione 22/12 14:17, validità fino al 30/12 09:00
_vero = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "axios_esempio.html"), encoding="utf-8").read()
_vecchio_ax = app.axios_fetch
app.axios_fetch = lambda u: _vero
try:
    _ax2 = app.axios_details("https://serviziweb.axioscloud.it/Pages/Interpelli/gestioneinterpelli.aspx?cid=x",
                             "Interpello per supplenza su posto di sostegno/12h - scuola primaria")
finally:
    app.axios_fetch = _vecchio_ax
verifica("Axios: risposta reale, scadenza", (_ax2 or {}).get("deadline"), "2026-12-30 09:00")
verifica("Axios: risposta reale, pubblicazione", (_ax2 or {}).get("published"), "2026-12-22")

# sottotitolo «Scadenza: gg/mm/aaaa» sotto il titolo (pagine mim.gov.it che rimandano ad Axios)
_mim = ("<html><body><nav>menu</nav><h1>Interpello per supplenza su posto di sostegno/12h</h1>"
        "<p><em>IC 'VIA PRATI' - DESIO. Scadenza: 30/12/2026</em></p><div>Martedì, 22 dicembre 2026</div>"
        "<a href='https://serviziweb.axioscloud.it/Pages/Interpelli/gestioneinterpelli.aspx?cid=x'>Link alla comunicazione esterna.</a>"
        "<footer>piè di pagina</footer></body></html>")
_pg = app.analyze_page(_mim, "https://www.mim.gov.it/web/monza-brianza/-/interpello-37", "2026-12-22")
verifica("scadenza dal sottotitolo della pagina", _pg.get("deadline"), "2026-12-30")

# pagina reale mim.gov.it: la scadenza è solo nel tag meta description
_mim2 = ('<html><head><title>Interpello</title><meta content="IC &#34;VIA PRATI&#34; - DESIO. Scadenza: 30/12/2026" '
         'lang="it-IT" name="description" /></head><body><main><h1>Interpello per supplenza su posto di sostegno/12h</h1>'
         '<div>Martedì, 22 dicembre 2026</div></main></body></html>')
verifica("scadenza dal meta description", app.analyze_page(_mim2, "https://www.mim.gov.it/web/monza-brianza/-/x-37", "2026-12-22").get("deadline"), "2026-12-30")

# titolo che è un indirizzo web: si prende l'h1 della pagina
verifica("titolo-URL riconosciuto", bool(app.URL_TITLE_RE.match("https://ic1piacenza.edu.it/interpello-su-posto/")), True)
verifica("titolo normale non è URL", bool(app.URL_TITLE_RE.match("Interpello su posto comune")), False)
verifica("titolo dalla pagina", app.title_from_html("<h1>Interpello su posto comune primaria annuale di 11 ore settimanali</h1>"),
         "Interpello su posto comune primaria annuale di 11 ore settimanali")

# notifiche push: tag dell'app e invii del server
verifica("tag: classi e province", app.push_tags(["A028", "adee"], ["Reggio Emilia"]),
         {"c_tutte": "|a028|adee|", "p_tutte": "|reggioemilia|"})
verifica("tag: senza scelte si riceve tutto", app.push_tags([], []), {"c_tutte": "1", "p_tutte": "1"})
verifica("provincia dall'ufficio", app.push_province("USP Piacenza"), "Piacenza")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import push_onesignal as _push
_riga = ["Interpello sostegno primaria", "https://x.it/a", "Emilia-Romagna", "USP Piacenza", "DOCENTI", "2026-12-22",
         "2026-12-30 09:00", "ADEE", "", "", ""]
_gioc = [("n1", {"adee"}, {"piacenza"}), ("n2", {"tutte"}, {"tutte"}), ("n3", {"a028"}, {"piacenza"}),
         ("n4", {"adee"}, {"roma"}), ("n5", {"adee", "a028"}, {"tutte"})]
verifica("destinatari: classe e provincia", _push.recipients(app, _riga, _gioc), ["n1", "n2", "n5"])
verifica("tag nuovi letti", _push.phone_prefs({"c_tutte": "|a028|adee|", "p_tutte": "|piacenza|"}), ({"a028", "adee"}, {"piacenza"}))
verifica("tag «1» = tutte", _push.phone_prefs({"c_tutte": "1", "p_tutte": "1"}), ({"tutte"}, {"tutte"}))
verifica("tag vecchi (1.1.3)", _push.phone_prefs({"c_adee": "1", "p_piacenza": "1"}), ({"adee"}, {"piacenza"}))
verifica("tag vuoti", _push.phone_prefs({}), (set(), set()))
_pl = _push.build_payloads(app, _riga, "APP", ["n1", "n2"])
verifica("invii: un solo invio", len(_pl), 1)
verifica("invii: destinatari", _pl[0]["include_subscription_ids"], ["n1", "n2"])
verifica("invii: oltre 1000 si divide", len(_push.build_payloads(app, _riga, "APP", [str(i) for i in range(2500)])), 3)
verifica("invii: testo con scadenza", "Scadenza: 30/12 ore 09:00" in _pl[0]["contents"]["it"], True)
_push.PLAYERS_FOR_TEST = _gioc
_visti = {"https://x.it/a"}
os.environ["PUSH_DRY_RUN"] = "1"
verifica("primo giro: niente invii, solo segni", _push.notify_new(app, [_riga], _visti), 0)
verifica("primo giro: avviso segnato", "https://x.it/a|push" in _visti, True)
_nuova = list(_riga); _nuova[1] = "https://x.it/b"; _nuova[5] = date.today().isoformat(); _nuova[6] = None
verifica("giro successivo: un invio per l'avviso nuovo", _push.notify_new(app, [_riga, _nuova], _visti), 1)
verifica("avviso nuovo segnato", "https://x.it/b|push" in _visti, True)
del os.environ["PUSH_DRY_RUN"]
_push.PLAYERS_FOR_TEST = None


# Nuvola: link dell'elenco della scuola (senza codice dell'avviso) -> si sceglie l'avviso dal titolo
_orig_fetch = app.fetch_url
app.fetch_url = lambda u, *a, **k: json.dumps([
    {"nome": "Reclutamento personale docente ADEE - Insegnante posto sostegno scuola primaria", "classeDiConcorso": "ADEE",
     "dataOraInizioPresentazioneCandidature": "2026-12-23T10:00:00", "dataOraScadenzaPresentazioneCandidature": "2027-01-04T10:00:00"},
    {"nome": "Interpello matematica scuola secondaria", "classeDiConcorso": "A028",
     "dataOraScadenzaPresentazioneCandidature": "2026-12-30T12:00:00"}])
_nv = app.nuvola_details("https://nuvola.madisoft.it/interpelli/COIC82100L/docenti", "Interpello- I.C. TURATE ADEE posto sostegno primaria")
verifica("Nuvola elenco: scadenza dell'avviso giusto", (_nv or {}).get("deadline"), "2027-01-04 10:00")
_calls = []
def _fake(u, *a, **k):
    _calls.append(u)
    if u.endswith("/interpelli-docente"):
        return json.dumps({"results": [{"id": "7A26F07B-7989-47A1-8C46-000000000000", "nome": "Reclutamento ADEE",
                                       "classeDiConcorso": "ADOJ", "dataOraScadenzaPresentazioneCandidature": "2027-01-04T10:00:00"}]})
    raise OSError("HTTP 404")
app.fetch_url = _fake
_nv2 = app.nuvola_details("https://nuvola.madisoft.it/interpelli/COIC82100L/docenti/7a26f07b-7989-47a1-8c46-000000000000/candidatura", "x")
verifica("Nuvola: avviso trovato nell'elenco dal codice", (_nv2 or {}).get("deadline"), "2027-01-04 10:00")
app.fetch_url = _orig_fetch


# Pagina di controllo anti-robot: non è l'avviso, il suo titolo non va usato
_muro = "<html><head><title>One moment, please...</title></head><body><p>Please wait while your request is being verified...</p></body></html>"
verifica("anti-robot: riconosciuta", app.is_bot_wall(_muro), True)
verifica("anti-robot: titolo non usato", app.title_from_html(_muro), "")
verifica("anti-robot: titolo dall'indirizzo", app.slug_title("https://x.it/interpello-n-4-posto-comune/"), "Interpello n 4 posto comune")


# recheck_deadlines: data di pubblicazione dopo la scadenza -> si porta alla scadenza
import sqlite3 as _sq
_c = _sq.connect(":memory:")
_c.execute("CREATE TABLE interpelli (url TEXT, doc_url TEXT, published TEXT, email TEXT, deadline TEXT, source TEXT)")
_c.execute("INSERT INTO interpelli VALUES ('https://x.it/a', '', '2026-12-25', '', NULL, 'Z')")
_orig_enrich = app.enrich_from_doc
app.enrich_from_doc = lambda info: dict(info, deadline="2026-09-16")
app.recheck_deadlines(_c, set())
app.enrich_from_doc = _orig_enrich
verifica("pubblicazione dopo la scadenza corretta", _c.execute("SELECT published FROM interpelli").fetchone()[0], "2026-09-16")


verifica("data dall'indirizzo: giorno nel titolo", app.date_from_url("https://x.it/interpello-n-2-adee-del-21-09-2026/"), "2026-09-21")
verifica("data dall'indirizzo: mese di caricamento", app.date_from_url("https://x.it/a/", "https://x.it/wp-content/uploads/2026/09/f.pdf"), "2026-09-01")
verifica("data dall'indirizzo: nessun indizio", app.date_from_url("https://x.it/interpello-posto-comune/"), "")

# Durata dell'incarico
verifica("durata: Nuvola", app.extract_duration("Durata: 24 ore 0 minuti dal 07/01/2027 al 30/06/2027 Presentazione candidature: dal 23/12/2026 al 04/01/2027"), ("2027-01-07", "2027-06-30", 24))
verifica("durata: solo candidature ignorate", app.extract_duration("Presentare la domanda dal 23/12/2026 al 04/01/2027.")[:2], ("", ""))
verifica("durata: ore e periodo", app.extract_duration("Orario 18 ore dal 09/09/2026 al 30/06/2027."), ("2026-09-09", "2027-06-30", 18))
verifica("durata: nel titolo", app.extract_duration("Interpello (18 ore) 2027-01-07 - 2027-06-08"), ("2027-01-07", "2027-06-08", 18))
verifica("durata: pack", app.pack_duration("2027-01-07", "2027-06-30", 24), "2027-01-07|2027-06-30|24")
verifica("durata: pack vuoto", app.pack_duration("", "", 0), "")
verifica("durata: testo", "24 ore settimanali" in app.fmt_duration("2027-01-07|2027-06-30|24"), True)
verifica("durata: testo vuoto", app.fmt_duration(""), "")

verifica("titolo da file", app.file_title("https://cspace.spaggiari.eu/pub/PCME0013/INTERPELLO%2026-27/Microsoft_Word_-_INTERPELLO_ORE_IN_DEROGA_-job_8141.pdf"), "INTERPELLO ORE IN DEROGA")
verifica("titolo mostrato", app.display_title("https://x.it/a/Interpello_A026.pdf"), "Interpello A026")
verifica("titolo normale invariato", app.display_title("Interpello A026"), "Interpello A026")

_oggi = date.today().isoformat() if "date" in dir() else __import__("datetime").date.today().isoformat()
verifica("data di oggi corretta dal mese dell'allegato", app.refine_published(_oggi, "https://ic7piacenza.edu.it/interpello-n-1/", "https://ic7piacenza.edu.it/wp-content/uploads/2020/09/x.pdf")[:7], "2020-09")
verifica("data vecchia non toccata", app.refine_published("2026-11-03", "https://x.it/a/", "https://x.it/wp-content/uploads/2026/09/x.pdf"), "2026-11-03")
verifica("senza indizi resta oggi", app.refine_published(_oggi, "https://x.it/a/", ""), _oggi)

verifica("indice Genova", app.is_index_page("https://servizi.istruzioneliguria.gov.it/provincia.php?p=GE&amp;as=2026%2F2027", "GE Genova 695 interpelli e comunicati a.s. 2026/2027 ›"), True)
verifica("etichetta Napoli", app.is_index_page("https://www.uat-napoli.it/tag/interpelli-personale-docente/", "Interpelli personale docente"), True)
verifica("avviso vero", app.is_index_page("https://cl-en.usr.sicilia.it/interpello-per-il-conferimento-di-una-supplenza-am56/", "Interpello per il conferimento di una supplenza AM56"), False)

_chiamate = []
_orig = app.os_request
app.os_request = lambda m, u, b=None, timeout=15: (_chiamate.append((m, u, b)) or (200, {"properties": {"tags": {"c_x": "1"}}}))
verifica("tag sul server letti", app.os_get_tags("abc"), {"c_x": "1"})
app.os_request = _orig

# pagine mim.gov.it: sottotitolo «Si pubblica l'interpello dell'IC di Nave, 1 posto sostegno, scuola primaria, 12 h»
_mim = "<html><body><main><h1>Avviso di interpello per conferimento di una supplenza fuori graduatoria</h1><p><i>Si pubblica l\u2019interpello dell\u2019IC di Nave, 1 posto sostegno, scuola primaria, 12 h</i></p><p>Link al sito dell\u2019IC di Nave</p></main></body></html>"
verifica("sottotitolo mim.gov.it", app.analyze_page(_mim, "https://www.mim.gov.it/x")["lead"], "IC di Nave, 1 posto sostegno, scuola primaria, 12 h")
_mim2 = "<html><body><div class='t'><h1>Avviso di interpello</h1><p>Si pubblica l\u2019interpello dell\u2019IC di Nave, 1 posto sostegno, scuola primaria, 12 h</p></div><div class='corpo'><p>Link al sito dell\u2019IC di Nave</p><p>Categorie: Interpelli</p></div></body></html>"
verifica("sottotitolo fuori dal corpo", app.find_lead(_mim2, "Link al sito dell\u2019IC di Nave Categorie: Interpelli"), "IC di Nave, 1 posto sostegno, scuola primaria, 12 h")
_mim3 = '<html><head><meta content="Si pubblica l\u2019interpello dell\u2019IC di Nave, 1 posto sostegno, scuola primaria, 12 h" lang="it-IT" name="description" /></head><body><h1>Avviso</h1></body></html>'
verifica("sottotitolo nella meta description (content prima di name)", app.find_lead(_mim3, ""), "IC di Nave, 1 posto sostegno, scuola primaria, 12 h")
_sp = '<a href="https://web.spaggiari.eu/sdg/app/default/view_documento.php?a=akVIEW_FROM_ID&id_documento=123&sede_codice=VAIS0001">Interpello</a><a href="https://web.spaggiari.eu/sdg2/Interpelli/FIME0066">Elenco</a>'
verifica("allegato Spaggiari (senza estensione)", app.extract_doc_urls(_sp, "https://www.mim.gov.it/x"),
         ["https://web.spaggiari.eu/sdg/app/default/view_documento.php?a=akVIEW_FROM_ID&id_documento=123&sede_codice=VAIS0001"])
verifica("classe dal sottotitolo con virgole", app.detect_cdc("Avviso – IC di Nave, 1 posto sostegno, scuola primaria, 12 h", ""), "ADEE")

_h = '<a href="https://rn.istruzioneer.gov.it/2026/12/16/x/?download=5821">timbro_INTERPELLO A027</a> <a href="/2026/12/16/y/?utm=1">altro</a>'
verifica("allegato ?download=", app.extract_doc_urls(_h, "https://rn.istruzioneer.gov.it/2026/12/16/x/"), ["https://rn.istruzioneer.gov.it/2026/12/16/x/?download=5821"])
_pg = "<html><body><nav>menu</nav><article><h1>Interpello</h1><p>Testo.</p></article><div>Documenti</div><div><b>Pubblicato:</b> 21.09.2026 - <b>Revisione:</b> 21.09.2026</div></body></html>"
verifica("data «Pubblicato:» fuori dall'articolo", app.analyze_page(_pg, "https://ic5piacenza.edu.it/x/")["published"], "2026-09-21")

_sv = '<main><h1>Interpelli</h1></main><div><a class="btn" href="https://serviziweb.axioscloud.it/Pages/Interpelli/Interpelli.aspx?C=COIC844009">Compila</a><a href="/altro">x</a></div>'
verifica("bottone Compila verso Axios", app.analyze_page(_sv, "https://iccernobbio.edu.it/servizio/interpelli/")["platform_links"],
         ["https://serviziweb.axioscloud.it/Pages/Interpelli/Interpelli.aspx?C=COIC844009"])

# GPS 2026/28: l'abilitazione degli ITP vale come quella dei teorici (24 punti di base)
verifica("abilitazione 10/10", app.gps_points_abil(10), 36.0)
verifica("abilitazione ITP uguale", app.gps_points_abil(10, True), 36.0)

print(f"{totale - len(falliti)}/{totale} prove superate")
for f in falliti:
    print("FALLITA:", f)
sys.exit(1 if falliti else 0)

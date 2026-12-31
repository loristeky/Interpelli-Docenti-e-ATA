"""Genera il sito statico in docs/ (GitHub Pages): presentazione, guida, informativa privacy, sitemap.
Uso: python tools/build_sito.py   (rigenera soprattutto la pagina privacy da privacy-policy.md)"""
import ast
import html
import json
import os
import re

import markdown
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
BASE = "https://loristeky.github.io/Interpelli-Docenti-e-ATA"
PLAY = "https://play.google.com/store/apps/details?id=it.interpelliscuola.interpelli_scuola"
ISSUES = "https://github.com/loristeky/Interpelli-Docenti-e-ATA/issues"

CSS = """
:root{--bg:#f7f8fc;--card:#fff;--ink:#1b2033;--mut:#5b6379;--brand:#2446b8;--brand2:#3b82f6;--line:#e3e6f0}
@media (prefers-color-scheme:dark){:root{--bg:#0f1220;--card:#181c30;--ink:#eef0f8;--mut:#a4abc2;--brand:#7da2ff;--brand2:#5b8def;--line:#2a2f4a}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:var(--brand)}
.wrap{max-width:860px;margin:0 auto;padding:0 16px}
header.top{background:linear-gradient(135deg,#1c33a0,#3b82f6);color:#fff}
header.top .wrap{display:flex;align-items:center;gap:12px;padding-top:14px;padding-bottom:14px;flex-wrap:wrap}
header.top a{color:#fff;text-decoration:none}
header.top .brand{display:flex;align-items:center;gap:10px;font-weight:700;font-size:18px;margin-right:auto}
header.top .brand img{width:34px;height:34px;border-radius:8px}
header.top nav a{margin-left:14px;font-size:15px;opacity:.92}
.hero{background:linear-gradient(135deg,#1c33a0,#3b82f6);color:#fff;padding:36px 0 52px}
.hero h1{margin:0 0 10px;font-size:clamp(28px,6vw,42px);line-height:1.15}
.hero p{margin:0 0 22px;max-width:620px;font-size:18px;opacity:.95}
.btn{display:inline-block;background:#fff;color:#1c33a0;font-weight:700;padding:12px 20px;border-radius:12px;text-decoration:none}
.btn.alt{background:transparent;color:#fff;border:2px solid #ffffff99;margin:8px 0 0 8px}
main{padding:28px 0 40px}
section{margin:0 0 30px}
h2{font-size:24px;margin:0 0 12px}h3{font-size:18px;margin:18px 0 6px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px}
.card h3{margin-top:0}
.mut{color:var(--mut)}
.note{background:var(--card);border-left:4px solid var(--brand2);padding:10px 14px;border-radius:8px}
footer{border-top:1px solid var(--line);padding:22px 0 34px;color:var(--mut);font-size:14px}
footer a{color:var(--mut)}
table{border-collapse:collapse;width:100%;font-size:15px}th,td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
.doc h1{font-size:30px}.doc{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:6px 20px 14px}
ol.steps{padding-left:20px}ol.steps li{margin:0 0 10px}
"""


SITE_DATE = "2026-12-31"        # data di ultimo aggiornamento del sito (sitemap): da cambiare quando cambiano i contenuti
LD = ('<script type="application/ld+json">\n' + json.dumps({
    "@context": "https://schema.org", "@type": "MobileApplication", "name": "Interpelli Scuola Docenti ATA",
    "alternateName": ["Interpelli Scuola", "Interpelli Docenti e ATA"], "applicationCategory": "EducationalApplication",
    "operatingSystem": "Android, Windows", "inLanguage": "it",
    "description": "App gratuita per cercare gli interpelli e le supplenze di docenti e personale ATA pubblicati dagli "
                   "Uffici Scolastici e dalle scuole di tutta Italia, con scadenze, filtri per classe di concorso, "
                   "stime GPS e calcolo del punteggio.",
    "url": BASE + "/", "image": BASE + "/logo.png", "downloadUrl": PLAY, "installUrl": PLAY,
    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}, "isAccessibleForFree": True,
}, ensure_ascii=False) + '\n</script>\n')


def page(path, title, desc, body, hero=""):
    canon = f"{BASE}/{path}" if path != "index.html" else f"{BASE}/"
    out = f"""<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="google-site-verification" content="A-p245tVntIHGmj1fwR3boPyfvlcvYAc0O7BOuUhUU8">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{canon}">
<link rel="icon" href="icon.png">
<meta property="og:type" content="website">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{BASE}/logo.png">
<meta name="theme-color" content="#2446b8">
<link rel="stylesheet" href="stile.css">
{LD if path == "index.html" else ""}</head>
<body>
<header class="top"><div class="wrap">
<a class="brand" href="index.html"><img src="icon.png" alt="" width="34" height="34">Interpelli Scuola Docenti ATA</a>
<nav><a href="guida.html">Guida</a><a href="privacy.html">Privacy</a><a href="{PLAY}">Google Play</a></nav>
</div></header>
{hero}
<main><div class="wrap">
{body}
</div></main>
<footer><div class="wrap">
<p>Interpelli Scuola è un'app indipendente e non governativa: non è collegata al Ministero dell'Istruzione e del Merito né agli Uffici Scolastici. Fanno sempre fede gli avvisi originali.</p>
<p><a href="privacy.html">Informativa sulla privacy</a> · <a href="{ISSUES}">Segnalazioni</a> · <a href="{PLAY}">Scarica su Google Play</a></p>
</div></footer>
</body></html>
"""
    with open(os.path.join(DOCS, path), "w", encoding="utf-8") as f:
        f.write(out)


def index():
    hero = f"""<div class="hero"><div class="wrap">
<h1>Tutti gli interpelli per le supplenze, in un'unica app</h1>
<p>Docenti e ATA: cerca gli avvisi degli Uffici Scolastici di tutta Italia, filtra per classe di concorso e controlla le scadenze. Gratis, senza account e senza pubblicità.</p>
<a class="btn" href="{PLAY}">Scarica su Google Play</a><a class="btn alt" href="guida.html">Come funziona</a>
</div></div>"""
    body = """
<section>
<h2>Cosa fa Interpelli Scuola Docenti ATA</h2>
<div class="grid">
<div class="card"><h3>Un solo elenco</h3><p>Raccoglie gli interpelli pubblicati dagli Uffici Scolastici e dalle scuole di tutta Italia e li aggiorna più volte al giorno.</p></div>
<div class="card"><h3>Filtro «Per me»</h3><p>Scegli le tue classi di concorso e vedi solo gli avvisi che ti interessano, per regione e provincia.</p></div>
<div class="card"><h3>Scadenze con l'orario</h3><p>La scadenza è letta dall'avviso, dagli allegati e dalle piattaforme delle scuole, con l'ora quando c'è. Una nota segnala le date stimate.</p></div>
<div class="card"><h3>Dove fare le GPS</h3><p>Confronta il tuo punteggio con l'ultimo nominato di ogni provincia, tenendo conto della riserva del 15%.</p></div>
<div class="card"><h3>Candidati in un tocco</h3><p>Prepara l'email per la scuola con il tuo nome, il telefono e, se vuoi, documento d'identità e curriculum già allegati.</p></div>
<div class="card"><h3>Privata per scelta</h3><p>Non ci sono account: classi, punteggio e documenti restano sul tuo telefono.</p></div>
</div>
</section>
<section>
<h2>Per chi è</h2>
<p>Per chi cerca supplenze nella scuola: docenti di ogni ordine e grado, personale di sostegno e personale ATA (collaboratori scolastici, assistenti amministrativi e tecnici). Se cerchi un <strong>interpello per supplenza</strong> o ti chiedi <strong>dove conviene fare le GPS</strong>, l'app ti mostra gli avvisi aperti e le province dove si sono chiamati più candidati.</p>
</section>
<section>
<h2>Interpelli per regione</h2>
<p>__REGIONI__</p>
</section>
<section class="note">
<p><strong>App indipendente.</strong> Interpelli Scuola non è un servizio ufficiale: legge pagine pubbliche e rimanda sempre all'avviso originale. Prima di candidarti controlla la scadenza sulla fonte.</p>
</section>
"""
    body = body.replace("__REGIONI__", " · ".join(f'<a href="{slug_regione(r)}">{html.escape(r)}</a>' for r in fonti_regioni()))
    page("index.html", "Interpelli Scuola Docenti ATA – interpelli e supplenze",
         "App gratuita per cercare gli interpelli delle supplenze di docenti e ATA in tutta Italia, con scadenze, filtri per classe di concorso e GPS.",
         body, hero)


def guida():
    body = f"""
<section class="doc">
<h1>Guida rapida</h1>
<p class="mut">In sei passi, anche dentro l'app dal menù ☰ → «Tutorial».</p>
<ol class="steps">
<li><strong>Scegli le tue classi.</strong> Apri il menù ☰ → «Le mie classi» e scrivi le classi di concorso (per esempio A028, A022, ADSS). Il filtro «Per me» mostra solo gli avvisi giusti per te.</li>
<li><strong>Cerca e filtra.</strong> In alto trovi Tutti, Docenti, ATA, Per me e Salvati. «Filtri» ti fa scegliere regione, provincia e stato. «Nascondi filtri» lascia più spazio agli avvisi.</li>
<li><strong>Controlla le scadenze.</strong> Ogni avviso mostra la data di pubblicazione e la scadenza, con l'ora quando è indicata. Un ⚠ vuol dire che la data è stata letta da un'immagine o stimata: verificala sull'avviso.</li>
<li><strong>Salva e candidati.</strong> Con il segnalibro salvi un avviso, con la spunta segni che hai inviato la candidatura. «Documento» apre l'avviso, «Candidati» prepara l'email per la scuola e «Controlla e apri» ti porta al sito ufficiale.</li>
<li><strong>Allega i documenti.</strong> In «Le mie classi» puoi scegliere documento d'identità e curriculum: con «Candidati» si apre la condivisione di Android con i file già allegati e l'indirizzo della scuola copiato, da incollare nel campo «A».</li>
<li><strong>GPS e punteggio.</strong> Dal menù trovi «Dove fare le GPS», «Calcola punteggio» e «Radar opportunità».</li>
</ol>
</section>
<section class="doc">
<h2>Domande frequenti</h2>
<h3>Perché alcuni avvisi non hanno la scadenza?</h3>
<p>Non tutte le scuole la scrivono nella pagina: a volte è solo dentro un allegato o su una piattaforma esterna. L'app prova a leggerla e continua a ricontrollare. Se non la trova, indica «Scadenza non indicata»: apri l'avviso originale.</p>
<h3>Cosa significa «Forse» nelle GPS?</h3>
<p>I bollettini non dicono chi è stato nominato con la riserva del 15%. Con la riserva piena il tuo punteggio potrebbe non bastare: l'app mostra la soglia più prudente e quella senza riserva.</p>
<h3>L'app è ufficiale?</h3>
<p>No. È un'app indipendente che legge pagine pubbliche: fanno sempre fede gli avvisi originali.</p>
<h3>Come segnalo un errore?</h3>
<p>Apri una <a href="{ISSUES}">segnalazione su GitHub</a> indicando l'avviso e, se puoi, il link alla fonte. Per richieste sui dati personali usa il contatto indicato nell'<a href="privacy.html">informativa sulla privacy</a>.</p>
</section>
"""
    page("guida.html", "Guida – Interpelli Scuola Docenti ATA",
         "Come usare Interpelli Scuola Docenti ATA: scegliere le classi di concorso, filtrare gli interpelli, controllare le scadenze, candidarsi e usare le GPS.", body)


def privacy():
    src = open(os.path.join(ROOT, "privacy-policy.md"), encoding="utf-8").read()
    body = markdown.markdown(src, extensions=["tables"])
    body = re.sub(r"https://github\.com/[^\s\"<]*privacy-policy\.md", f"{BASE}/privacy.html", body)
    page("privacy.html", "Informativa sulla privacy – Interpelli Scuola Docenti ATA",
         "Informativa sulla privacy di Interpelli Scuola: nessun account, nessuna pubblicità, i tuoi dati restano sul tuo telefono.",
         f'<section class="doc">{body}</section>')


def fonti_regioni():
    """Regioni e uffici letti da SOURCES in main.py (senza eseguirlo): {regione: [(ufficio, indirizzo)]}."""
    tree = ast.parse(open(os.path.join(ROOT, "main.py"), encoding="utf-8").read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "SOURCES" for t in node.targets):
            out = {}
            for k, v in zip(node.value.keys, node.value.values):
                righe = []
                for t in v.elts:
                    nome, url = t.elts[0].value, t.elts[1].value
                    righe.append((nome, re.sub(r"/feed/?$", "/", url)))
                out[k.value] = righe
            return out
    return {}


def slug_regione(nome):
    return "interpelli-" + re.sub(r"[^a-z0-9]+", "-", nome.lower()).strip("-") + ".html"


def regioni():
    fonti = fonti_regioni()
    for reg, uffici in fonti.items():
        vicini = [r for r in fonti if r != reg]
        elenco = "".join(f'<li><a href="{html.escape(u)}" rel="noopener">{html.escape(n)}</a></li>' for n, u in uffici)
        altre = " · ".join(f'<a href="{slug_regione(r)}">{html.escape(r)}</a>' for r in vicini)
        body = f"""
<section class="doc">
<h1>Interpelli e supplenze in {html.escape(reg)}</h1>
<p>In {html.escape(reg)} gli interpelli per le supplenze di docenti e personale ATA sono pubblicati dagli Uffici scolastici provinciali e dalle singole scuole, ognuno sul proprio sito. Interpelli Scuola Docenti ATA li raccoglie in un unico elenco, con la scadenza e la classe di concorso di ogni avviso.</p>
<h2>Dove sono pubblicati</h2>
<p>L'app controlla queste pagine ufficiali ({len(uffici)} {"fonte" if len(uffici) == 1 else "fonti"} per la regione):</p>
<ul>{elenco}</ul>
<p class="mut">Oltre agli uffici provinciali, l'app legge anche gli avvisi delle scuole e delle piattaforme che li ospitano, quando sono collegati da queste pagine e dal portale del Ministero.</p>
<h2>Come trovare gli interpelli per {html.escape(reg)}</h2>
<ol class="steps">
<li>Scarica l'app da <a href="{PLAY}">Google Play</a>.</li>
<li>Nel menù ☰ → «Le mie classi» scegli le tue classi di concorso.</li>
<li>Apri «Filtri» e seleziona la regione «{html.escape(reg)}» e, se vuoi, la provincia.</li>
<li>Attiva le notifiche per ricevere un avviso quando esce un nuovo interpello per le tue classi.</li>
</ol>
<p class="note">Prima di candidarti controlla sempre la scadenza e le istruzioni sull'avviso originale: l'app è indipendente e non governativa.</p>
<h2>Altre regioni</h2>
<p>{altre}</p>
</section>
"""
        page(slug_regione(reg), f"Interpelli e supplenze {reg} – docenti e ATA",
             f"Interpelli per supplenze di docenti e ATA in {reg}: dove sono pubblicati dagli Uffici scolastici e come cercarli per classe di concorso con l'app Interpelli Scuola.",
             body)
    return list(fonti)


def extras():
    with open(os.path.join(DOCS, "stile.css"), "w", encoding="utf-8") as f:
        f.write(CSS)
    im = Image.open(os.path.join(ROOT, "assets", "icon.png")).convert("RGBA")
    im.resize((192, 192)).save(os.path.join(DOCS, "icon.png"), optimize=True)
    lg = Image.open(os.path.join(ROOT, "assets", "logo.png")).convert("RGBA")
    lg.resize((512, 512)).save(os.path.join(DOCS, "logo.png"), optimize=True)
    urls = ["", "guida.html", "privacy.html"] + [slug_regione(r) for r in fonti_regioni()]
    with open(os.path.join(DOCS, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + "".join(f"<url><loc>{BASE}/{u}</loc><lastmod>{SITE_DATE}</lastmod></url>\n" for u in urls) + "</urlset>\n")
    with open(os.path.join(DOCS, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    open(os.path.join(DOCS, ".nojekyll"), "w").close()


if __name__ == "__main__":
    os.makedirs(DOCS, exist_ok=True)
    extras()
    index()
    guida()
    privacy()
    n = len(regioni())
    print(f'{n} pagine regionali')
    print("Sito generato in docs/")

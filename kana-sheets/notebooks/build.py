"""Build the Kana Sheets A5 notebooks (interiors and covers) for Amazon KDP.

Every scannable page is drawn by the app itself (KS.drawSheet with the page
definitions in KS.nbDef), so printed pages and the scanner always agree.
Title, how-to, chart and log pages are vector HTML.

Usage (from kana-sheets/notebooks):
  python3 -m http.server 8124 -d ..      # in another terminal
  python3 build.py OUTDIR [NOTEBOOK ...]

Needs: playwright (chromium), img2pdf, pypdf, segno, opencv-python, and the
@fontsource packages from ../dev/package.json (Klee One) in ../dev/node_modules.
"""
import asyncio, base64, html, json, os, re, sys, pathlib
import cv2, numpy as np, img2pdf, segno
from pypdf import PdfReader, PdfWriter
from playwright.async_api import async_playwright

HERE = pathlib.Path(__file__).resolve().parent
FS = HERE.parent / 'dev' / 'node_modules' / '@fontsource'
ARUCO = HERE.parent / 'dev' / 'node_modules' / 'js-aruco2' / 'src'
APP = os.environ.get('KS_URL', 'http://localhost:8124/index.html')
APP_URL = os.environ.get('APP_URL', 'https://rsmarinho.github.io/language-practice/kana-sheets/')
TRIM_W, TRIM_H = 5.83, 8.27            # inches, KDP A5
PAGES = 120
SPINE = PAGES * 0.002252               # white paper
BLEED = 0.125
DPI = 600
PPM = DPI / 25.4

BOOKS = {
    1: dict(key='hiragana', title='Hiragana Practice Notebook', short='HIRAGANA', glyph='あ', color='#c8372c', dark='#8f2219',
            sub='Learn to write all 71 hiragana, then check every page with your phone'),
    2: dict(key='katakana', title='Katakana Practice Notebook', short='KATAKANA', glyph='ア', color='#26406e', dark='#172a4a',
            sub='Learn to write all 71 katakana, then check every page with your phone'),
    3: dict(key='dictation', title='Kana Dictation Notebook', short='DICTATION', glyph='かな', color='#1f5e5b', dark='#123b39',
            sub='Listen, write, and get every kana marked: hiragana and katakana dictation'),
    4: dict(key='complete', title='Complete Kana Notebook', short='COMPLETE KANA', glyph='あア', color='#2b2a33', dark='#17161c',
            sub='Hiragana, katakana and dictation in one notebook, checked with your phone'),
}

def font_css():
    css = []
    for w in ('400', '600'):
        t = (FS / 'klee-one' / f'{w}.css').read_text()
        css.append(t.replace('url(./files/', f'url(file://{FS}/klee-one/files/'))
    return '\n'.join(css)

def qr_svg(url, px):
    q = segno.make(url, error='m')
    svg = q.svg_inline(scale=1, border=0, dark='#111')
    n = int(re.search(r'width="(\d+)"', svg).group(1))
    svg = re.sub(r'<svg width="\d+" height="\d+"', f'<svg viewBox="0 0 {n} {n}" shape-rendering="crispEdges" style="width:{px};height:{px};flex:none;display:block"', svg, count=1)
    return svg

# ---------- HTML pages ----------
BASE_CSS = """
@page{size:5.83in 8.27in;margin:0}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{font-family:Inter,system-ui,sans-serif;color:#1c1b22;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.pg{width:5.83in;height:8.27in;position:relative;overflow:hidden;page-break-after:always;padding:12mm 14mm}
.kana{font-family:'Klee One',serif}
.pno{position:absolute;left:68mm;top:196mm;font:600 11.9pt Inter;color:#222}
h1{font:600 22pt/1.1 'Klee One',serif;margin:0 0 3mm}
h2{font:600 14pt/1.2 'Klee One',serif;margin:0 0 3mm}
p,li{font-size:9pt;line-height:1.45}
.mute{color:#5d5b66}
"""

def page_title(b, nb):
    return f"""<section class="pg" style="display:flex;flex-direction:column;align-items:center;text-align:center;padding-top:16mm">
  <div style="font:600 8.5pt Inter;letter-spacing:.12em;color:#5d5b66">KANA SHEETS · NOTEBOOK {nb}</div>
  <div style="position:relative;width:62mm;height:62mm;margin:12mm 0 9mm;border:0.6mm solid #1c1b22">
    <svg viewBox="0 0 100 100" style="position:absolute;inset:0;width:100%;height:100%"><path d="M50 3V97M3 50H97" stroke="#bbb" stroke-width=".5" stroke-dasharray="2 2"/></svg>
    <div class="kana" style="position:absolute;inset:0;display:grid;place-items:center;font-size:{'44mm' if len(b['glyph'])==1 else '27mm'};font-weight:600;line-height:1">{b['glyph']}</div>
  </div>
  <h1 style="font-size:23pt">{b['title']}</h1>
  <p class="mute" style="max-width:100mm;margin:0 0 12mm;font-size:10pt">{b['sub']}.</p>
  <p style="margin:0;font-size:10pt">This notebook belongs to</p>
  <div style="width:90mm;border-bottom:.3mm solid #1c1b22;height:10mm"></div>
  <div style="margin-top:auto;display:flex;gap:5mm;align-items:center;text-align:left">
    {qr_svg(APP_URL,'22mm')}
    <p style="margin:0;font-size:8.5pt;line-height:1.4"><b>Free app: scan the code</b><br>{html.escape(APP_URL.replace('https://',''))}<br><span class="mute">Runs in your phone's browser. No account, no upload.</span></p>
  </div>
</section>"""

def sections(defs):
    """Group page ranges by what is on them, for the 'inside this notebook' list."""
    out = []
    for p in defs:
        cfg = p.get('cfg')
        if not cfg: continue
        lab = cfg.get('label', '')
        if cfg.get('dict'): name = ('Hiragana' if cfg['set'] == 0 else 'Katakana') + (' dictation: words' if cfg['kind'] == 1 else ' dictation: single kana')
        else:
            sc = 'Hiragana' if cfg['script'] == 0 else 'Katakana'
            name = sc + (': lessons with tracing' if lab.startswith('Lesson') else ': review with the model' if lab.startswith('Review') else ': look-alike pairs' if lab.startswith('Look') else ': from memory (romaji only)')
        if out and out[-1][0] == name and out[-1][2] == p['page'] - 1: out[-1][2] = p['page']
        else: out.append([name, p['page'], p['page']])
    # merge dictation words/kana alternation into one line per script
    merged = []
    for name, a, z in out:
        base = name.split(':')[0] if 'dictation' in name else name
        if merged and merged[-1][0] == base and merged[-1][2] == a - 1: merged[-1][2] = z
        else: merged.append([base, a, z])
    return merged

def page_howto(b, nb, defs):
    secs = sections(defs)
    pad = '.55mm' if len(secs) > 6 else '1mm'
    rows = ''.join(f'<tr><td style="white-space:nowrap;padding:{pad} 4mm {pad} 0" class="mute">{a}–{z}</td><td style="padding:{pad} 0">{html.escape(n)}{" (words and single kana)" if "dictation" in n else ""}</td></tr>' for n, a, z in secs)
    has_dict = nb in (3, 4); has_prac = nb in (1, 2, 4)
    steps = []
    steps.append('<li><b>Open the free Kana Sheets app.</b> Scan the code on the first page, or go to the address there. It runs in your phone\'s browser; nothing to install, no account.</li>')
    if has_prac: steps.append('<li><b>Practise.</b> Copy the model in the grey column, one kana per box. Small red numbers show the stroke order; the first box on lesson pages is grey for tracing. "From memory" pages show only romaji.</li>')
    if has_dict: steps.append('<li><b>Dictation.</b> In the app, open <i>Dictation</i> → <i>Dictating from a Kana Sheets notebook?</i>, choose this notebook, type the page number and press ▶. Write what you hear: words from the left, one kana per box, or one kana after each number.</li>')
    steps.append('<li><b>Check.</b> In <i>Check</i>, photograph the whole page in good light. Press the notebook open so the page lies flat, and keep all six black squares in view.</li>')
    steps.append('<li><b>Read your marks.</b> ◯ reads clearly, △ is close to a look-alike, ✕ reads as another kana. Tap a box to see how it was read and its stroke order. <i>Progress</i> shows your weakest kana.</li>')
    return f"""<section class="pg" style="display:flex;flex-direction:column">
  <h2>How to use this notebook</h2>
  <ol style="padding-left:5mm;margin:0 0 5mm">{''.join(steps)}</ol>
  <h2 style="font-size:12pt;margin-top:2mm">Inside</h2>
  <table style="font-size:9pt;border-collapse:collapse;margin-bottom:5mm"><tr><td class="mute" style="padding:1mm 4mm 1mm 0">1–4</td><td>Title, this guide, kana charts</td></tr>{rows}<tr><td class="mute" style="padding:1mm 4mm 1mm 0">119–120</td><td>Progress log</td></tr></table>
  <p class="mute" style="font-size:7.5pt;margin:auto 0 0;padding-top:3mm">
    Every practice and dictation page carries its own code in the black squares, so the app knows exactly what is on it. A photo shows the finished shape, not the order of strokes, so use the stroke numbers to check yourself. Scores are a guide.<br><br>
    © 2026 Kana Sheets. Stroke order diagrams adapted from KanjiVG, © Ulrich Apel, licensed CC BY-SA 3.0 (kanjivg.tagaini.net). Fonts: Klee One and Inter, SIL Open Font License.</p>
</section>"""

def stroke_svg(strokes, size_mm):
    paths = ''.join(f'<path d="{d}" fill="none" stroke="#1c1b22" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>' for d, _, _ in strokes)
    nums = ''.join(f'<text x="{x}" y="{y+1}" font-size="9.5" font-weight="700" fill="#c8372c" font-family="Inter">{i+1}</text>' for i, (_, x, y) in enumerate(strokes))
    return f'<svg viewBox="0 0 109 109" style="width:{size_mm}mm;height:{size_mm}mm;display:block;margin:0 auto">{paths}{nums}</svg>'

def page_chart(script, kind, rows, strokes, info, page):
    sc = 'Hiragana' if script == 0 else 'Katakana'
    if kind == 'strokes':   # basic 46 with stroke order
        body = '<table style="border-collapse:collapse;width:100%">'
        for r in rows[:11]:
            chars = list(r[1 + script]); lay = chars if len(chars) == 5 else [chars[0], '', chars[1], '', chars[2]] if len(chars) == 3 else [chars[0], '', '', '', chars[1]] if len(chars) == 2 else [chars[0], '', '', '', '']
            body += '<tr>' + ''.join(f'<td style="border:.2mm solid #ccc;height:15.4mm;width:20%;text-align:center;vertical-align:middle;padding:0">' + (stroke_svg(strokes[c], 11) + f'<div style="font-size:6.5pt;color:#5d5b66;line-height:1">{info[c]}</div>' if c else '') + '</td>' for c in lay) + '</tr>'
        body += '</table>'
        return f'<section class="pg"><h2>{sc} · stroke order</h2>{body}<div class="pno">p. {page}</div></section>'
    def table(rr, h):
        t = '<table style="border-collapse:collapse;width:100%;margin-bottom:3mm">'
        for r in rr:
            chars = list(r[1 + script]); lay = chars if len(chars) == 5 else [chars[0], '', chars[1], '', chars[2]] if len(chars) == 3 else [chars[0], '', '', '', chars[1]] if len(chars) == 2 else [chars[0], '', '', '', '']
            t += '<tr>' + ''.join(f'<td style="border:.2mm solid #ccc;height:{h}mm;width:20%;text-align:center;vertical-align:middle;padding:0"><span class="kana" style="font-size:{h*0.62:.1f}mm;font-weight:600;line-height:1">{c}</span> <span style="font-size:6.5pt;color:#5d5b66">{info[c] if c else ""}</span></td>' for c in lay) + '</tr>'
        return t + '</table>'
    if kind == 'full':      # basic + ゛゜, compact
        return f'<section class="pg"><h2>{sc}</h2>{table(rows[:11], 10.6)}{table(rows[11:], 10.6)}<div class="pno">p. {page}</div></section>'
    # 'dak': ゛゜ rows and combined sounds
    yo = [('き', 'k'), ('し', 'sh'), ('ち', 'ch'), ('に', 'n'), ('ひ', 'h'), ('み', 'm'), ('り', 'r'), ('ぎ', 'g'), ('じ', 'j'), ('び', 'b'), ('ぴ', 'p')]
    small = ['ゃ', 'ゅ', 'ょ'] if script == 0 else ['ャ', 'ュ', 'ョ']
    def k(c): return c if script == 0 else chr(ord(c) + 0x60)
    yrows = ''
    for base, ro in yo:
        cells = ''
        for sm, v in zip(small, 'auo'):
            r = (ro + v) if ro in ('sh', 'ch', 'j') else (ro + 'y' + v)
            cells += f'<td style="border:.2mm solid #ccc;height:8.4mm;text-align:center;vertical-align:middle"><span class="kana" style="font-size:5.4mm;font-weight:600">{k(base)}{sm}</span> <span style="font-size:6.5pt;color:#5d5b66">{r}</span></td>'
        yrows += f'<tr>{cells}</tr>'
    return f'<section class="pg"><h2>{sc} · ゛ ゜ and combined sounds</h2>{table(rows[11:], 10.4)}<table style="border-collapse:collapse;width:100%">{yrows}</table><div class="pno">p. {page}</div></section>'

def page_log(page):
    rows = ''.join('<tr>' + ''.join('<td style="border-bottom:.2mm solid #bbb;height:7.2mm"></td>' for _ in range(4)) + '</tr>' for _ in range(22))
    return f"""<section class="pg"><h2>Progress log</h2>
  <table style="border-collapse:collapse;width:100%;font-size:8.5pt"><tr style="text-align:left"><th style="width:15%;padding-bottom:1.5mm">Page</th><th style="width:22%">Date</th><th style="width:15%">Score</th><th>Notes · kana to practise</th></tr>{rows}</table>
  <div class="pno">p. {page}</div></section>"""

# ---------- covers ----------
def cover_html(b, nb, back_items):
    W = BLEED * 2 + TRIM_W * 2 + SPINE; Hh = TRIM_H + BLEED * 2
    spine_x = BLEED + TRIM_W
    front_x = spine_x + SPINE
    lis = ''.join('<li>' + re.sub(r'([\u3040-\u30ff]+)', r'<span class="kana" style="font-weight:600">\1</span>', html.escape(t)) + '</li>' for t in back_items)
    big = '78mm' if len(b['glyph']) == 1 else '46mm'
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@page{{size:{W:.5f}in {Hh:.5f}in;margin:0}}{font_css()}
html,body{{margin:0}}*{{box-sizing:border-box}}
body{{width:{W:.5f}in;height:{Hh:.5f}in;position:relative;overflow:hidden;font-family:Inter,sans-serif;background:{b['color']};-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.abs{{position:absolute}}
.kana{{font-family:'Klee One',serif;font-weight:600}}
</style></head><body>
<!-- back cover -->
<div class="abs" style="left:{BLEED+0.42}in;top:{BLEED+0.5}in;width:{TRIM_W-0.84}in;color:#fff">
  <div style="font:600 9pt Inter;letter-spacing:.14em;opacity:.8">KANA SHEETS · NOTEBOOK {nb}</div>
  <div class="kana" style="font-size:20pt;line-height:1.2;margin:4mm 0 4mm">Write it by hand.<br>Let your phone check it.</div>
  <p style="font-size:9.5pt;line-height:1.5;margin:0 0 4mm;opacity:.95">Every page of this notebook is printed with small black markers. Photograph a page with the free Kana Sheets app and every box is marked ◯ △ ✕ in seconds, with stroke order for any kana you want to fix. No account, no upload: it all runs in your phone's browser.</p>
  <ul style="font-size:9pt;line-height:1.55;margin:0;padding-left:5mm;opacity:.95">{lis}</ul>
</div>
<div class="abs" style="left:{BLEED+0.42}in;bottom:{BLEED+0.45}in;display:flex;gap:4mm;align-items:center;color:#fff">
  <div style="background:#fff;padding:2mm;border-radius:1.5mm">{qr_svg(APP_URL,'19mm')}</div>
  <div style="font-size:8pt;line-height:1.4">Free app<br><b>{html.escape(APP_URL.replace('https://',''))}</b></div>
</div>
<!-- spine -->
<div class="abs" style="left:{spine_x}in;top:0;width:{SPINE}in;height:100%;background:{b['dark']};display:flex;align-items:center;justify-content:center">
  <div style="transform:rotate(90deg);white-space:nowrap;color:#fff;font:600 7.2pt Inter;letter-spacing:.12em">KANA SHEETS · {b['short']} NOTEBOOK <span class="kana" style="font-size:8pt;letter-spacing:0;margin-left:2mm">{b['glyph']}</span></div>
</div>
<!-- front cover -->
<div class="abs" style="left:{front_x}in;top:{BLEED}in;width:{TRIM_W}in;height:{TRIM_H}in;color:#fff">
  <div class="abs" style="left:.45in;top:.5in;font:600 9pt Inter;letter-spacing:.14em;opacity:.85">KANA SHEETS · NOTEBOOK {nb}</div>
  <div class="abs" style="left:.45in;top:1.0in;width:{TRIM_W-0.9}in;aspect-ratio:1;background:#fbfaf7;border-radius:2mm;box-shadow:0 2mm 0 {b['dark']}">
    <svg viewBox="0 0 100 100" class="abs" style="inset:0;width:100%;height:100%"><path d="M50 4V96M4 50H96" stroke="#c9c6bd" stroke-width=".45" stroke-dasharray="2 2"/>
      <rect x="4" y="4" width="9" height="9" fill="#1c1b22"/><rect x="6.2" y="6.2" width="2.2" height="2.2" fill="#fbfaf7"/><rect x="9" y="8.6" width="2.2" height="2.2" fill="#fbfaf7"/>
      <rect x="87" y="4" width="9" height="9" fill="#1c1b22"/><rect x="89.2" y="8.8" width="2.2" height="2.2" fill="#fbfaf7"/>
      <rect x="4" y="87" width="9" height="9" fill="#1c1b22"/><rect x="8.8" y="89.2" width="2.2" height="2.2" fill="#fbfaf7"/>
      <rect x="87" y="87" width="9" height="9" fill="#1c1b22"/><rect x="89.2" y="89.2" width="2.2" height="2.2" fill="#fbfaf7"/><rect x="92" y="92" width="2.2" height="2.2" fill="#fbfaf7"/>
      <ellipse cx="73" cy="72" rx="15" ry="13.5" fill="none" stroke="#d6312b" stroke-width="2" transform="rotate(-14 73 72)"/></svg>
    <div class="kana abs" style="inset:0;display:grid;place-items:center;font-size:{big};line-height:1;color:#1c1b22">{b['glyph']}</div>
  </div>
  <div class="abs" style="left:.45in;right:.45in;top:{1.0+TRIM_W-0.9+0.3}in">
    <div class="kana" style="font-size:24pt;line-height:1.08">{b['title']}</div>
    <div style="font-size:10pt;line-height:1.4;margin-top:2.5mm;opacity:.92">{b['sub']}</div>
    <div style="font:600 8.5pt Inter;margin-top:4mm;opacity:.85">A5 · 120 pages · free scanning app</div>
  </div>
</div>
</body></html>"""

BACK_ITEMS = {
    1: ['18 lesson pages with tracing and stroke-order numbers, row by row', '10 pages for the ゛ ゜ kana (が, ぱ …)', 'Review and look-alike pages (さ/ち, ぬ/め, は/ほ…)', '75 pages writing from memory', 'Stroke-order chart, combined sounds chart and a progress log'],
    2: ['18 lesson pages with tracing and stroke-order numbers, row by row', '10 pages for the ゛ ゜ kana (ガ, パ …)', 'Review and look-alike pages (シ/ツ, ソ/ン, ク/タ/ケ…)', '75 pages writing from memory', 'Stroke-order chart, combined sounds chart and a progress log'],
    3: ['114 dictation pages: the app reads each page aloud', 'Single kana and real words, hiragana then katakana', 'Starts with a few rows and grows to all 71 kana', 'Missing or extra kana are spotted, not just wrong ones', 'Hiragana and katakana charts and a progress log'],
    4: ['38 hiragana pages: lessons, reviews and writing from memory', '38 katakana pages, the same way', '38 dictation pages read aloud by the app', 'Stroke-order numbers on every model character', 'Hiragana and katakana charts and a progress log'],
}

async def main(outdir, books):
    out = pathlib.Path(outdir); out.mkdir(parents=True, exist_ok=True)
    fcss = font_css()
    async with async_playwright() as p:
        br = await p.chromium.launch()
        ctx = await br.new_context(service_workers='block'); pg = await ctx.new_page()
        pg.on('pageerror', lambda e: print('[pageerror]', e))
        async def route(r):
            u = r.request.url
            if 'fonts.googleapis.com/css2' in u:
                css = '\n'.join((FS / f / w).read_text().replace('url(./files/', f'url(https://fonts.gstatic.com/fs/{f}/files/') for f, w in [('klee-one', '400.css'), ('klee-one', '600.css')])
                return await r.fulfill(body=css, content_type='text/css')
            m = re.search(r'fonts.gstatic.com/fs/([^/]+)/files/(.+)$', u)
            if m: return await r.fulfill(path=str(FS / m.group(1) / 'files' / m.group(2)))
            m2 = re.search(r'js-aruco2@2.0.0/src/(\w+\.js)$', u)
            if m2: return await r.fulfill(path=str(ARUCO / m2.group(1)), content_type='text/javascript')
            if u.startswith(APP.rsplit('/', 1)[0]): return await r.continue_()
            return await r.abort()
        await pg.route('**/*', route)
        await pg.goto(APP); await pg.wait_for_function('window.KS && window.KANA_STROKES')
        await pg.evaluate("document.fonts.load('600 20px \"Klee One\"','かな練習書き取りひらがなカタカナ'+Object.keys(KS.INFO).join(''))")
        await pg.evaluate("document.fonts.load('400 20px \"Klee One\"',Object.keys(KS.INFO).join(''))")
        rows = await pg.evaluate("(()=>{const R=[];for(const c of Object.keys(KS.INFO)){}return null})()")
        ROWS = await pg.evaluate("""(()=>{const r=[];const seen=new Set();for(const [c,v] of Object.entries(KS.INFO)){if(v.row<0)continue;r[v.row]=r[v.row]||['', '', ''];r[v.row][1+v.s]+=c}return r})()""")
        INFO = await pg.evaluate("Object.fromEntries(Object.entries(KS.INFO).map(([k,v])=>[k,v.r]))")
        STROKES = await pg.evaluate('KANA_STROKES')
        hp = await ctx.new_page()
        for nb in books:
            b = BOOKS[nb]; defs = await pg.evaluate('nb=>KS.nbDef(nb)', nb)
            assert len(defs) == PAGES, len(defs)
            print(f'notebook {nb} {b["key"]}: rendering {len(defs)} pages')
            tmp = out / f'_tmp_{b["key"]}'; tmp.mkdir(exist_ok=True)
            html_pages = []; order = []
            for d in defs:
                n = d['page']
                if d.get('cfg'):
                    data = await pg.evaluate('([cfg,ppm])=>{const c=document.createElement("canvas");KS.drawSheet(c,cfg,ppm);return c.toDataURL("image/png")}', [d['cfg'], PPM])
                    img = cv2.imdecode(np.frombuffer(base64.b64decode(data.split(',')[1]), np.uint8), cv2.IMREAD_GRAYSCALE)
                    f = tmp / f'p{n:03d}.png'; cv2.imwrite(str(f), img, [cv2.IMWRITE_PNG_COMPRESSION, 9]); order.append(('img', f))
                else:
                    k = d['kind']
                    if k == 'title': h = page_title(b, nb)
                    elif k == 'howto': h = page_howto(b, nb, defs)
                    elif k == 'chart':
                        kind = 'full' if nb in (3, 4) else 'dak' if d.get('dak') else 'strokes'
                        h = page_chart(d['script'], kind, ROWS, STROKES, INFO, n)
                    elif k == 'log': h = page_log(n)
                    order.append(('html', len(html_pages))); html_pages.append(h)
            doc = f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{fcss}{BASE_CSS}</style></head><body>{"".join(html_pages)}</body></html>'
            hf = tmp / 'pages.html'; hf.write_text(doc, encoding='utf-8')
            await hp.goto(hf.as_uri()); await hp.evaluate('document.fonts.ready')
            hpdf = tmp / 'pages.pdf'
            await hp.pdf(path=str(hpdf), width=f'{TRIM_W}in', height=f'{TRIM_H}in', print_background=True, margin={'top': '0', 'right': '0', 'bottom': '0', 'left': '0'})
            hreader = PdfReader(str(hpdf)); assert len(hreader.pages) == len(html_pages), (len(hreader.pages), len(html_pages))
            layout = img2pdf.get_layout_fun((img2pdf.in_to_pt(TRIM_W), img2pdf.in_to_pt(TRIM_H)), fit=img2pdf.FitMode.exact)
            w = PdfWriter()
            for kind, ref in order:
                if kind == 'html':
                    hpg = hreader.pages[ref]; hpg.scale_to(TRIM_W * 72, TRIM_H * 72)  # Chromium rounds page sizes to whole CSS pixels
                    w.add_page(hpg)
                else:
                    one = tmp / (ref.stem + '.pdf'); one.write_bytes(img2pdf.convert(str(ref), layout_fun=layout)); w.add_page(PdfReader(str(one)).pages[0])
            w.add_metadata({'/Title': f'Kana Sheets – {b["title"]}', '/Author': 'Kana Sheets'})
            ip = out / f'kana-sheets-{b["key"]}-interior.pdf'
            with open(ip, 'wb') as fh: w.write(fh)
            # cover
            cf = tmp / 'cover.html'; cf.write_text(cover_html(b, nb, BACK_ITEMS[nb]), encoding='utf-8')
            await hp.goto(cf.as_uri()); await hp.evaluate('document.fonts.ready')
            cw = BLEED * 2 + TRIM_W * 2 + SPINE; ch = TRIM_H + BLEED * 2
            cp = out / f'kana-sheets-{b["key"]}-cover.pdf'
            await hp.pdf(path=str(cp), width=f'{cw:.5f}in', height=f'{ch:.5f}in', print_background=True, margin={'top': '0', 'right': '0', 'bottom': '0', 'left': '0'})
            cr = PdfReader(str(cp)); cpage = cr.pages[0]; cpage.scale_to(cw * 72, ch * 72); cw_ = PdfWriter(); cw_.add_page(cpage)
            cw_.add_metadata({'/Title': f'Kana Sheets – {b["title"]} (cover)'})
            with open(cp, 'wb') as fh: cw_.write(fh)
            await hp.set_viewport_size({'width': round(cw * 96), 'height': round(ch * 96)})
            await hp.goto(cf.as_uri()); await hp.evaluate('document.fonts.ready')
            await hp.screenshot(path=str(out / f'kana-sheets-{b["key"]}-cover-preview.png'))
            print('  ', ip.name, f'{ip.stat().st_size/1e6:.1f} MB', '|', cp.name)
        await br.close()

if __name__ == '__main__':
    asyncio.run(main(sys.argv[1], [int(x) for x in sys.argv[2:]] or [1, 2, 3, 4]))

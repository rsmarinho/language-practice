"""End-to-end test for printed A5 notebook pages.

Renders real notebook pages (KS.nbPage), fills them with held-out handwriting
fonts, bends the paper towards the spine like an open paperback (pages pulled
in and shaded near the binding), turns that into a phone photo and scans it.

Run:  python3 test_notebook.py NOTEBOOK PAGE [PAGE ...]   (env CURVE=mm of spine pull, default 2.5)
"""
import os, sys, asyncio, base64, random, re
from collections import Counter
import numpy as np, cv2
from playwright.async_api import async_playwright
import test_scan as T

SMALL = set('ゃゅょっャュョッ')
PPM = 11.811

FILL_JS = r'''
async ({cfg, plan, fonts}) => {
  await document.fonts.load('600 20px "Klee One"', 'かな書き取り練習ひらがなカタカナ');
  for (const f of fonts) { try { await document.fonts.load(`40px "${f}"`, plan.map(p=>p.ch).join('')); } catch(e){} }
  const c = document.createElement('canvas'), ppm = %PPM%; KS.drawSheet(c, cfg, ppm);
  const x = c.getContext('2d'); x.setTransform(ppm,0,0,ppm,0,0);
  for (const p of plan) {
    x.save(); x.translate(p.X, p.Y); x.rotate(p.rot); x.scale(p.sx, 1);
    x.fillStyle = `rgb(${p.ink},${p.ink},${p.ink+8})`; x.font = `${p.size}px "${p.font}"`;
    x.textAlign='center'; x.textBaseline='middle'; x.fillText(p.ch, 0, 0.6*p.size/14); x.restore();
  }
  return c.toDataURL('image/png');
}
'''.replace('%PPM%', str(PPM))

def bend(png, spine_left, pull_mm, rng):
    """Pull the paper towards the spine and shade it, like a page that won't lie flat."""
    img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE).astype(np.float32)
    h, w = img.shape
    xs = np.arange(w, dtype=np.float32)
    d = (xs if spine_left else (w - 1 - xs)) / PPM          # mm from the spine edge
    shift = pull_mm * np.exp(-d / 12.0) * PPM                # strongest at the spine, fades over ~2 cm
    src_x = xs + (shift if spine_left else -shift)           # sample further from the spine = content drawn towards it
    mapx = np.tile(src_x, (h, 1)); mapy = np.tile(np.arange(h, dtype=np.float32)[:, None], (1, w))
    out = cv2.remap(img, mapx, mapy, cv2.INTER_LINEAR, borderValue=255)
    shade = 1 - 0.35 * np.exp(-d / 8.0)
    out = out * shade[None, :]
    ok, buf = cv2.imencode('.png', np.clip(out, 0, 255).astype(np.uint8)); return buf.tobytes()

async def main(nb, pages):
    R = random.Random(nb * 100 + len(pages)); rng = np.random.default_rng(nb)
    pull = float(os.environ.get('CURVE', '2.5'))
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1200, 'height': 900}, service_workers='block')
        page = await ctx.new_page(); page.on('pageerror', lambda e: print('[pageerror]', e))
        async def route(r):
            u = r.request.url
            if 'fonts.googleapis.com/css2' in u: return await r.fulfill(body=T.APP_CSS + T.HELD_CSS, content_type='text/css')
            m = re.search(r'fonts.gstatic.com/fs/([^/]+)/files/(.+)$', u)
            if m: return await r.fulfill(path=str(T.FS / m.group(1) / 'files' / m.group(2)))
            m2 = re.search(r'js-aruco2@2.0.0/src/(\w+\.js)$', u)
            if m2: return await r.fulfill(path=str(T.ROOT / 'node_modules/js-aruco2/src' / m2.group(1)), content_type='text/javascript')
            if u.startswith(T.URL.rsplit('/', 1)[0]): return await r.continue_()
            return await r.abort()
        await page.route('**/*', route)
        await page.goto(T.URL + '#check'); await page.wait_for_function('window.KS')
        info = dict(await page.evaluate('Object.entries(KS.INFO).filter(([k,v])=>v.row>=0).map(([k,v])=>[k,v.s])'))
        pools = {0: [c for c, sc in info.items() if sc == 0], 1: [c for c, sc in info.items() if sc == 1]}
        box = Counter(); word = Counter()
        for pg in pages:
            spec = await page.evaluate('([nb,p]) => KS.nbPage(nb,p)', [nb, pg])
            cfg = spec['cfg']; plan = []; truth = {}
            font = R.choice(['Yusei Magic', 'Hachi Maru Pop'])
            if cfg.get('dict'):
                g = await page.evaluate('c => KS.dgeom(c)', cfg); s = g['s']
                for i, it in enumerate(cfg['items']):
                    chars = list(it['w']); kind = R.choices(['ok', 'sub', 'miss', 'blank'], [.75, .13, .04, .08] if cfg['kind'] == 1 else [.8, .12, 0, .08])[0]
                    if kind == 'sub': j = R.randrange(len(chars)); chars[j] = R.choice([c for c in pools[it['s']] if c != chars[j]])
                    elif kind == 'miss' and len(chars) > 1: del chars[R.randrange(len(chars))]
                    elif kind == 'miss': kind = 'ok'
                    elif kind == 'blank': chars = []
                    truth[i] = kind
                    pos = await page.evaluate('([g,i]) => KS.itemPos(g,i)', [g, i])
                    for k, ch in enumerate(chars, start=1):
                        sm = ch in SMALL; size = R.uniform(.55, .72) * s * (.6 if sm else 1); off = (-.14 * s, .14 * s) if sm else (0, 0)
                        plan.append(dict(ch=ch, font=font, size=size, rot=R.uniform(-.12, .12), sx=R.uniform(.88, 1.12), ink=R.randint(30, 95),
                                         X=pos['x'] + g['numW'] + (k - .5) * s + off[0] + R.uniform(-.06, .06) * s, Y=pos['y'] + s / 2 + off[1] + R.uniform(-.06, .06) * s))
            else:
                g = await page.evaluate('c => KS.geom(c)', cfg); s = g['s']
                for r, ch in enumerate(cfg['chars']):
                    for k in range(1, g['cols']):
                        kind = R.choices(['ok', 'wrong', 'empty'], [.75, .15, .10])[0]
                        if cfg.get('trace') and k == 1: kind = 'skip'
                        truth[(r, k)] = kind
                        if kind in ('empty', 'skip'): continue
                        c2 = ch if kind == 'ok' else R.choice([c for c in pools[info[ch]] if c != ch])
                        plan.append(dict(ch=c2, font=font, size=R.uniform(.6, .76) * s, rot=R.uniform(-.12, .12), sx=R.uniform(.88, 1.12), ink=R.randint(30, 95),
                                         X=g['gx'] + (k + .5) * s + R.uniform(-.06, .06) * s, Y=g['gy'] + (r + .5) * s + R.uniform(-.06, .06) * s))
            data = await page.evaluate(FILL_JS, {'cfg': cfg, 'plan': plan, 'fonts': ['Yusei Magic', 'Hachi Maru Pop']})
            png = base64.b64decode(data.split(',')[1])
            png = bend(png, spine_left=(pg % 2 == 1), pull_mm=pull, rng=rng)
            (T.OUT / f'nb{nb}_p{pg}_page.png').write_bytes(png)
            fp = T.OUT / f'nb{nb}_p{pg}.jpg'; fp.write_bytes(T.photo(png, rng, 1.0))
            await page.evaluate('KS.last=null; document.getElementById("status").textContent=""')
            await page.set_input_files('#photo', str(fp))
            await page.wait_for_function('KS.last || document.getElementById("status").classList.contains("err")', timeout=300000)
            st = await page.text_content('#status'); print(f'p{pg}: {st}')
            if cfg.get('dict'):
                rows = await page.evaluate('KS.last ? KS.last.rows.map(r=>r.verdict) : null')
                if rows:
                    for i, v in enumerate(rows): word[(truth[i], v)] += 1
            else:
                cells = await page.evaluate('KS.last ? KS.last.cells.map(c=>[c.r,c.k,c.skipped?"skip":c.empty?"empty":c.status]) : null')
                if cells:
                    for r, k, v in cells: box[(truth[(r, k)], v)] += 1
        await b.close()
    if box:
        print('practice boxes  truth -> good / ok / bad / empty')
        for t in ['ok', 'wrong', 'empty']: print(f'  {t:6s}', [box[(t, v)] for v in ['good', 'ok', 'bad', 'empty']])
    if word:
        print('dictation items truth -> good / ok / bad / blank')
        for t in ['ok', 'sub', 'miss', 'blank']:
            row = [word[(t, v)] for v in ['good', 'ok', 'bad', 'blank']]
            if sum(row): print(f'  {t:6s}', row)

if __name__ == '__main__':
    asyncio.run(main(int(sys.argv[1]), [int(x) for x in sys.argv[2:]]))

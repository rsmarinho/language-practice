"""End-to-end test for dictation sheets.

Fills a dictation sheet with held-out handwriting fonts: correct words
(small ゃゅょっ drawn small), one-kana misspellings, a missing kana, an
extra kana and blank rows. Turns it into a simulated phone photo, scans it
in the page and compares each word's verdict with the truth.

ROWS=0x7ff (env) makes a row-based sheet (five code markers).
Run like test_scan.py:  python3 test_dict.py [sheets=3] [seed=1] [size_slot=6] [kind=1: words, 2: single kana, 3: with ゛゜]
"""
import os, sys, asyncio, base64, random, re, json
from collections import Counter
import numpy as np
from playwright.async_api import async_playwright
import test_scan as T

SMALL = set('ゃゅょっャュョッ')

FILL_JS = r'''
async ({d, plan, fonts}) => {
  await document.fonts.load('600 20px "Klee One"', 'かな書き取り');
  for (const f of fonts) { try { await document.fonts.load(`40px "${f}"`, plan.map(p=>p.ch).join('')); } catch(e){} }
  const c = document.createElement('canvas'), ppm = 11.811; KS.drawSheet(c, d, ppm);
  const x = c.getContext('2d'); x.setTransform(ppm,0,0,ppm,0,0); const g = KS.dgeom(d);
  for (const p of plan) {
    const pos = KS.itemPos(g, p.r); const X = pos.x + g.numW + (p.k-.5)*g.s + p.dx, Y = pos.y + g.s/2 + p.dy;
    x.save(); x.translate(X, Y); x.rotate(p.rot); x.scale(p.sx, 1);
    x.fillStyle = `rgb(${p.ink},${p.ink},${p.ink+8})`; x.font = `${p.size}px "${p.font}"`;
    x.textAlign='center'; x.textBaseline='middle'; x.fillText(p.ch, 0, 0.6*p.size/14); x.restore();
  }
  return c.toDataURL('image/png');
}
'''

async def main(n=3, seed=1, slot=6, dkind=1):
    R = random.Random(seed); rng = np.random.default_rng(seed)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1200, 'height': 900}, service_workers='block')
        page = await ctx.new_page()
        if os.environ.get('KSOPT'): await page.add_init_script('window.KSOPT='+os.environ['KSOPT'])
        page.on('pageerror', lambda e: print('[pageerror]', e))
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
        conf = Counter(); bad_examples = []
        for si in range(n):
            d = {'dict': 1, 'set': si % 3, 'size': slot, 'kind': dkind, 'seed': R.randrange(1048576)}
            if os.environ.get('ROWS'): d.update(ext=1, rows=int(os.environ['ROWS'], 0), seed=d['seed'] % 65536, kind=2 if dkind >= 2 else 1)
            words = await page.evaluate('d => KS.dictItems(d)', d)
            g = await page.evaluate('d => KS.dgeom(d)', d); s = g['s']
            info = await page.evaluate('Object.entries(KS.INFO).filter(([k,v])=>v.row>=0).map(([k,v])=>[k,v.s])')
            pools = {0: [c for c, sc in info if sc == 0], 1: [c for c, sc in info if sc == 1]}
            plan, truth = [], []
            for r, w in enumerate(words):
                chars = list(w['w'])
                kind = R.choices(['ok', 'sub', 'miss', 'extra', 'blank'], [.6, .15, .08, .07, .10] if d['kind'] < 2 else [.72, .18, 0, 0, .10])[0]
                if kind == 'sub':
                    i = R.randrange(len(chars)); chars[i] = R.choice([c for c in pools[w['s']] if c != chars[i] and c not in SMALL])
                elif kind == 'miss' and len(chars) > 1:
                    del chars[R.randrange(len(chars))]
                elif kind == 'extra':
                    chars.insert(R.randrange(len(chars) + 1), R.choice(pools[w['s']]))
                elif kind == 'blank':
                    chars = []
                if kind == 'miss' and len(w['w']) == 1: kind = 'ok'
                truth.append(kind)
                font = R.choice(['Yusei Magic', 'Hachi Maru Pop'])
                for k, ch in enumerate(chars, start=1):
                    if k > g['boxes']: break
                    sm = ch in SMALL
                    size = R.uniform(.55, .72) * s * (.6 if sm else 1)
                    off = (-.14 * s, .14 * s) if sm else (0, 0)
                    plan.append(dict(r=r, k=k, ch=ch, font=font, size=size, rot=R.uniform(-.12, .12), sx=R.uniform(.88, 1.12),
                                     dx=off[0] + R.uniform(-.06, .06) * s, dy=off[1] + R.uniform(-.06, .06) * s, ink=R.randint(30, 95)))
            data = await page.evaluate(FILL_JS, {'d': d, 'plan': plan, 'fonts': ['Yusei Magic', 'Hachi Maru Pop']})
            png = base64.b64decode(data.split(',')[1]); (T.OUT / f'dict_sheet_{si}.png').write_bytes(png)
            fp = T.OUT / f'dict_photo_{si}.jpg'; fp.write_bytes(T.photo(png, rng, 1.0))
            await page.evaluate('KS.last=null; document.getElementById("status").textContent=""')
            await page.set_input_files('#photo', str(fp))
            await page.wait_for_function('KS.last || document.getElementById("status").classList.contains("err")', timeout=300000)
            st = await page.text_content('#status'); print(f'sheet {si}: {st}')
            rows = await page.evaluate('KS.last ? KS.last.rows.map(r=>({w:r.w,v:r.verdict,read:r.readAs,miss:r.missing.join(""),extra:r.extra})) : null')
            if not rows: continue
            for t, rr in zip(truth, rows):
                conf[(t, rr['v'])] += 1
                if (t == 'ok') != (rr['v'] in ('good', 'ok')) or (t == 'blank') != (rr['v'] == 'blank'):
                    bad_examples.append((t, rr))
        await page.screenshot(path=str(T.OUT / 'dict_results.png'), full_page=True)
        await b.close()
    kinds = ['ok', 'sub', 'miss', 'extra', 'blank']
    print('truth -> verdict counts (good / ok / bad / blank)')
    for k in kinds:
        row = [conf[(k, v)] for v in ['good', 'ok', 'bad', 'blank']]
        if sum(row): print(f'  {k:6s} {row}')
    print('examples of disagreements:', bad_examples[:12])

if __name__ == '__main__':
    a = sys.argv[1:]
    asyncio.run(main(int(a[0]) if a else 3, int(a[1]) if len(a) > 1 else 1, int(a[2]) if len(a) > 2 else 6, int(a[3]) if len(a) > 3 else 1))

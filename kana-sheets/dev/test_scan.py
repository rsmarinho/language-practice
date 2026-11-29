"""End-to-end accuracy test for Kana sheets.

Renders a sheet in the real page, fills the boxes with *held-out* handwriting
fonts (Yusei Magic, Hachi Maru Pop: not used as references by the app), turns
it into a fake phone photo (perspective, rotation, uneven light, blur, noise,
JPEG), uploads it through the page's file input and compares the marks with
the ground truth (72% correct, 18% wrong character, 10% empty).

Setup (once):   cd kana-sheets/dev && npm install && pip install playwright opencv-python numpy && playwright install chromium
Run:            python3 -m http.server 8123 -d ..   (in another terminal)
                python3 test_scan.py [sheets=6] [seed=1] [severity=1.0]
Env:            SIZE=slot picks the box size (6=16, 5=14, 1=12, 2=10, 3=8, 4=6 mm; 0=legacy 22); NEWPHOTOS=1 regenerates photos; KSOPT='{"grid":6}' overrides feature settings.
"""
import os, asyncio, base64, io, json, random, sys, pathlib, re
import numpy as np, cv2
from playwright.async_api import async_playwright

DEV = pathlib.Path(__file__).resolve().parent
ROOT = DEV  # node_modules lives next to this script
OUT = DEV / 'out'; OUT.mkdir(exist_ok=True)
SIZE = int(os.environ['SIZE']) if os.environ.get('SIZE') else None  # slot: 0=22 (legacy), 1=12, 2=10, 3=8, 4=6, 5=14, 6=16 mm
URL = os.environ.get('KS_URL', 'http://localhost:8123/index.html')
FS = ROOT / 'node_modules/@fontsource'
APP_FONTS = [('klee-one', '400'), ('klee-one', '600'), ('yomogi', '400'), ('zen-kurenaido', '400'), ('kosugi-maru', '400')]
HELD_OUT = [('yusei-magic', '400'), ('hachi-maru-pop', '400')]

def css_for(pkgs):
    out = []
    for pkg, w in pkgs:
        t = (FS / pkg / f'{w}.css').read_text()
        out.append(t.replace('url(./files/', f'url(https://fonts.gstatic.com/fs/{pkg}/files/'))
    return '\n'.join(out)

APP_CSS = css_for(APP_FONTS)
HELD_CSS = css_for(HELD_OUT)

def photo(png_bytes, rng, severity=1.0):
    img = cv2.imdecode(np.frombuffer(png_bytes, np.uint8), cv2.IMREAD_GRAYSCALE)
    h, w = img.shape
    # place on a table background, perspective
    S = 1.25
    bw, bh = int(w * S), int(h * S)
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    j = lambda: rng.uniform(-0.06, 0.06) * w * severity
    ox, oy = (bw - w) / 2, (bh - h) / 2
    dst = np.float32([[ox + j(), oy + j()], [ox + w + j(), oy + j()], [ox + w + j(), oy + h + j()], [ox + j(), oy + h + j()]])
    ang = rng.uniform(-8, 8) * severity
    M = cv2.getRotationMatrix2D((bw / 2, bh / 2), ang, 1.0)
    dst = cv2.transform(dst[None], M)[0].astype(np.float32)
    P = cv2.getPerspectiveTransform(src, dst)
    bg = np.full((bh, bw), 95, np.uint8)
    warped = cv2.warpPerspective(img, P, (bw, bh), borderValue=0)
    mask = cv2.warpPerspective(np.full_like(img, 255), P, (bw, bh))
    out = np.where(mask > 128, warped, bg).astype(np.float32)
    # lighting gradient + shadow
    yy, xx = np.mgrid[0:bh, 0:bw]
    gx, gy = rng.uniform(-1, 1), rng.uniform(-1, 1)
    light = 0.78 + 0.18 * (gx * (xx / bw - .5) + gy * (yy / bh - .5)) * 2 * severity
    out = out * np.clip(light, 0.55, 1.0)
    out = cv2.GaussianBlur(out, (0, 0), 1.1 * severity + 0.3)
    out += rng.normal(0, 4 * severity, out.shape)
    out = np.clip(out, 0, 255).astype(np.uint8)
    # downscale to a phone-ish 3000px long side
    k = 3000 / max(out.shape)
    out = cv2.resize(out, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    col = cv2.cvtColor(out, cv2.COLOR_GRAY2BGR)
    col[..., 0] = np.clip(col[..., 0] * 0.93, 0, 255)  # warm tint
    ok, jpg = cv2.imencode('.jpg', col, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return jpg.tobytes()

FILL_JS = r'''
async ({cfg, plan, fonts}) => {
  const KS = window.KS;
  await document.fonts.load('600 20px "Klee One"', 'あア');
  for (const f of fonts) { try { await document.fonts.load(`40px "${f}"`, plan.map(p=>p.ch).join('')); } catch(e){} }
  const c = document.createElement('canvas'); const ppm = 11.811;
  KS.drawSheet(c, cfg, ppm);
  const x = c.getContext('2d'); x.setTransform(ppm,0,0,ppm,0,0);
  for (const p of plan) {
    if (!p.ch) continue;
    const g = KS.geom(cfg); const X = g.gx + (p.k+.5)*g.s + p.dx, Y = g.gy + (p.r+.5)*g.s + p.dy;
    x.save(); x.translate(X, Y); x.rotate(p.rot); x.scale(p.sx, 1);
    x.fillStyle = `rgb(${p.ink},${p.ink},${p.ink+8})`; x.font = `${p.size}px "${p.font}"`;
    x.textAlign='center'; x.textBaseline='middle'; x.fillText(p.ch, 0, 0.6*p.size/14); if(p.pen>0){x.lineWidth=p.pen; x.strokeStyle=x.fillStyle; x.strokeText(p.ch, 0, 0.6*p.size/14);} x.restore();
  }
  return c.toDataURL('image/png');
}
'''

async def main(n_sheets=6, seed=1, severity=1.0):
    rng = np.random.default_rng(seed); R = random.Random(seed)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1200, 'height': 900}, service_workers='block')  # the app's offline cache would bypass routing
        page = await ctx.new_page()
        import os
        if os.environ.get('KSOPT'): await page.add_init_script('window.KSOPT='+os.environ['KSOPT'])
        page.on('console', lambda m: print('[console]', m.text) if m.type in ('error',) else None)
        page.on('pageerror', lambda e: print('[pageerror]', e))
        async def route(r):
            u = r.request.url
            if 'fonts.googleapis.com/css2' in u:
                return await r.fulfill(body=APP_CSS + '\n' + HELD_CSS, content_type='text/css')
            m = re.search(r'fonts.gstatic.com/fs/([^/]+)/files/(.+)$', u)
            if m:
                return await r.fulfill(path=str(FS / m.group(1) / 'files' / m.group(2)))
            m2 = re.search(r'js-aruco2@2.0.0/src/(\w+\.js)$', u)
            if m2:
                return await r.fulfill(path=str(ROOT / 'node_modules/js-aruco2/src' / m2.group(1)), content_type='text/javascript')
            if 'jspdf' in u:
                return await r.fulfill(path=str(ROOT / 'node_modules/jspdf/dist/jspdf.umd.min.js'), content_type='text/javascript')
            if u.startswith(URL.rsplit('/', 1)[0]):
                return await r.continue_()
            return await r.abort()
        await page.route('**/*', route)
        await page.goto(URL + '#check')
        await page.wait_for_function('window.KS')
        info = await page.evaluate('Object.fromEntries(Object.entries(KS.INFO).map(([k,v])=>[k,v.s]))')
        totals = {'correct_good': 0, 'correct_ok': 0, 'correct_bad': 0, 'wrong_bad': 0, 'wrong_ok': 0, 'wrong_good': 0, 'empty_ok': 0, 'empty_missed': 0, 'false_empty': 0}
        conf = []; perfont = {}; dump = []
        configs = [
            {'script': 0, 'model': 1, 'trace': 0, 'rows': 0x7ff},
            {'script': 1, 'model': 0, 'trace': 0, 'rows': 0x7ff},
            {'script': 2, 'model': 1, 'trace': 1, 'rows': 0xffff},
        ]
        scores_c, scores_w = [], []
        for si in range(n_sheets):
            cfg = dict(configs[si % len(configs)]); cfg['seed'] = R.randrange(1024)
            if SIZE is not None: cfg['size'] = SIZE
            chars = await page.evaluate('cfg => KS.sheetChars(cfg)', cfg)
            g = await page.evaluate('cfg => KS.geom(cfg)', cfg); s = g['s']
            plan = []
            for r, ch in enumerate(chars):
                pool = [c for c, s in info.items() if s == info[ch] and c != ch]
                for k in range(1, g['cols']):
                    kind = R.choices(['ok', 'wrong', 'empty'], [0.72, 0.18, 0.10])[0]
                    if cfg['trace'] and k == 1: kind = 'empty'
                    c2 = ch if kind == 'ok' else (R.choice(pool) if kind == 'wrong' else '')
                    font = R.choice(['Yusei Magic', 'Hachi Maru Pop'])
                    plan.append(dict(r=r, k=k, ch=c2, kind=kind, font=font, dx=R.uniform(-.07, .07)*s, dy=R.uniform(-.07, .07)*s, pen=(0.25 if s < 12 else 0),
                                     rot=R.uniform(-.14, .14), sx=R.uniform(.85, 1.15), size=R.uniform(.55, .75)*s, ink=R.randint(30, 95)))
            data = await page.evaluate(FILL_JS, {'cfg': cfg, 'plan': plan, 'fonts': ['Yusei Magic', 'Hachi Maru Pop']})
            png = base64.b64decode(data.split(',')[1])
            (OUT / f'sheet_{si}.png').write_bytes(png)
            jpg = photo(png, rng, severity)
            fp = OUT / f'photo_{si}.jpg'; fp.write_bytes(jpg) if not fp.exists() or os.environ.get('NEWPHOTOS') else None
            await page.evaluate('KS.last=null; document.getElementById("status").textContent=""')
            await page.set_input_files('#photo', str(fp))
            await page.wait_for_function('KS.last || document.getElementById("status").classList.contains("err")', timeout=180000)
            st = await page.text_content('#status')
            res = await page.evaluate('KS.last ? KS.last.cells.map(c=>({r:c.r,k:c.k,empty:!!c.empty,skipped:!!c.skipped,status:c.status,score:c.score,reads:c.reads?c.reads.map(x=>x.c).join(""):"",sims:c.reads?c.reads.map(x=>x.sim):[],sim:c.sim,rank:c.rank,notes:c.notes||[]})) : null')
            if not res or 'Sheet found' not in st:
                print('SCAN FAILED', si, st); continue
            appchars = await page.evaluate('KS.last.chars.join("")')
            if appchars != ''.join(chars): print('MISMATCH', si, cfg, ''.join(chars), appchars, await page.evaluate('JSON.stringify(KS.last.cfg)'))
            await page.evaluate('KS.last=null')
            byk = {(c['r'], c['k']): c for c in res}
            for pl in plan:
                c = byk[(pl['r'], pl['k'])]
                if c['skipped']: continue
                if pl['kind'] == 'empty':
                    totals['empty_ok' if c['empty'] else 'empty_missed'] += 1; continue
                if c['empty']: totals['false_empty'] += 1; continue
                dump.append(dict(kind=pl['kind'],font=pl['font'],sim=c['sim'],rank=c['rank'],sims=c['sims'],target=chars[pl['r']],reads=c['reads']))
                key = ('correct_' if pl['kind'] == 'ok' else 'wrong_') + c['status']
                totals[key] += 1
                (scores_c if pl['kind'] == 'ok' else scores_w).append(c['score'])
                if pl['kind'] == 'ok': perfont.setdefault(pl['font'],[0,0]); perfont[pl['font']][0]+=1; perfont[pl['font']][1]+= c['status']=='good'
                if pl['kind'] == 'ok' and c['status'] == 'bad': conf.append((chars[pl['r']], c['reads']))
            print(f'sheet {si}: {st}')
        await page.screenshot(path=str(OUT / 'shot_results.png'), full_page=True)
        await b.close()
    json.dump(dump, open(OUT/'dump.json','w'))
    print(json.dumps(totals))
    nc = totals['correct_good'] + totals['correct_ok'] + totals['correct_bad']
    nw = totals['wrong_good'] + totals['wrong_ok'] + totals['wrong_bad']
    if nc: print(f"correct writing: ◯ {totals['correct_good']/nc:.0%}  △ {totals['correct_ok']/nc:.0%}  ✕ {totals['correct_bad']/nc:.0%}  mean score {np.mean(scores_c):.0f}")
    if nw: print(f"wrong character: ✕ {totals['wrong_bad']/nw:.0%}  △ {totals['wrong_ok']/nw:.0%}  ◯ {totals['wrong_good']/nw:.0%}  mean score {np.mean(scores_w):.0f}")
    print('misread correct samples:', conf[:25])
    print('good-rate per font:', {k:f'{v[1]/v[0]:.0%} of {v[0]}' for k,v in perfont.items()})

if __name__ == '__main__':
    asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 6, int(sys.argv[2]) if len(sys.argv) > 2 else 1, float(sys.argv[3]) if len(sys.argv) > 3 else 1.0))

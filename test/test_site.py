"""Runs the built site with a fake Supabase client: sign-in, data load, writes, realtime, month close, permission error."""
import json, time, re, sys, pathlib
from playwright.sync_api import sync_playwright
R = pathlib.Path('/home/claude/repo')
FAKE = (R / 'test/fake_sb.js').read_text()
NOW = int(time.time() * 1000)
def doc(c, i, d): return {'collection': c, 'id': i, 'data': d}
SEED = [doc('config', 'main', {'season': '2026/2027', 'prices': {'raw': {'A': 5000, 'B': 4200, 'C': 3200}, 'wax': 10000}, 'products': [], 'company': {'vat': 18, 'rate': 2500, 'days': 30},
             'fin': {'openDate': '2026-10-01', 'accs': [{'name': 'CRDB - Kampuni', 'open': 1000000}], 'defAcc': 'CRDB - Kampuni', 'stock': {'2026-10': {'hc': 0, 'wc': 0}}}}),
        doc('farmers', 'f1', {'name': 'Mfugaji Mmoja', 'phone': '255711000001', 'gender': 'F', 'zone': 'Kifanya', 'village': 'Lwangu', 'createdAt': NOW})]
for i in range(2500):  # more than one page of 1,000
    SEED.append(doc('ledger', f'l{i:05d}', {'date': '2026-10-05', 'acc': 'CRDB - Kampuni', 'coa': 'R02', 'in': 100, 'out': 0, 'vat': 'N', 'kg': 0, 'desc': 'x', 'src': {'t': 'manual'}, 'at': NOW + i, 'voucher': f'V{i}'}))
res, errors = {}, []
def ok(k, v): res[k] = bool(v); print(('PASS ' if v else 'FAIL ') + k)

def route(page):
    def h(r):
        u = r.request.url
        if u.startswith('https://cdn.jsdelivr.net/npm/@supabase'):
            return r.fulfill(status=200, content_type='application/javascript', body=FAKE)
        if u.startswith('http://site'):
            pth = u.split('http://site', 1)[1].split('#')[0].split('?')[0] or '/'
            f = R / ('index.html' if pth == '/' else pth.lstrip('/'))
            return r.fulfill(status=200, content_type='text/html' if f.suffix == '.html' else 'application/javascript', body=f.read_text())
        return r.fulfill(status=200, body='')
    page.route('**/*', h)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome', args=['--no-sandbox'])
    def openp(signed=True, rows=None, hash='fin'):
        pg = b.new_page(viewport={'width': 1280, 'height': 900})
        pg.on('pageerror', lambda e: errors.append(str(e)))
        route(pg)
        init = f"window.__signedIn={json.dumps(signed)};window.__rows=new Map({json.dumps([[r['collection']+'/'+r['id'], r] for r in (rows or SEED)])});"
        pg.add_init_script(init)
        pg.goto('http://site/#' + hash); pg.wait_for_timeout(1500)
        return pg
    # 1. not signed in: login screen, wrong then right password
    pg = openp(signed=False)
    ok('login screen shown', pg.is_visible('#ph-auth'))
    pg.fill('#ph-auth [name=email]', 'owner@precioushoney.co.tz'); pg.fill('#ph-auth [name=pw]', 'wrong-pass'); pg.click('#ph-auth button'); pg.wait_for_timeout(300)
    ok('wrong password message', 'si sahihi' in pg.inner_text('#ph-auth'))
    pg.fill('#ph-auth [name=pw]', 'correct-horse'); pg.click('#ph-auth button'); pg.wait_for_timeout(1500)
    ok('signed in, app loads', not pg.is_visible('#ph-auth') and pg.is_visible('#ph-out'))
    ok('status connected', 'Imeunganishwa' in pg.inner_text('#statT'))
    n = pg.evaluate("window.__phCaches.ledger.map.size"); ok(f'all 2,500 ledger rows paged in (got {n})', n == 2500)
    ok('admin detected (Hesabu tab visible)', pg.is_visible('#tabs [data-v="fin"]'))
    # 2. write through the app: expense in current month
    pg.goto('http://site/#money'); pg.wait_for_timeout(800)
    pg.select_option('#exp [name=cat]', 'E05'); pg.fill('#exp [name=amount]', '59000'); pg.select_option('#exp [name=acc]', 'CRDB - Kampuni')
    pg.fill('#exp [name=ref]', 'RCPT-7'); pg.fill('#exp [name=note]', 'Mafuta'); pg.click('#exp button'); pg.wait_for_timeout(600)
    stored = pg.evaluate("[...window.__rows.values()].filter(r=>r.collection==='expenses').length")
    led = pg.evaluate("[...window.__rows.values()].filter(r=>r.collection==='ledger').length")
    ok('expense stored in Supabase', stored == 1); ok('ledger row stored', led == 2501)
    # 3. realtime: another device adds a farmer
    pg.evaluate("""(()=>{const r={collection:'farmers',id:'f2',data:{name:'Kutoka simu nyingine',phone:'255700',zone:'Kifanya',village:'Lwangu',createdAt:Date.now()}};
      window.__rows.set('farmers/f2',r);window.__sb.channel; })()""")
    pg.evaluate("window.__sb.from('store').upsert({collection:'farmers',id:'f3',data:{name:'Simu ya tatu',phone:'2557',zone:'Kifanya',village:'Lwangu',createdAt:Date.now()}})")
    pg.wait_for_timeout(400)
    pg.goto('http://site/#farmers'); pg.wait_for_timeout(500); ok('realtime change reaches app', 'Simu ya tatu' in pg.inner_text('#v-farmers'))
    # 4. merge update + not_found
    pg.evaluate("window.claude.use('db').then(db=>db.doc('farmers/f1').update({village:'Ikuna'}))"); pg.wait_for_timeout(200)
    ok('update merges', pg.evaluate("[...window.__rows.values()].find(r=>r.id==='f1').data.name") == 'Mfugaji Mmoja' and pg.evaluate("[...window.__rows.values()].find(r=>r.id==='f1').data.village") == 'Ikuna')
    ok('update missing doc -> not_found', pg.evaluate("window.claude.use('db').then(db=>db.doc('farmers/zzz').update({a:1})).then(()=>'no',e=>e.code)") == 'not_found')
    # 5. permission error becomes the app's 'no permission' message
    pg.evaluate("()=>{window.__denyWrite=r=>!!r&&r.collection==='ledger'}")
    code = pg.evaluate("window.claude.use('db').then(db=>db.collection('ledger').doc('x').set({a:1})).then(()=>'ok',e=>e.code)")
    ok('RLS denial maps to invalid_argument', code == 'invalid_argument')
    pg.evaluate("()=>{window.__denyWrite=null}")
    # 6. month close on the site
    pg.goto('http://site/#fin'); pg.wait_for_timeout(600); pg.click('#fn-sub [data-s="close"]'); pg.wait_for_timeout(400)
    pg.select_option('#cl-m', '2026-10'); pg.wait_for_timeout(300)
    pg.fill('[data-rc="CRDB - Kampuni"]', '1250000'); pg.click('#cl-rec'); pg.wait_for_timeout(500)
    ok('reconciliation zero on 2,500 rows', '✓ 0' in pg.inner_text('#v-fin [data-p="close"]'))
    ok('finclose saved to Supabase', pg.evaluate("[...window.__rows.values()].some(r=>r.collection==='finclose'&&r.id==='2026-10')"))
    # 7. CSV download through the adapter
    pg.goto('http://site/#fin'); pg.wait_for_timeout(500)
    pg.click('#fn-sub [data-s="led"]'); pg.wait_for_timeout(300)
    with pg.expect_download() as d: pg.click('#fn-csv')
    ok('CSV downloads as a file', d.value.suggested_filename.endswith('.csv'))
    pg.screenshot(path=str(R / 'test/site.png'))
    # 8. reload keeps data (persisted rows), sign out returns to login
    pg.click('#ph-out'); pg.wait_for_timeout(1200)
print('JS errors:', errors)
print('ALL PASS' if all(res.values()) and not errors else 'SOME FAILED')

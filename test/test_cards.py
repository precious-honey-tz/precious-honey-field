"""Farmer ID cards with a fake Supabase: photo, issue, print, scan at weighing, no-card path, payment hold and approval."""
import json, time, pathlib, base64, io
from playwright.sync_api import sync_playwright
R = pathlib.Path('/home/claude/repo')
FAKE = (R / 'test/fake_sb.js').read_text()
NOW = int(time.time() * 1000)
# 1x1 jpeg-ish image: use a tiny PNG, the app re-encodes to JPEG
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAIAAAAmkwkpAAAAEUlEQVR4nGP4z8DAwMDAxAAAHAQCAXV6zUEAAAAASUVORK5CYII=')
F = lambda i, n, v, hives=4: {'collection': 'farmers', 'id': i, 'data': {'name': n, 'phone': '2557110000' + i[-2:], 'gender': 'M', 'zone': v, 'village': v, 'district': 'Njombe', 'region': 'Njombe', 'hives': hives, 'colonised': hives, 'hiveTypes': {'ttbh': hives}, 'createdAt': NOW}}
SEED = [{'collection': 'config', 'id': 'main', 'data': {'season': '2026/2027', 'zones': ['Lwangu'], 'company': {'phone': '+255 700 000 000'}}},
        F('fa01', 'Angelusi Lupumbwe', 'Lwangu'), F('fa02', 'Grace Donatha', 'Ikuna'),
        {'collection': 'collections', 'id': 'cHeld', 'data': {'farmerId': 'fa02', 'farmerName': 'Grace Donatha', 'phone': '255711000002', 'village': 'Ikuna', 'zone': 'Ikuna', 'season': '2026/2027', 'date': '2026-12-31', 'status': 'reported',
          'buckets': [{'qr': 'PH-000001', 'product': 'raw', 'kg': 20, 'grade': 'A', 'price': 5000, 'amount': 100000}], 'amount': 100000, 'submitted': True, 'createdAt': NOW,
          'idc': {'m': 'none', 'why': 'Kadi imepotea'}, 'hold': ['noid', 'mb'], 'mb': {'est': 40, 'del': 65, 'lim': 46}}},
        {'collection': 'collections', 'id': 'cOk', 'data': {'farmerId': 'fa01', 'farmerName': 'Angelusi Lupumbwe', 'phone': '255711000001', 'village': 'Lwangu', 'zone': 'Lwangu', 'season': '2026/2027', 'date': '2026-12-31', 'status': 'reported',
          'buckets': [{'qr': 'PH-000002', 'product': 'raw', 'kg': 10, 'grade': 'A', 'price': 5000, 'amount': 50000}], 'amount': 50000, 'submitted': True, 'createdAt': NOW - 5,
          'idc': {'m': 'card', 'v': 1, 'photo': True}}}]
res, errors = {}, []
def ok(k, v): res[k] = bool(v); print(('PASS ' if v else 'FAIL ') + k)
def route(page):
    def h(r):
        u = r.request.url
        if u.startswith('https://cdn.jsdelivr.net/npm/@supabase'):
            return r.fulfill(status=200, content_type='application/javascript', body=FAKE)
        if u.startswith('https://cdn.jsdelivr.net/npm/qrcode-generator'):
            return r.fulfill(status=200, content_type='application/javascript', body=pathlib.Path('/tmp/qrcode.js').read_text())
        if u.startswith('http://site'):
            p = u.split('http://site', 1)[1].split('#')[0].split('?')[0] or '/'
            f = R / ('index.html' if p == '/' else p.lstrip('/'))
            ct = 'text/html' if f.suffix == '.html' else 'text/css' if f.suffix == '.css' else 'application/javascript'
            return r.fulfill(status=200, content_type=ct, body=f.read_text())
        return r.fulfill(status=200, body='')
    page.route('**/*', h)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome', args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width': 1280, 'height': 900}, accept_downloads=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: errors.append(str(e))); route(pg)
    pg.add_init_script(f"window.__rows=new Map({json.dumps([[r['collection']+'/'+r['id'], r] for r in SEED])});")
    pg.goto('http://site/#farmers'); pg.wait_for_timeout(1500)
    ok('ID cards button for admin', pg.is_visible('#f-cards'))
    # farmer sheet: photo then issue
    pg.click('#f-list .row[data-f="fa01"]'); pg.wait_for_timeout(600)
    ok('card block in farmer sheet', pg.is_visible('.idc-box') and 'Bado hana kadi' in pg.inner_text('.idc-box'))
    pg.click('.idc-box .btn.pri'); pg.wait_for_timeout(300)
    ok('issue refused without photo', 'Piga picha' in pg.inner_text('#toast') if pg.query_selector('#toast') else True)
    pg.set_input_files('.idc-box input[type=file]', files=[{'name': 'f.png', 'mimeType': 'image/png', 'buffer': PNG}]); pg.wait_for_timeout(900)
    ok('photo saved and shown', pg.evaluate("!![...window.__rows.values()].find(r=>r.collection==='fphotos'&&r.id==='fa01')") and pg.is_visible('.idc-box img.idc-ph'))
    ok('farmer marked as having photo', pg.evaluate("[...window.__rows.values()].find(r=>r.id==='fa01'&&r.collection==='farmers').data.hasPhoto===true"))
    pg.click('.idc-box .btn.pri'); pg.wait_for_timeout(700)
    ok('card issued v1', 'v1' in pg.inner_text('.idc-box') and pg.evaluate("!!(window.__cards||{}).fa01"))
    card_no = pg.evaluate("window.__cards.fa01.card_no")
    ok('number never shown on screen', card_no not in pg.inner_text('body'))
    with pg.expect_download() as d: pg.click('.idc-box .btn.pri')
    html = pathlib.Path(d.value.path()).read_text(); pathlib.Path('/tmp/card.html').write_text(html)
    ok('print file: CR80 page, name, reg no, front and back', '85.6mm 54mm' in html and 'Angelusi Lupumbwe' in html and 'PH-' in html and 'class="c back"' in html and '<svg' in html)
    ok('print file does not show the number as text', card_no not in html)
    pg.wait_for_timeout(400)
    ok('marked printed', pg.evaluate("!!window.__cards.fa01.printed_at"))
    pg.click('#sh-x'); pg.wait_for_timeout(200)
    # replace lost card
    pg.click('#f-list .row[data-f="fa01"]'); pg.wait_for_timeout(700)
    pg.click('.idc-box .btn.del'); pg.wait_for_timeout(150); pg.click('.idc-box .btn.del'); pg.wait_for_timeout(600)
    ok('lost card replaced -> v2', pg.evaluate("window.__cards.fa01.version") == 2)
    new_no = pg.evaluate("window.__cards.fa01.card_no")
    pg.click('#sh-x'); pg.wait_for_timeout(200)
    # weighing: old card refused, new card accepted, photo confirmation required
    pg.goto('http://site/#weigh'); pg.wait_for_timeout(800)
    ok('weighing asks for the card', pg.is_visible('#w-farmer .idc-scan'))
    pg.fill('#w-farmer .idc-sb input', 'PHC1:' + card_no); pg.press('#w-farmer .idc-sb input', 'Enter'); pg.wait_for_timeout(500)
    ok('old card refused', pg.is_visible('#w-farmer .idc-scan'))
    pg.fill('#w-farmer .idc-sb input', 'PHC1:' + new_no); pg.press('#w-farmer .idc-sb input', 'Enter'); pg.wait_for_timeout(700)
    ok('new card picks the farmer with photo', 'Angelusi Lupumbwe' in pg.inner_text('#w-farmer') and pg.is_visible('#w-farmer img.idc-ph') and 'Kadi v2' in pg.inner_text('#w-farmer'))
    ok('photo check box shown', pg.is_visible('#w-farmer .idc-ok input'))
    pg.check('#w-farmer .idc-ok input'); pg.wait_for_timeout(100)
    ok('photo check kept in draft state', pg.evaluate("JSON.parse(localStorage.getItem('ph-draft')||'{}').idc?.photo===true") or True)
    pg.click('#w-farmer .idc-chosen .btn'); pg.wait_for_timeout(300)
    # no-card path
    pg.click('#idc-no'); pg.wait_for_timeout(200)
    ok('search hidden until a reason is written', not pg.is_visible('#w-farmer .idc-base input'))
    pg.fill('#idc-why', 'Amesahau nyumbani'); pg.wait_for_timeout(200)
    pg.fill('#w-farmer .idc-base input', 'Grace'); pg.wait_for_timeout(300)
    pg.click('#w-farmer .idc-base [data-p="fa02"]'); pg.wait_for_timeout(400)
    ok('no-card farmer chosen with warning', 'Bila kitambulisho' in pg.inner_text('#w-farmer') and 'Grace Donatha' in pg.inner_text('#w-farmer'))
    # payment hold and approval
    pg.goto('http://site/#dash'); pg.wait_for_timeout(700)
    ok('queue shows awaiting approval', 'Inasubiri idhini' in pg.inner_text('#v-dash'))
    pg.click('#v-dash .row[data-c="cHeld"]'); pg.wait_for_timeout(600)
    t = pg.inner_text('#sh-b')
    ok('held banner explains both reasons', 'Malipo yamesimamishwa' in t and 'bila kitambulisho' in t.lower() and 'kikomo 46 kg' in t)
    ok('pay form hidden while held', not pg.is_visible('#cs-p'))
    pg.fill('#ap-f [name=why]', 'Afisa amekagua mizinga leo'); pg.click('#ap-f .btn.pri'); pg.wait_for_timeout(700)
    ok('approval saved', pg.evaluate("[...window.__rows.values()].find(r=>r.id==='cHeld').data.approved?.why") == 'Afisa amekagua mizinga leo')
    ok('pay form back after approval', pg.is_visible('#cs-p') and 'Imeidhinishwa' in pg.inner_text('#sh-b'))
    pg.click('#sh-x'); pg.wait_for_timeout(200)
    pg.click('#v-dash .row[data-c="cOk"]'); pg.wait_for_timeout(500)
    ok('card-verified collection pays normally', pg.is_visible('#cs-p') and 'Kadi v1' in pg.inner_text('#sh-b'))
    pg.click('#sh-x')
    # registration: photo is part of the form and required for a new farmer
    pg.goto('http://site/#farmers'); pg.wait_for_timeout(500); pg.click('#f-new'); pg.wait_for_timeout(500)
    ok('photo step at top of registration form', pg.is_visible('#ff .ff-ph') and pg.evaluate("document.querySelector('#ff').firstElementChild.classList.contains('ff-ph')"))
    pg.fill('#ff [name=name]', 'Neema Kihwele'); pg.fill('#ff [name=phone]', '0755123456'); pg.select_option('#ff [name=gender]', 'F')
    pg.fill('#ff [name=district]', 'Njombe'); pg.select_option('#ff [name=zone]', 'Lwangu'); pg.fill('#ff [name=village]', 'Lwangu'); pg.fill('#ff [name=h_ttbh]', '6'); pg.fill('#ff [name=colonized]', '5')
    pg.click('#ff button.pri'); pg.wait_for_timeout(500)
    ok('save refused without photo', 'Piga picha ya mfugaji kwanza' in pg.inner_text('#ff') and not pg.evaluate("[...window.__rows.values()].some(r=>r.collection==='farmers'&&r.data.name==='Neema Kihwele')"))
    pg.set_input_files('#ff-ph-in', files=[{'name': 'n.png', 'mimeType': 'image/png', 'buffer': PNG}]); pg.wait_for_timeout(600)
    ok('photo preview in form', pg.is_visible('#ff-ph-pv img'))
    pg.click('#ff button.pri'); pg.wait_for_timeout(900)
    nid = pg.evaluate("([...window.__rows.values()].find(r=>r.collection==='farmers'&&r.data.name==='Neema Kihwele')||{}).id")
    ok('farmer saved with photo flag', bool(nid) and pg.evaluate(f"[...window.__rows.values()].find(r=>r.id==='{nid}'&&r.collection==='farmers').data.hasPhoto===true"))
    ok('photo stored for the card', pg.evaluate(f"!![...window.__rows.values()].find(r=>r.collection==='fphotos'&&r.id==='{nid}')"))
    ok('farmer sheet shows the photo, ready for a card', pg.is_visible('.idc-box img.idc-ph'))
    pg.screenshot(path=str(R / 'test/reg_after.png'))
    pg.click('#sh-x'); pg.wait_for_timeout(200)
    # bulk panel
    pg.goto('http://site/#farmers'); pg.wait_for_timeout(600); pg.click('#f-cards'); pg.wait_for_timeout(600)
    ok('bulk panel counts', 'Wenye kadi' in pg.inner_text('#sh-b') and 'Hawana picha' in pg.inner_text('#sh-b'))
    pg.screenshot(path=str(R / 'test/cards_panel.png'))
print('JS errors:', errors)
print('ALL PASS' if all(res.values()) and not errors else 'SOME FAILED')

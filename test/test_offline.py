"""Offline field work with a fake Supabase: cache, queue, offline card check, online-only payments, sync on reconnect."""
import json, time, pathlib, base64
from playwright.sync_api import sync_playwright
R = pathlib.Path('/home/claude/repo'); FAKE = (R / 'test/fake_sb.js').read_text()
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAIAAAAmkwkpAAAAEUlEQVR4nGP4z8DAwMDAxAAAHAQCAXV6zUEAAAAASUVORK5CYII=')
NOW = int(time.time() * 1000)
F = lambda i, n, v: {'collection': 'farmers', 'id': i, 'data': {'name': n, 'phone': '2557110000' + i[-2:], 'gender': 'M', 'zone': v, 'village': v, 'district': 'Njombe', 'region': 'Njombe', 'hives': 4, 'colonized': 4, 'hiveTypes': {'ttbh': 4}, 'hasPhoto': True, 'createdAt': NOW}}
SEED = [{'collection': 'config', 'id': 'main', 'data': {'season': '2026/2027', 'zones': ['Lwangu'], 'fin': {'accs': [{'name': 'CRDB - Kampuni', 'open': 0}]}}},
        F('fa01', 'Angelusi Lupumbwe', 'Lwangu'), {'collection': 'fphotos', 'id': 'fa01', 'data': {'img': 'data:image/png;base64,' + base64.b64encode(PNG).decode()}},
        {'collection': 'collections', 'id': 'c1', 'data': {'farmerId': 'fa01', 'farmerName': 'Angelusi Lupumbwe', 'village': 'Lwangu', 'zone': 'Lwangu', 'season': '2026/2027', 'date': '2026-12-31', 'status': 'reported',
          'buckets': [{'qr': 'PH-000001', 'product': 'raw', 'kg': 10, 'grade': 'A', 'price': 5000, 'amount': 50000}], 'amount': 50000, 'submitted': True, 'createdAt': NOW}}]
CARDS = {'fa01': {'card_no': 'K7M2Q9X4B8T3', 'version': 1, 'issued_at': '2026-12-31T10:00:00Z', 'printed_at': None}}
res, errors = {}, []
def ok(k, v): res[k] = bool(v); print(('PASS ' if v else 'FAIL ') + k)
def h(r):
    u = r.request.url
    if u.startswith('https://cdn.jsdelivr.net/npm/@supabase'): return r.fulfill(status=200, content_type='application/javascript', body=FAKE)
    if u.startswith('http://localhost:8765'):
        p = u.split('http://localhost:8765', 1)[1].split('#')[0] or '/'; f = R / ('index.html' if p == '/' else p.lstrip('/'))
        return r.fulfill(status=200, content_type='text/html' if f.suffix == '.html' else 'text/css' if f.suffix == '.css' else 'application/javascript', body=f.read_text())
    return r.fulfill(status=200, body='')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome', args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    ctx.add_init_script(f"window.__cards={json.dumps(CARDS)};window.__rows=new Map({json.dumps([[r['collection']+'/'+r['id'], r] for r in SEED])});")
    pg = ctx.new_page(); pg.on('pageerror', lambda e: errors.append(str(e))); ctx.route('**/*', h)
    pg.goto('http://localhost:8765/#dash'); pg.wait_for_timeout(2200)
    ok('online: no offline badge', not pg.is_visible('#ph-net'))
    # prepare for the field: open the panel and download the zone photos
    pg.evaluate("window.phOpenSync()"); pg.wait_for_timeout(300); pg.select_option('#ph-zone', 'Lwangu'); pg.click('#ph-sync-pnl [data-a="photos"]'); pg.wait_for_timeout(600)
    ok('zone photos downloaded', 'Picha 1 za Lwangu' in pg.inner_text('#ph-ph-msg')); pg.click('#ph-sync-pnl [data-x]')
    # go offline
    ctx.set_offline(True); pg.wait_for_timeout(400)
    ok('offline badge shows', pg.is_visible('#ph-net') and 'Offline' in pg.inner_text('#ph-net'))
    # register a farmer with a photo while offline
    pg.evaluate("location.hash='farmers'"); pg.wait_for_timeout(500); pg.click('#f-new'); pg.wait_for_timeout(400)
    pg.set_input_files('#ff-ph-in', files=[{'name': 'n.png', 'mimeType': 'image/png', 'buffer': PNG}]); pg.wait_for_timeout(400)
    pg.fill('#ff [name=name]', 'Neema Kihwele'); pg.fill('#ff [name=phone]', '0755123456'); pg.fill('#ff [name=district]', 'Njombe')
    pg.select_option('#ff [name=zone]', 'Lwangu'); pg.fill('#ff [name=village]', 'Lwangu'); pg.fill('#ff [name=h_ttbh]', '6'); pg.fill('#ff [name=colonized]', '5')
    pg.click('#ff button.pri'); pg.wait_for_timeout(900)
    ok('farmer saved on the phone while offline', 'Neema Kihwele' in pg.inner_text('#f-list') if pg.is_visible('#f-list') else pg.evaluate("[...window.__phCaches.farmers.map.values()].some(f=>f.name==='Neema Kihwele')"))
    ok('server has not received it yet', not pg.evaluate("[...window.__rows.values()].some(r=>r.collection==='farmers'&&r.data.name==='Neema Kihwele')"))
    n_pending = pg.evaluate("window.phSync.state().pending")
    ok(f'queued items: {n_pending}', n_pending >= 2)
    if pg.is_visible('#sh-x'): pg.click('#sh-x')
    # offline card check at weighing
    pg.evaluate("location.hash='weigh'"); pg.wait_for_timeout(500)
    pg.fill('#w-farmer .idc-sb input', 'PHC1:K7M2Q9X4B8T3'); pg.press('#w-farmer .idc-sb input', 'Enter'); pg.wait_for_timeout(700)
    ok('card verified offline from the hashed list', 'Angelusi Lupumbwe' in pg.inner_text('#w-farmer') and 'Kadi v1' in pg.inner_text('#w-farmer'))
    ok('photo available offline', pg.is_visible('#w-farmer img.idc-ph'))
    pg.click('#w-farmer .idc-chosen .btn'); pg.wait_for_timeout(200)
    pg.fill('#w-farmer .idc-sb input', 'PHC1:WRONGWRONG12'); pg.press('#w-farmer .idc-sb input', 'Enter'); pg.wait_for_timeout(500)
    ok('unknown card refused offline', pg.is_visible('#w-farmer .idc-scan'))
    # payment blocked offline
    pg.evaluate("location.hash='dash'"); pg.wait_for_timeout(500); pg.click('#v-dash .row[data-c="c1"]'); pg.wait_for_timeout(500)
    pg.select_option('#cs-p [name=acc]', 'CRDB - Kampuni'); pg.fill('#cs-p [name=r]', 'X1'); pg.click('#cs-p .btn.pri'); pg.wait_for_timeout(600)
    ok('paying is refused offline', not pg.evaluate("window.__phCaches.collections.map.get('c1').status==='paid'") and not pg.evaluate("[...window.__rows.values()].some(r=>r.collection==='ledger')"))
    pg.click('#sh-x')
    # the phone is closed and reopened, still offline: queue survives
    pending_before = pg.evaluate("window.phSync.state().pending"); pg.close()
    ctx.set_offline(False); pg2 = ctx.new_page(); pg2.on('pageerror', lambda e: errors.append(str(e)))
    pg2.goto('http://localhost:8765/#farmers'); pg2.wait_for_timeout(3500)
    ok('after reconnect the queue is sent', pg2.evaluate("window.phSync.state().pending") == 0)
    ok('server now has the farmer and photo', pg2.evaluate("[...window.__rows.values()].some(r=>r.collection==='farmers'&&r.data.name==='Neema Kihwele')") and pg2.evaluate("[...window.__rows.values()].filter(r=>r.collection==='fphotos').length") >= 2)
    ok('offline card scan reported', len(pg2.evaluate("window.__offScans||[]")) >= 1)
    ok('badge hidden when all sent', not pg2.is_visible('#ph-net'))
    pg2.click('#ph-user > button'); pg2.wait_for_timeout(200)
    ok('menu has the offline panel', pg2.is_visible('#ph-menu [data-a="sync"]'))
    pg2.click('#ph-menu [data-a="sync"]'); pg2.wait_for_timeout(300)
    ok('panel shows zone photo download', pg2.is_visible('#ph-zone') and 'Andaa kabla ya kwenda field' in pg2.inner_text('#ph-sync-pnl'))
    pg2.screenshot(path=str(R / 'test/offline_panel.png'))
print('JS errors:', errors)
print('ALL PASS' if all(res.values()) and not errors else 'SOME FAILED')

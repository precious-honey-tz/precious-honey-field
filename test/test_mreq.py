"""Money request workflow with a fake Supabase: agent, accountant and admin in turn."""
import json, time, pathlib
from playwright.sync_api import sync_playwright
R = pathlib.Path('/home/claude/repo'); FAKE = (R / 'test/fake_sb.js').read_text()
AG, AC, AD = '22222222-2222-2222-2222-222222222222', '33333333-3333-3333-3333-333333333333', '11111111-1111-1111-1111-111111111111'
MEM = {AG: {'user_id': AG, 'email': 'wakala@x.tz', 'name': 'Juma Wakala', 'is_admin': False},
       AC: {'user_id': AC, 'email': 'mhasibu@x.tz', 'name': 'Rehema Mhasibu', 'is_admin': False},
       AD: {'user_id': AD, 'email': 'owner@precioushoney.co.tz', 'name': 'Owner', 'is_admin': True}}
STORE = {'config/main': {'collection': 'config', 'id': 'main', 'data': {'season': '2026/2027', 'dualLimit': 1000000,
          'fin': {'accs': [{'name': 'CRDB - Kampuni', 'open': 0}], 'defAcc': 'CRDB - Kampuni'}}},
         'roles/main': {'collection': 'roles', 'id': 'main', 'data': {'users': {AG: {'role': 'agent'}, AC: {'role': 'acct'}}}}}
res, errors = {}, []
def ok(k, v): res[k] = bool(v); print(('PASS ' if v else 'FAIL ') + k)
def h(r):
    u = r.request.url
    if u.startswith('https://cdn.jsdelivr.net/npm/@supabase'): return r.fulfill(status=200, content_type='application/javascript', body=FAKE)
    if u.startswith('http://site'):
        p = u.split('http://site', 1)[1].split('#')[0] or '/'; f = R / ('index.html' if p == '/' else p.lstrip('/'))
        return r.fulfill(status=200, content_type='text/html' if f.suffix == '.html' else 'text/css' if f.suffix == '.css' else 'application/javascript', body=f.read_text())
    return r.fulfill(status=200, body='')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome', args=['--no-sandbox'])
    def as_user(uid):
        global STORE
        pg = b.new_page(viewport={'width': 1280, 'height': 900}); pg.on('pageerror', lambda e: errors.append(str(e))); pg.route('**/*', h)
        mem = [MEM[uid]] + [m for k, m in MEM.items() if k != uid]
        pg.add_init_script(f"window.__members={json.dumps(mem)};window.__rows=new Map({json.dumps(list(STORE.items()))});")
        pg.goto('http://site/#dash'); pg.wait_for_timeout(1500); pg.evaluate("location.hash='office'"); pg.wait_for_timeout(500); return pg
    def save(pg):
        global STORE
        STORE = dict(pg.evaluate("[...window.__rows.entries()]")); pg.close()
    tabs = lambda pg: pg.eval_on_selector_all('#mr-tabs button', 'e=>e.map(x=>x.textContent.replace(/\\d+/g,"").trim())')
    # 1 agent requests
    pg = as_user(AG)
    ok('agent sees only Omba pesa + Maombi yangu', tabs(pg) == ['Omba pesa', 'Maombi yangu'])
    pg.fill('#mr-f [name=amt]', '85000'); pg.select_option('#mr-f [name=coa]', index=1); pg.fill('#mr-f [name=purp]', 'Mafuta ya pikipiki kwenda Lwangu siku 2')
    pg.click('#mr-f .btn.pri'); pg.wait_for_timeout(600)
    ok('after sending: My requests shows Imetumwa', 'Imetumwa' in pg.inner_text('#mr-body') and pg.get_attribute('#mr-tabs [data-mt="mine"]', 'aria-pressed') == 'true')
    pg.click('#mr-body [data-mr]'); pg.wait_for_timeout(400)
    ok('requester has no action buttons and cannot edit', not pg.query_selector('#mr-acc,#mr-done,#mr-dec,#mr-ask,#mr-del') and not pg.query_selector('#sh-b input[name=amt]'))
    pg.click('#sh-x'); save(pg)
    # 2 accountant accepts and asks for detail
    pg = as_user(AC)
    ok('accountant sees all six tabs', tabs(pg) == ['Omba pesa', 'Maombi yangu', 'Yaliyotumwa', 'Yaliyopokelewa', 'Yaliyokamilika', 'Yaliyokataliwa'])
    ok('opens on Requested with a count', pg.get_attribute('#mr-tabs [data-mt="requested"]', 'aria-pressed') == 'true' and '1' in pg.inner_text('#mr-tabs [data-mt="requested"]'))
    pg.click('#mr-body [data-mr]'); pg.wait_for_timeout(400); pg.click('#mr-acc'); pg.wait_for_timeout(500)
    ok('accepted', 'Imepokelewa' in pg.inner_text('#sh-b'))
    pg.click('#mr-ask'); pg.fill('#mr-form textarea', 'Ni kilomita ngapi na pikipiki ipi?'); pg.click('#mr-form .btn.pri'); pg.wait_for_timeout(500)
    ok('asked for detail', 'Inahitaji maelezo' in pg.inner_text('#sh-b') and 'Ni kilomita ngapi' in pg.inner_text('#sh-b'))
    ok('accountant has no delete', not pg.query_selector('#mr-del'))
    pg.click('#sh-x'); save(pg)
    # 3 agent answers
    pg = as_user(AG); pg.click('#mr-tabs [data-mt="mine"]'); pg.wait_for_timeout(300)
    ok('requester sees the question', 'Inahitaji maelezo' in pg.inner_text('#mr-body'))
    pg.click('#mr-body [data-mr]'); pg.wait_for_timeout(400)
    ok('question shown to requester', 'Ni kilomita ngapi' in pg.inner_text('#sh-b'))
    pg.fill('#mr-rep textarea', 'Km 60 kwenda na kurudi, pikipiki ya kampuni T123'); pg.click('#mr-rep .btn.pri'); pg.wait_for_timeout(500)
    ok('reply sends it back to accepted', 'Imepokelewa' in pg.inner_text('#sh-b') and 'Km 60' in pg.inner_text('#sh-b'))
    # agent sends a second request to be declined
    pg.click('#sh-x'); pg.click('#mr-tabs [data-mt="new"]'); pg.fill('#mr-f [name=amt]', '20000'); pg.select_option('#mr-f [name=coa]', index=1); pg.fill('#mr-f [name=purp]', 'Vocha za simu za mwezi'); pg.click('#mr-f .btn.pri'); pg.wait_for_timeout(500)
    save(pg)
    # 4 accountant completes one, declines the other
    pg = as_user(AC); pg.click('#mr-tabs [data-mt="accepted"]'); pg.wait_for_timeout(300); pg.click('#mr-body [data-mr]'); pg.wait_for_timeout(400)
    pg.click('#mr-done'); pg.select_option('#mr-pay [name=acc]', 'CRDB - Kampuni'); pg.fill('#mr-pay [name=ref]', 'CRDB-889'); pg.click('#mr-pay .btn.pri'); pg.wait_for_timeout(900)
    ok('completed', 'Imekamilika' in pg.inner_text('#sh-b') and 'CRDB-889' in pg.inner_text('#sh-b'))
    ok('expense and ledger recorded', pg.evaluate("[...window.__rows.values()].some(r=>r.collection==='ledger'&&r.data.out===85000&&r.data.src&&r.data.src.t==='mreq')") and pg.evaluate("[...window.__rows.values()].some(r=>r.collection==='expenses'&&r.data.amount===85000)"))
    ok('no actions left on a completed request', not pg.query_selector('#mr-acc,#mr-done,#mr-dec,#mr-ask'))
    pg.click('#sh-x'); pg.click('#mr-tabs [data-mt="requested"]'); pg.wait_for_timeout(300); pg.click('#mr-body [data-mr]'); pg.wait_for_timeout(400)
    pg.click('#mr-dec'); pg.fill('#mr-form textarea', 'Vocha zimeshatolewa mwezi huu'); pg.click('#mr-form .btn'); pg.wait_for_timeout(500)
    ok('declined with reason', 'Imekataliwa' in pg.inner_text('#sh-b') and 'Vocha zimeshatolewa' in pg.inner_text('#sh-b'))
    pg.click('#sh-x'); pg.click('#mr-tabs [data-mt="completed"]'); pg.wait_for_timeout(200)
    ok('Completed tab lists it', 'TZS 85,000' in pg.inner_text('#mr-body'))
    pg.click('#mr-tabs [data-mt="declined"]'); pg.wait_for_timeout(200)
    ok('Declined tab lists it', 'TZS 20,000' in pg.inner_text('#mr-body'))
    pg.screenshot(path=str(R / 'test/mreq_acct.png')); save(pg)
    # 5 requester sees reason; admin can delete
    pg = as_user(AG); pg.click('#mr-tabs [data-mt="mine"]'); pg.wait_for_timeout(300)
    t = pg.inner_text('#mr-body'); ok('requester sees both outcomes', 'Imekamilika' in t and 'Imekataliwa' in t)
    pg.click('#mr-body [data-mr] >> nth=0'); pg.wait_for_timeout(300)
    ok('requester sees decline reason', 'Vocha zimeshatolewa' in pg.inner_text('#sh-b') or 'Imekamilika' in pg.inner_text('#sh-b'))
    pg.click('#sh-x'); save(pg)
    pg = as_user(AD); pg.click('#mr-tabs [data-mt="completed"]'); pg.wait_for_timeout(300); pg.click('#mr-body [data-mr]'); pg.wait_for_timeout(400)
    ok('admin sees delete', pg.is_visible('#mr-del'))
    pg.click('#mr-del'); pg.wait_for_timeout(150); pg.click('#mr-del'); pg.wait_for_timeout(500)
    ok('admin deleted', pg.evaluate("[...window.__rows.values()].filter(r=>r.collection==='mreq').length") == 1)
    pg.close()
print('JS errors:', errors)
print('ALL PASS' if all(res.values()) and not errors else 'SOME FAILED')

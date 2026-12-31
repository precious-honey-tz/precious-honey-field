"""New navigation, user menu, admin add-user and forced password change, with a fake Supabase."""
import json, time, pathlib
from playwright.sync_api import sync_playwright
R = pathlib.Path('/home/claude/repo')
FAKE = (R / 'test/fake_sb.js').read_text()
NOW = int(time.time() * 1000)
SEED = [{'collection': 'config', 'id': 'main', 'data': {'season': '2026/2027', 'prices': {'raw': {'A': 5000, 'B': 4200, 'C': 3200}, 'wax': 10000}, 'products': [], 'company': {'vat': 18}}},
        {'collection': 'farmers', 'id': 'f1', 'data': {'name': 'Angelusi Lupumbwe', 'phone': '255711000001', 'gender': 'M', 'zone': 'Lwangu', 'village': 'Lwangu', 'createdAt': NOW}}]
res, errors = {}, []
def ok(k, v): res[k] = bool(v); print(('PASS ' if v else 'FAIL ') + k)
def route(page):
    def h(r):
        u = r.request.url
        if u.startswith('https://cdn.jsdelivr.net/npm/@supabase'):
            return r.fulfill(status=200, content_type='application/javascript', body=FAKE)
        if u.startswith('http://site'):
            p = u.split('http://site', 1)[1].split('#')[0].split('?')[0] or '/'
            f = R / ('index.html' if p == '/' else p.lstrip('/'))
            ct = 'text/html' if f.suffix == '.html' else 'text/css' if f.suffix == '.css' else 'application/javascript'
            return r.fulfill(status=200, content_type=ct, body=f.read_text())
        return r.fulfill(status=200, body='')
    page.route('**/*', h)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome', args=['--no-sandbox'])
    def openp(w, h, hash='dash', must=False, mobile=False):
        ctx = b.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile, device_scale_factor=2 if mobile else 1)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: errors.append(str(e))); route(pg)
        pg.add_init_script(f"window.__mustChange={json.dumps(must)};window.__rows=new Map({json.dumps([[r['collection']+'/'+r['id'], r] for r in SEED])});")
        pg.goto('http://site/#' + hash); pg.wait_for_timeout(1400); return pg
    # desktop
    pg = openp(1366, 860)
    ok('sidebar visible on desktop', pg.is_visible('#tabs') and pg.evaluate("getComputedStyle(document.querySelector('#tabs')).position") == 'fixed')
    groups = pg.eval_on_selector_all('.ph-grp:not([hidden]) .gl', 'e=>e.map(x=>x.textContent)')
    ok(f'groups shown {groups}', groups == ['Wakulima', 'Ununuzi', 'Kiwanda', 'Mauzo', 'Fedha'])
    ok('group items hidden until opened', not pg.is_visible('button[data-v="weigh"]'))
    pg.click('.ph-grp[data-g="nun"] .ph-gh'); pg.wait_for_timeout(200)
    ok('opening Ununuzi shows its pages', pg.is_visible('button[data-v="weigh"]') and pg.is_visible('button[data-v="collections"]'))
    pg.click('button[data-v="weigh"]'); pg.wait_for_timeout(400)
    ok('page switches and title follows', pg.evaluate("location.hash") == '#weigh' and pg.inner_text('#ph-title') == 'Upimaji' and pg.inner_text('#ph-crumb').lower() == 'ununuzi')
    ok('app still marks current page', pg.get_attribute('button[data-v="weigh"]', 'aria-current') == 'page')
    ok('weighing view visible', pg.is_visible('#v-weigh'))
    pg.screenshot(path=str(R / 'test/ui_desktop.png'))
    # user menu
    pg.click('#ph-user > button'); pg.wait_for_timeout(200)
    ok('user menu shows name and email', 'Owner Mkuu' in pg.inner_text('#ph-menu') and 'owner@precioushoney.co.tz' in pg.inner_text('#ph-menu'))
    pg.click('#ph-menu [data-a="pw"]'); pg.wait_for_timeout(200)
    pg.fill('.ph-dlg [name=a]', 'mpya12345'); pg.fill('.ph-dlg [name=b]', 'tofauti123'); pg.click('.ph-dlg .btn.pri'); pg.wait_for_timeout(200)
    ok('password mismatch caught', 'hayalingani' in pg.inner_text('.ph-dlg'))
    pg.fill('.ph-dlg [name=b]', 'mpya12345'); pg.click('.ph-dlg .btn.pri'); pg.wait_for_timeout(300)
    ok('own password change sent', pg.evaluate('window.__updated && window.__updated.password') == 'mpya12345')
    pg.wait_for_timeout(1600)
    # admin adds a user in settings
    pg.goto('http://site/#setup'); pg.wait_for_timeout(1500)
    ok('add-user card shown to admin', pg.is_visible('#ph-users #ph-add'))
    pg.fill('#ph-add [name=name]', 'Grace Donatha'); pg.fill('#ph-add [name=email]', 'grace@example.com')
    pw = pg.input_value('#ph-add [name=pw]'); ok('temporary password generated', len(pw) == 10)
    pg.select_option('#ph-add [name=role]', 'agent'); pg.click('#ph-add .btn.pri'); pg.wait_for_timeout(800)
    inv = pg.evaluate("window.__invokes.filter(x=>x.body.action==='create')")
    ok('create request sent with role', inv and inv[-1]['body']['role'] == 'agent' and inv[-1]['body']['email'] == 'grace@example.com' and inv[-1]['body']['admin'] is False)
    t = pg.inner_text('#ph-add-msg')
    ok('share message has link, email, password', 'http://site' in t and 'grace@example.com' in t and pw in t)
    ok('new user listed', 'Grace Donatha' in pg.inner_text('#ph-users .ulist'))
    pg.fill('#ph-add [name=name]', 'Owner'); pg.fill('#ph-add [name=email]', 'owner@precioushoney.co.tz'); pg.click('#ph-add .btn.pri'); pg.wait_for_timeout(600)
    ok('duplicate email message shown', 'tayari ina akaunti' in pg.inner_text('#ph-add-msg'))
    pg.click('#ph-users [data-reset]'); pg.wait_for_timeout(200); pg.click('.ph-dlg .btn.pri'); pg.wait_for_timeout(400)
    ok('reset password request sent', pg.evaluate("window.__invokes.some(x=>x.body.action==='reset' && x.body.password.length===10)"))
    pg.screenshot(path=str(R / 'test/ui_users.png'), full_page=False)
    # phone
    m = openp(390, 844, mobile=True)
    ok('sidebar hidden on phone', m.evaluate("document.querySelector('#tabs').getBoundingClientRect().right") <= 1)
    m.click('#ph-burger'); m.wait_for_timeout(350)
    ok('menu slides in', m.evaluate("document.querySelector('#tabs').getBoundingClientRect().left") >= -1)
    m.screenshot(path=str(R / 'test/ui_phone_menu.png'))
    m.click('.ph-grp[data-g="wak"] .ph-gh'); m.wait_for_timeout(150); m.click('button[data-v="farmers"]'); m.wait_for_timeout(450)
    ok('tapping a page closes the menu', not m.evaluate("document.body.classList.contains('ph-nav')") and m.evaluate("location.hash") == '#farmers')
    ok('no sideways scroll on phone', m.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"))
    m.screenshot(path=str(R / 'test/ui_phone.png'))
    # forced password change on first sign-in
    f = openp(390, 844, must=True, mobile=True)
    ok('temporary password asks for new one', f.is_visible('#ph-auth') and 'nenosiri la muda' in f.inner_text('#ph-auth'))
    f.fill('#ph-auth [name=pw]', 'nenosirilangu'); f.click('#ph-auth button'); f.wait_for_timeout(400)
    ok('new password clears the flag', f.evaluate("window.__updated && window.__updated.data && window.__updated.data.must_change") is False)
print('JS errors:', errors)
print('ALL PASS' if all(res.values()) and not errors else 'SOME FAILED')

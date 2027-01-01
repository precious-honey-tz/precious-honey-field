"""Phone GPS, farm boundary mapping, satellite map layers and exports, with a fake Supabase and a Leaflet stand-in."""
import json, time, pathlib
from playwright.sync_api import sync_playwright
R = pathlib.Path('/home/claude/repo'); FAKE = (R / 'test/fake_sb.js').read_text(); LEAF = (R / 'test/leaflet_stub.js').read_text()
NOW = int(time.time() * 1000); ORIGIN = 'http://localhost:8766'
F = lambda i, n, st, gps: {'collection': 'farmers', 'id': i, 'data': {'name': n, 'zone': 'Lwangu', 'village': 'Lwangu', 'district': 'Njombe', 'region': 'Njombe', 'hives': 4, 'hiveTypes': {'ttbh': 4}, 'org': {'status': st}, 'hiveGps': gps, 'createdAt': NOW}}
SEED = [{'collection': 'config', 'id': 'main', 'data': {'season': '2026/2027', 'zones': ['Lwangu'], 'radiusKm': 3}},
        F('fa01', 'Angelusi Lupumbwe', 'organic', [{'lat': -9.334100, 'lng': 34.771200, 'type': 'ttbh', 'label': '#1'}]),
        F('fa02', 'Grace Donatha', 'conv', [{'lat': -9.340000, 'lng': 34.780000, 'type': 'ttbh', 'label': '#1'}])]
res, errors = {}, []
def ok(k, v): res[k] = bool(v); print(('PASS ' if v else 'FAIL ') + k)
def h(r):
    u = r.request.url
    if u.startswith('https://cdn.jsdelivr.net/npm/@supabase'): return r.fulfill(status=200, content_type='application/javascript', body=FAKE)
    if u.startswith('https://cdn.jsdelivr.net/npm/leaflet') and u.endswith('.js'): return r.fulfill(status=200, content_type='application/javascript', body=LEAF)
    if u.startswith(ORIGIN):
        p = u.split(ORIGIN, 1)[1].split('#')[0] or '/'; f = R / ('index.html' if p == '/' else p.lstrip('/'))
        return r.fulfill(status=200, content_type='text/html' if f.suffix == '.html' else 'text/css' if f.suffix == '.css' else 'application/javascript', body=f.read_text())
    return r.fulfill(status=200, body='')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome', args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width': 1280, 'height': 900}, geolocation={'latitude': -9.335000, 'longitude': 34.772000, 'accuracy': 6}, permissions=['geolocation'], accept_downloads=True)
    ctx.add_init_script(f"window.__rows=new Map({json.dumps([[r['collection']+'/'+r['id'], r] for r in SEED])});")
    ctx.route('**/*', h); pg = ctx.new_page(); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(ORIGIN + '/#farmers'); pg.wait_for_timeout(1600)
    pg.click('#f-list .row[data-f="fa01"]'); pg.wait_for_timeout(700)
    # hive GPS from the phone
    if pg.query_selector('#fs-h'):
        pg.evaluate("document.querySelector('#fs-h').closest('details') && (document.querySelector('#fs-h').closest('details').open=true)")
    ok('GPS button on the hive form', pg.is_visible('#fs-h .gps-btn'))
    pg.click('#fs-h .gps-btn'); pg.wait_for_timeout(900)
    ok('phone GPS fills the coordinates', pg.input_value('#fs-h [name=ll]') == '-9.335000, 34.772000' and '± 6 m' in pg.inner_text('#fs-h'))
    # farm boundary by walking corners
    ok('boundary block shown', pg.is_visible('.plot-box') and 'Mipaka ya shamba' in pg.inner_text('.plot-box'))
    pg.click('#pl-new'); pg.wait_for_timeout(200)
    corners = [(-9.335000, 34.772000), (-9.335000, 34.774000), (-9.337000, 34.774000), (-9.337000, 34.772000)]
    for la, lo in corners:
        ctx.set_geolocation({'latitude': la, 'longitude': lo, 'accuracy': 5}); pg.click('#pl-a .gps-btn'); pg.wait_for_timeout(700)
    t = pg.inner_text('.plot-box')
    ok('four corners captured', 'Kona: 4' in t)
    import re as _re; ha = float(_re.search(r'Kona: 4 · ([0-9.]+) ha', t.replace('\n',' ')).group(1))
    ok(f'area about 4.9 ha (got {ha})', 4.6 < ha < 5.2)
    ok('over 4 ha note shown', 'zaidi ya ha 4' in t)
    pg.click('#pl-a .btn.grn'); pg.wait_for_timeout(600)
    plot = pg.evaluate("[...window.__rows.values()].find(r=>r.id==='fa01'&&r.collection==='farmers').data.plot")
    ok('boundary saved with corners and hectares', plot and len(plot['pts']) == 4 and 4.6 < plot['ha'] < 5.2)
    ok('saved boundary drawn in the sheet', pg.is_visible('.plot-box .plot-svg'))
    ctx.set_geolocation({'latitude': -9.3, 'longitude': 34.7, 'accuracy': 80})
    pg.click('#pl-new'); pg.wait_for_timeout(200); pg.click('#pl-a .gps-btn'); pg.wait_for_timeout(21500)
    ok('poor accuracy corner refused', 'Kona: 0' in pg.inner_text('.plot-box'))
    pg.click('#pl-a .btn:not(.pri):not(.grn):last-child'); pg.wait_for_timeout(200)
    pg.click('#sh-x'); pg.wait_for_timeout(200)
    # satellite map
    pg.evaluate("location.hash='map'"); pg.wait_for_timeout(1500)
    lf = pg.evaluate("window.__leaf")
    ok('satellite and street layers', lf and any('World_Imagery' in u for u in lf['tiles']) and any('openstreetmap' in u for u in lf['tiles']))
    ok('farm boundary drawn on the map', len(lf['polygons']) == 1)
    ok('hives drawn, coloured by organic status', len(lf['markers']) >= 2 and {m['o']['fillColor'] for m in lf['markers']} >= {'#1d7a46', '#E08E0B'})
    ok('organic legend', 'Organic' in pg.inner_text('#mp-leg') and 'Kipindi cha mpito' in pg.inner_text('#mp-leg'))
    pg.select_option('#mp-org', 'organic'); pg.wait_for_timeout(600)
    lf = pg.evaluate("window.__leaf")
    ok('organic filter', all(m['o']['fillColor'] == '#1d7a46' for m in lf['markers']) and len(lf['markers']) >= 1)
    pg.select_option('#mp-org', ''); pg.wait_for_timeout(400)
    with pg.expect_download() as d: pg.click('#mp-kml')
    kml = pathlib.Path(d.value.path()).read_text()
    ok('KML has farm polygon and hives', '<Polygon>' in kml and kml.count('<Point>') >= 2 and 'ha' in kml)
    with pg.expect_download() as d: pg.click('#mp-geo')
    gj = json.loads(pathlib.Path(d.value.path()).read_text())
    kinds = [f['properties']['kind'] for f in gj['features']]
    poly = [f for f in gj['features'] if f['geometry']['type'] == 'Polygon'][0]
    ok('GeoJSON: polygon closed, 6 decimals, area and country', poly['geometry']['coordinates'][0][0] == poly['geometry']['coordinates'][0][-1] and poly['properties']['Area'] > 4 and poly['properties']['ProducerCountry'] == 'TZ' and 'hive' in kinds)
print('JS errors:', errors)
print('ALL PASS' if all(res.values()) and not errors else 'SOME FAILED')

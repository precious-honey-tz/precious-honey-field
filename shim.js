/* Precious Honey Field: Supabase adapter.
   The app was written against window.claude.use('db' | 'user' | 'downloads').
   This file gives it the same API backed by Supabase (table public.store),
   plus an email + password sign-in screen. */
(() => {
  const C = window.PH_CONFIG;
  const sb = window.supabase.createClient(C.supabaseUrl, C.supabaseKey, { auth: { persistSession: true, autoRefreshToken: true } });
  window.__sb = sb;
  const PAGE = 1000;
  const err = (code, msg) => Object.assign(new Error(msg || code), { code });
  const mapErr = e => {
    if (!e) return err('unknown');
    const m = (e.message || '') + ' ' + (e.code || '');
    if (/row-level security|42501|permission/i.test(m)) return err('invalid_argument', 'permission denied');
    if (/fetch|network|Failed to fetch|timeout/i.test(m)) return err('unavailable', m);
    return err('unknown', m);
  };
  const clone = d => JSON.parse(JSON.stringify(d === undefined ? null : d));

  /* ---------- sign-in screen ---------- */
  let session = null, ready;
  const signedIn = new Promise(r => (ready = r));
  const css = `#ph-auth{position:fixed;inset:0;z-index:99999;background:#fdf0d5;display:flex;align-items:center;justify-content:center;font:16px system-ui,sans-serif;color:#1f3a2c}
#ph-auth form{background:#fff;border-radius:14px;padding:26px;width:min(380px,92vw);box-shadow:0 8px 30px rgba(0,0,0,.12);display:grid;gap:12px}
#ph-auth h1{font-size:20px;margin:0}#ph-auth p{margin:0;font-size:14px;color:#555}
#ph-auth input{padding:12px;border:1px solid #d9c9a3;border-radius:10px;font-size:16px}
#ph-auth button{padding:12px;border:0;border-radius:10px;background:#1f3a2c;color:#fff;font-size:16px;font-weight:600;cursor:pointer}
#ph-auth .lnk{background:none;color:#1f3a2c;text-decoration:underline;padding:4px;font-weight:400}
#ph-auth .msg{font-size:14px;min-height:18px}#ph-auth .bad{color:#b42318}
#ph-out{position:fixed;right:10px;bottom:10px;z-index:9999;font:13px system-ui;background:#fff;border:1px solid #d9c9a3;border-radius:8px;padding:6px 10px;cursor:pointer}`;
  let mustChange = false;
  const needsChange = s => !!(s && s.user && s.user.user_metadata && s.user.user_metadata.must_change);
  function screen(mode) {
    let box = document.getElementById('ph-auth');
    if (!box) { box = document.createElement('div'); box.id = 'ph-auth'; document.body.appendChild(box); }
    const up = mode === 'up', reset = mode === 'reset', newpw = mode === 'newpw';
    box.innerHTML = `<form autocomplete="on">
      <h1>Precious Honey Field</h1>
      <p>${newpw ? (mustChange ? 'Karibu. Admin amekupa nenosiri la muda. Weka nenosiri lako jipya ili uendelee.' : 'Weka nenosiri jipya') : reset ? 'Tutakutumia kiungo cha kubadilisha nenosiri' : up ? 'Fungua akaunti. Admin atakupa nafasi yako.' : 'Ingia kwa barua pepe na nenosiri'}</p>
      ${up ? '<input name="name" placeholder="Jina kamili" required>' : ''}
      ${newpw ? '' : '<input name="email" type="email" placeholder="Barua pepe" autocomplete="email" required>'}
      ${reset ? '' : `<input name="pw" type="password" placeholder="Nenosiri (herufi 8 au zaidi)" minlength="8" autocomplete="${up || newpw ? 'new-password' : 'current-password'}" required>`}
      <button>${newpw ? 'Hifadhi nenosiri' : reset ? 'Tuma kiungo' : up ? 'Fungua akaunti' : 'Ingia'}</button>
      <div class="msg"></div>
      ${newpw ? '' : up || reset ? '<button type="button" class="lnk" data-m="in">Nina akaunti, nataka kuingia</button>'
        : '<button type="button" class="lnk" data-m="up">Sina akaunti, nataka kufungua</button><button type="button" class="lnk" data-m="reset">Nimesahau nenosiri</button>'}
    </form>`;
    const f = box.querySelector('form'), msg = box.querySelector('.msg');
    const say = (t, bad) => { msg.textContent = t; msg.className = 'msg' + (bad ? ' bad' : ''); };
    box.querySelectorAll('[data-m]').forEach(b => b.addEventListener('click', () => screen(b.dataset.m)));
    f.addEventListener('submit', async e => {
      e.preventDefault(); const E = f.elements; say('Subiri...');
      try {
        if (newpw) { const { error } = await sb.auth.updateUser({ password: E.pw.value, data: { must_change: false } }); if (error) throw error; history.replaceState(null, '', location.pathname); say('Nenosiri limebadilishwa.'); setTimeout(() => location.reload(), 800); return; }
        if (reset) { const { error } = await sb.auth.resetPasswordForEmail(E.email.value.trim(), { redirectTo: location.origin + location.pathname }); if (error) throw error; say('Angalia barua pepe yako.'); return; }
        if (up) {
          const { data, error } = await sb.auth.signUp({ email: E.email.value.trim(), password: E.pw.value, options: { data: { name: E.name.value.trim() }, emailRedirectTo: location.origin + location.pathname } });
          if (error) throw error;
          if (data.user && Array.isArray(data.user.identities) && data.user.identities.length === 0) { say('Akaunti ya barua pepe hii tayari ipo. Bonyeza "Nina akaunti" uingie, au "Nimesahau nenosiri".', true); return; }
          if (!data.session) { say('Tumekutumia barua pepe. Bofya kiungo kilichomo, kisha ingia.'); return; }
        } else {
          const { error } = await sb.auth.signInWithPassword({ email: E.email.value.trim(), password: E.pw.value });
          if (error) throw error;
        }
      } catch (x) { say(/Invalid login/i.test(x.message) ? 'Barua pepe au nenosiri si sahihi.' : /confirm/i.test(x.message) ? 'Thibitisha barua pepe yako kwanza.' : x.message, true); }
    });
  }
  function done(s) {
    session = s; const box = document.getElementById('ph-auth'); if (box) box.remove();
    if (!document.getElementById('ph-out') && !window.PH_UI) {
      const b = document.createElement('button'); b.id = 'ph-out'; b.type = 'button'; b.textContent = 'Toka (' + (s.user.email || '') + ')';
      b.addEventListener('click', async () => { await sb.auth.signOut(); location.reload(); }); document.body.appendChild(b);
    }
    ready(s);
  }
  const start = () => {
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    sb.auth.onAuthStateChange((ev, s) => {
      if (ev === 'PASSWORD_RECOVERY') { screen('newpw'); return; }
      if (s && !session && needsChange(s)) { mustChange = true; screen('newpw'); return; }
      if (s && !session) done(s);
      if (!s && session) location.reload();
    });
    sb.auth.getSession().then(({ data }) => { if (data.session) { if (needsChange(data.session)) { mustChange = true; screen('newpw'); } else if (!/type=recovery/.test(location.hash)) done(data.session); } else screen('in'); });
  };
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);

  /* ---------- realtime cache per collection ---------- */
  const caches = window.__phCaches = {}; // name -> {map: Map(id -> data), loaded: Promise, subs: Set(fn)}
  async function loadAll(name) {
    const map = new Map();
    for (let from = 0; ; from += PAGE) {
      const { data, error } = await sb.from('store').select('id,data').eq('collection', name).order('id').range(from, from + PAGE - 1);
      if (error) throw mapErr(error);
      data.forEach(r => map.set(r.id, r.data));
      if (data.length < PAGE) break;
    }
    return map;
  }
  let channel = null;
  function ensureChannel() {
    if (channel) return;
    channel = sb.channel('store-all').on('postgres_changes', { event: '*', schema: 'public', table: 'store' }, p => {
      const row = p.eventType === 'DELETE' ? p.old : p.new; if (!row || !row.collection) return;
      const c = caches[row.collection]; if (!c || !c.map) return;
      if (p.eventType === 'DELETE') c.map.delete(row.id); else c.map.set(row.id, row.data);
      emit(row.collection, row.id);
    }).subscribe(st => { if (st === 'SUBSCRIBED') Object.keys(caches).forEach(n => refresh(n)); });
  }
  async function refresh(name) { const c = caches[name]; if (!c) return; try { c.map = await loadAll(name); emit(name); } catch (e) { c.subs.forEach(s => s.onErr && s.onErr(e)); } }
  function cache(name) {
    if (!caches[name]) {
      const c = caches[name] = { map: null, subs: new Set() };
      c.loaded = loadAll(name).then(m => { c.map = m; return m; });
      ensureChannel();
    }
    return caches[name];
  }
  const pending = {};
  function emit(name, id) {
    if (pending[name]) { if (id === undefined) pending[name].all = true; else pending[name].ids.add(id); return; }
    pending[name] = { all: id === undefined, ids: new Set(id === undefined ? [] : [id]) };
    setTimeout(() => { const pn = pending[name]; delete pending[name]; const c = caches[name]; if (!c) return;
      c.subs.forEach(s => { if (s.doc && !pn.all && !pn.ids.has(s.doc)) return; s.fire(); }); }, 30);
  }
  const snapDoc = (name, id, c) => { const v = c.map && c.map.get(id); return { id, exists: v !== undefined, data: () => v === undefined ? undefined : clone(v), metadata: { fromCache: false } }; };
  const snapCol = (name, c, q) => {
    let ids = [...(c.map ? c.map.keys() : [])];
    let docs = ids.map(id => snapDoc(name, id, c));
    if (q.ord) { const [f, dir] = q.ord; docs.sort((a, b) => { const x = (a.data() || {})[f], y = (b.data() || {})[f]; return (x > y ? 1 : x < y ? -1 : 0) * (dir === 'desc' ? -1 : 1); }); }
    if (q.lim) docs = docs.slice(0, q.lim);
    return { docs, size: docs.length, empty: !docs.length, metadata: { fromCache: false } };
  };
  function local(name, id, v) { const c = caches[name]; if (c && c.map) { if (v === undefined) c.map.delete(id); else c.map.set(id, clone(v)); emit(name, id); } }

  /* ---------- db API ---------- */
  const docRef = (name, id) => ({
    id,
    async set(d) { const { error } = await sb.from('store').upsert({ collection: name, id, data: clone(d) }); if (error) throw mapErr(error); local(name, id, d); },
    async update(d) {
      const { data, error } = await sb.rpc('store_merge', { p_collection: name, p_id: id, p_patch: clone(d) });
      if (error) throw mapErr(error); if (!data) throw err('not_found');
      const c = caches[name]; if (c && c.map) local(name, id, { ...(c.map.get(id) || {}), ...clone(d) });
    },
    async delete() { const { error } = await sb.from('store').delete().eq('collection', name).eq('id', id); if (error) throw mapErr(error); local(name, id, undefined); },
    async get() { const { data, error } = await sb.from('store').select('data').eq('collection', name).eq('id', id).maybeSingle(); if (error) throw mapErr(error);
      return { id, exists: !!data, data: () => data ? clone(data.data) : undefined, metadata: { fromCache: false } }; },
    onSnapshot(cb, onErr) {
      const c = cache(name), s = { doc: id, fire: () => cb(snapDoc(name, id, c)), onErr };
      c.subs.add(s); c.loaded.then(() => s.fire(), e => onErr && onErr(mapErr(e)));
      return () => c.subs.delete(s);
    }
  });
  const colRef = (name, q = {}) => ({
    doc: id => docRef(name, id),
    orderBy: (f, dir) => colRef(name, { ...q, ord: [f, dir || 'asc'] }),
    limit: n => colRef(name, { ...q, lim: n }),
    where: () => colRef(name, q),
    async add(d) { const id = 'a' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8); await docRef(name, id).set(d); return { id }; },
    async get() { const c = cache(name); await c.loaded; return snapCol(name, c, q); },
    onSnapshot(cb, onErr) {
      const c = cache(name), s = { fire: () => cb(snapCol(name, c, q)), onErr };
      c.subs.add(s); c.loaded.then(() => s.fire(), e => onErr && onErr(mapErr(e)));
      return () => c.subs.delete(s);
    }
  });
  const db = { collection: n => colRef(n), doc: p => { const [n, ...rest] = p.split('/'); return docRef(n, rest.join('/')); } };

  /* ---------- user API ---------- */
  let meRow = null;
  async function member() {
    if (meRow) return meRow;
    const { data } = await sb.from('members').select('*').eq('user_id', session.user.id).maybeSingle();
    meRow = data || { user_id: session.user.id, email: session.user.email, name: '', is_admin: false }; return meRow;
  }
  const user = {
    id: async () => session.user.id,
    canEdit: async () => !!(await member()).is_admin,
    can: async () => true,
    profile: async () => { const m = await member(); return { id: m.user_id, name: m.name || m.email }; },
    get: async () => { const m = await member(); return { id: m.user_id, name: m.name || m.email }; },
    profiles: async ids => {
      const { data } = await sb.from('members').select('user_id,name,email').in('user_id', ids.filter(i => /^[0-9a-f-]{36}$/i.test(i)));
      const o = {}; (data || []).forEach(r => { o[r.user_id] = { name: r.name || r.email }; }); return o;
    },
    names: async ids => user.profiles(ids),
    search: async q => {
      const s = q.replace(/[%,()]/g, ' ').trim();
      const { data } = await sb.from('members').select('user_id,name,email').or(`name.ilike.%${s}%,email.ilike.%${s}%`).limit(8);
      return (data || []).map(r => ({ id: r.user_id, name: (r.name || r.email) + (r.name ? ' · ' + r.email : '') }));
    }
  };

  /* ---------- downloads ---------- */
  const downloads = {
    save: async ({ filename, data, mime }) => {
      const blob = data instanceof Blob ? data : new Blob([data], { type: mime || (/\.csv$/i.test(filename) ? 'text/csv;charset=utf-8' : /\.html?$/i.test(filename) ? 'text/html;charset=utf-8' : 'application/octet-stream') });
      const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = filename; document.body.appendChild(a); a.click();
      setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
    }
  };

  /* ---------- admin user management (Edge Function admin-users) ---------- */
  window.phAdmin = async body => {
    const { data, error } = await sb.functions.invoke('admin-users', { body });
    if (error) { let m = error.message; try { const j = await error.context.json(); if (j && j.error) m = j.error; } catch (_) {} throw new Error(m); }
    return data;
  };
  /* ---------- farmer ID cards (tables farmer_cards and card_scans, functions in the database) ---------- */
  const one = async (fn, args) => { const { data, error } = await sb.rpc(fn, args); if (error) throw new Error(error.message || 'rpc'); return data; };
  window.phCards = {
    verify: async (token, method) => { const d = await one('verify_card', { p_token: String(token || ''), p_method: method === 'typed' ? 'typed' : 'qr' }); return (d && d[0]) || null; },
    issue: async fid => { const d = await one('issue_card', { p_farmer_id: fid }); return (d && d[0]) || null; },
    status: async () => (await one('card_status', {})) || [],
    numbers: async ids => { const { data, error } = await sb.from('farmer_cards').select('farmer_id,card_no,version,issued_at').in('farmer_id', ids); if (error) throw new Error(error.message); return data || []; },
    markPrinted: async ids => one('mark_cards_printed', { p_ids: ids })
  };
  window.phChangePassword = async pw => { const { error } = await sb.auth.updateUser({ password: pw, data: { must_change: false } }); if (error) throw error; };
  window.phSignOut = async () => { await sb.auth.signOut(); location.reload(); };
  window.phSession = () => session;

  window.claude = { use: async n => { await signedIn; return n === 'db' ? db : n === 'user' ? user : n === 'downloads' ? downloads : null; } };
})();

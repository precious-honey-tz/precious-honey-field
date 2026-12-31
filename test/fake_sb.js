// In-browser stand-in for supabase-js, for local tests only. Data lives in window.__rows.
(() => {
  const rows = window.__rows = window.__rows || new Map(); // key collection/id -> {collection,id,data}
  const members = window.__members = window.__members || [{ user_id: '11111111-1111-1111-1111-111111111111', email: 'owner@precioushoney.co.tz', name: 'Owner', is_admin: true }];
  const listeners = [];
  const fire = (eventType, nw, old) => setTimeout(() => listeners.forEach(cb => cb({ eventType, new: nw || {}, old: old || {} })), 5);
  window.__sbWrites = 0;
  const NET = () => navigator.onLine ? null : { message: 'TypeError: Failed to fetch' };
  function q(table) {
    const st = { table, f: [], ord: null, rng: null, ins: null, lim: null };
    const run = async () => {
      if (NET()) return { data: null, error: NET() };
      if (table === 'farmer_cards') { const C = window.__cards || {}; const ids = (st.f.find(x => x[2] === 'in') || [, Object.keys(C)])[1]; return { data: ids.filter(i => C[i]).map(i => ({ farmer_id: i, ...C[i] })), error: null }; }
      if (table === 'members') {
        let d = members.filter(m => st.f.every(([k, v, op]) => op === 'in' ? v.includes(m[k]) : op === 'or' ? (m.name + m.email).toLowerCase().includes(v) : m[k] === v));
        if (st.single) return { data: d[0] || null, error: null };
        return { data: d.slice(0, st.lim || 999), error: null };
      }
      let d = [...rows.values()].filter(r => st.f.every(([k, v, op]) => op === 'in' ? v.includes(r[k]) : r[k] === v));
      if (st.ord) d.sort((a, b) => (a[st.ord] > b[st.ord] ? 1 : -1));
      if (st.rng) d = d.slice(st.rng[0], st.rng[1] + 1);
      if (st.del) { d.forEach(r => { rows.delete(r.collection + '/' + r.id); fire('DELETE', null, r); }); window.__sbWrites++; return { data: null, error: null }; }
      const out = d.map(r => JSON.parse(JSON.stringify(r)));
      if (st.single) return { data: out[0] || null, error: null };
      return { data: out, error: null };
    };
    const api = {
      select() { return api; }, eq(k, v) { st.f.push([k, v]); return api; }, in(k, v) { st.f.push([k, v, 'in']); return api; },
      or(s) { st.f.push(['x', (s.match(/ilike\.%(.*?)%/) || [, ''])[1].trim().toLowerCase(), 'or']); return api; },
      order(k) { st.ord = k; return api; }, range(a, b) { st.rng = [a, b]; return api; }, limit(n) { st.lim = n; return api; },
      maybeSingle() { st.single = true; return run(); },
      delete() { st.del = true; return api; },
      async upsert(r) { if (NET()) return { error: NET() }; if (window.__denyWrite && window.__denyWrite(r)) return { error: { message: 'new row violates row-level security policy', code: '42501' } };
        const k = r.collection + '/' + r.id, ex = rows.has(k); rows.set(k, JSON.parse(JSON.stringify(r))); window.__sbWrites++; fire(ex ? 'UPDATE' : 'INSERT', r); return { error: null }; },
      then(res, rej) { return run().then(res, rej); }
    };
    return api;
  }
  const sess = { user: { id: members[0].user_id, email: members[0].email, user_metadata: { name: 'Owner Mkuu', must_change: !!window.__mustChange } } };
  window.__invokes = [];
  window.supabase = { createClient: () => ({
    from: q,
    async rpc(fn, a) {
      if (NET()) return { data: null, error: NET() };
      if (fn === 'card_hashes') { const C = window.__cards || {}; const out = []; for (const [k, v] of Object.entries(C)) { const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(v.card_no)); out.push({ farmer_id: k, version: v.version, h: [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join('') }); } return { data: out, error: null }; }
      if (fn === 'log_offline_scan') { (window.__offScans = window.__offScans || []).push(a); return { data: null, error: null }; }
      const C = window.__cards = window.__cards || {};
      if (fn === 'issue_card') { const n = 'C' + Math.random().toString(36).slice(2, 13).toUpperCase(); const o = C[a.p_farmer_id]; C[a.p_farmer_id] = { card_no: n, version: o ? o.version + 1 : 1, issued_at: new Date().toISOString(), printed_at: null }; return { data: [{ card_no: n, version: C[a.p_farmer_id].version }], error: null }; }
      if (fn === 'verify_card') { const t = String(a.p_token).replace(/^PHC1:/i, '').toUpperCase(); (window.__scans = window.__scans || []).push(a); const e = Object.entries(C).find(([, v]) => v.card_no === t); return { data: e ? [{ farmer_id: e[0], version: e[1].version }] : [], error: null }; }
      if (fn === 'card_status') return { data: Object.entries(C).map(([k, v]) => ({ farmer_id: k, version: v.version, issued_at: v.issued_at, printed_at: v.printed_at })), error: null };
      if (fn === 'mark_cards_printed') { a.p_ids.forEach(i => { if (C[i]) C[i].printed_at = new Date().toISOString(); }); return { data: null, error: null }; }
      const k = a.p_collection + '/' + a.p_id; if (!rows.has(k)) return { data: false, error: null };
      const r = rows.get(k); r.data = { ...r.data, ...a.p_patch }; window.__sbWrites++; fire('UPDATE', r); return { data: true, error: null }; },
    functions: { async invoke(fn, { body }) { window.__invokes.push({ fn, body });
      if (body.action === 'list') return { data: { users: members.map(m => ({ ...m, role: '', last_sign_in_at: null, must_change: false })) }, error: null };
      if (body.action === 'create') { if (members.some(m => m.email === body.email)) return { data: null, error: { message: 'non-2xx', context: { json: async () => ({ error: 'Barua pepe hii tayari ina akaunti.' }) } } };
        members.push({ user_id: 'u' + members.length, email: body.email, name: body.name, is_admin: !!body.admin }); return { data: { ok: true }, error: null }; }
      return { data: { ok: true }, error: null }; } },
    channel() { const ch = { on(_e, _f, cb) { listeners.push(cb); return ch; }, subscribe(cb) { setTimeout(() => cb && cb('SUBSCRIBED'), 20); return ch; } }; return ch; },
    auth: {
      _s: window.__signedIn === false ? null : sess, _cbs: [],
      async getSession() { return { data: { session: this._s } }; },
      onAuthStateChange(cb) { this._cbs.push(cb); },
      async signInWithPassword({ email, password }) { if (password !== 'correct-horse') return { error: { message: 'Invalid login credentials' } }; this._s = sess; this._cbs.forEach(c => c('SIGNED_IN', sess)); return { error: null }; },
      async signUp() { return { data: { session: null }, error: null }; },
      async signOut() { this._s = null; }, async resetPasswordForEmail() { return { error: null }; }, async updateUser(a) { window.__updated = a; if (this._s) this._s.user.user_metadata = { ...this._s.user.user_metadata, ...(a.data || {}) }; window.__mustChange = false; return { error: null }; }
    }
  }) };
})();

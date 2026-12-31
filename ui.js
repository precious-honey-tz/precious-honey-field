/* Precious Honey Field: grouped side navigation, top bar, user menu and admin user management.
   Runs after the app script. It moves the app's own tab buttons into groups inside #tabs, so the app's
   click handling, role filtering (button.hidden) and current-page marking keep working unchanged. */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  const nav = $('#tabs'), header = $('header.top');
  if (!nav || !header) return;
  const isEn = () => { const b = $('#lang'); return b && /sw/i.test(b.textContent.trim()); }; // button shows the other language
  const L = (sw, en) => (isEn() ? en : sw);

  const ico = d => `<svg class="gi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
  const GROUPS = [
    { id: 'dash', solo: 'dash' },
    { id: 'wak', sw: 'Wakulima', en: 'Farmers', icon: '<circle cx="9" cy="8" r="4"/><path d="M2 21c0-4 3-7 7-7s7 3 7 7M17 4a4 4 0 0 1 0 8M22 21c0-3-1.5-5.5-4-6.5"/>', views: ['farmers', 'training', 'loans', 'organic', 'map'] },
    { id: 'nun', sw: 'Ununuzi', en: 'Buying', icon: '<path d="M6 8h12l-1 12H7z"/><path d="M9 8V5h6v3"/>', views: ['dist', 'weigh', 'collections'] },
    { id: 'kiw', sw: 'Kiwanda', en: 'Factory', icon: '<path d="M3 21V9l6 4V9l6 4V5h6v16z"/><path d="M7 17h2M12 17h2M17 17h2"/>', views: ['receive', 'batches', 'store', 'products'] },
    { id: 'mau', sw: 'Mauzo', en: 'Sales', icon: '<path d="M3 3h2l2.4 12.2a2 2 0 0 0 2 1.6h8.2a2 2 0 0 0 2-1.6L21 7H6"/><circle cx="10" cy="21" r="1"/><circle cx="18" cy="21" r="1"/>', views: ['customers', 'docs'] },
    { id: 'fed', sw: 'Fedha', en: 'Finance', icon: '<rect x="2" y="6" width="20" height="13" rx="2"/><path d="M2 10h20M6 15h4"/>', views: ['money', 'fin', 'reports'] },
    { sep: true },
    { id: 'office', solo: 'office' },
    { id: 'setup', solo: 'setup' },
  ];
  const chev = '<svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><path d="M9 6l6 6-6 6"/></svg>';

  /* ---------- build sidebar ---------- */
  const btn = v => nav.querySelector(`button[data-v="${v}"]`);
  const placed = new Set();
  const frag = document.createDocumentFragment();
  const brand = document.createElement('div'); brand.id = 'ph-brand';
  const logo = header.querySelector('img'); if (logo) brand.appendChild(logo.cloneNode());
  frag.appendChild(brand);
  const groupEls = [];
  GROUPS.forEach(g => {
    if (g.sep) { const d = document.createElement('div'); d.className = 'ph-sep'; frag.appendChild(d); return; }
    if (g.solo) { const b = btn(g.solo); if (b) { b.classList.add('ph-solo'); frag.appendChild(b); placed.add(g.solo); } return; }
    const wrap = document.createElement('div'); wrap.className = 'ph-grp'; wrap.dataset.g = g.id;
    const head = document.createElement('div'); head.className = 'ph-gh'; head.setAttribute('role', 'button'); head.tabIndex = 0;
    head.innerHTML = ico(g.icon) + `<span class="gl"></span>` + chev;
    const items = document.createElement('div'); items.className = 'ph-items';
    g.views.forEach(v => { const b = btn(v); if (b) { items.appendChild(b); placed.add(v); } });
    wrap.append(head, items); frag.appendChild(wrap); groupEls.push({ g, wrap, head, items });
    const toggle = () => { wrap.classList.toggle('open'); head.setAttribute('aria-expanded', wrap.classList.contains('open')); };
    head.addEventListener('click', toggle);
    head.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); } });
  });
  // anything the grouping does not know about stays visible at the end
  $$('button[data-v]', nav).forEach(b => { if (!placed.has(b.dataset.v)) frag.appendChild(b); });
  nav.innerHTML = ''; nav.appendChild(frag);
  nav.setAttribute('aria-label', 'Menyu');

  /* ---------- top bar ---------- */
  const burger = document.createElement('button');
  burger.id = 'ph-burger'; burger.type = 'button'; burger.setAttribute('aria-label', 'Menyu');
  burger.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>';
  const headTxt = document.createElement('div'); headTxt.id = 'ph-head';
  headTxt.innerHTML = '<span id="ph-crumb"></span><span id="ph-title"></span>';
  header.insertBefore(headTxt, header.firstChild); header.insertBefore(burger, header.firstChild);
  const scrim = document.createElement('div'); scrim.id = 'ph-scrim'; document.body.appendChild(scrim);
  const closeNav = () => document.body.classList.remove('ph-nav');
  burger.addEventListener('click', () => document.body.classList.toggle('ph-nav'));
  scrim.addEventListener('click', closeNav);
  nav.addEventListener('click', e => { if (e.target.closest('button[data-v]')) closeNav(); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') { closeNav(); closeMenu(); } });

  /* ---------- keep labels, groups and title in step with the app ---------- */
  function sync() {
    groupEls.forEach(({ g, wrap, head, items }) => {
      head.querySelector('.gl').textContent = L(g.sw, g.en);
      const vis = $$('button[data-v]', items).filter(b => !b.hidden);
      wrap.hidden = vis.length === 0;
      const cur = !!items.querySelector('[aria-current=page]');
      wrap.classList.toggle('has-cur', cur);
      if (cur && !wrap.dataset.seen) { wrap.classList.add('open'); }
      wrap.dataset.seen = cur ? '1' : '';
      // a group with one visible page behaves like a plain link
      head.style.display = vis.length === 1 ? 'none' : '';
      items.style.cssText = vis.length === 1 ? 'display:grid;padding-left:0;margin-left:0;border-left:0' : '';
    });
    const c = nav.querySelector('button[aria-current=page]');
    const gl = c && c.closest('.ph-grp');
    $('#ph-title').textContent = c ? c.textContent.trim() : '';
    $('#ph-crumb').textContent = gl ? gl.querySelector('.gl').textContent : '';
    document.title = (c ? c.textContent.trim() + ' · ' : '') + 'Precious Honey Field';
  }
  let pend = false;
  const later = () => { if (pend) return; pend = true; requestAnimationFrame(() => { pend = false; sync(); }); };
  new MutationObserver(later).observe(nav, { subtree: true, attributes: true, attributeFilter: ['hidden', 'aria-current'], childList: true, characterData: true });
  const lb = $('#lang'); if (lb) new MutationObserver(later).observe(lb, { childList: true, characterData: true, subtree: true });
  sync();

  /* ---------- user menu ---------- */
  const um = document.createElement('div'); um.id = 'ph-user';
  um.innerHTML = '<button type="button" aria-haspopup="menu"><span class="av"></span><span class="nm"></span></button><div id="ph-menu" role="menu"></div>';
  header.appendChild(um);
  const menu = $('#ph-menu', um);
  const closeMenu = () => menu.classList.remove('open');
  function fillUser() {
    const s = window.phSession && window.phSession(); if (!s) return false;
    const name = (s.user.user_metadata && s.user.user_metadata.name) || s.user.email.split('@')[0];
    $('.av', um).textContent = name.split(/\s+/).map(w => w[0]).slice(0, 2).join('').toUpperCase();
    $('.nm', um).textContent = name;
    menu.innerHTML = `<div class="who"><b>${esc(name)}</b>${esc(s.user.email)}</div>
      <button type="button" data-a="pw">${L('Badilisha nenosiri', 'Change password')}</button>
      <button type="button" data-a="out">${L('Toka', 'Sign out')}</button>`;
    return true;
  }
  const waitUser = setInterval(() => { if (fillUser()) clearInterval(waitUser); }, 300);
  $('button', um).addEventListener('click', e => { e.stopPropagation(); fillUser(); menu.classList.toggle('open'); });
  document.addEventListener('click', e => { if (!um.contains(e.target)) closeMenu(); });
  menu.addEventListener('click', e => {
    const a = e.target.closest('[data-a]'); if (!a) return; closeMenu();
    if (a.dataset.a === 'out') window.phSignOut();
    if (a.dataset.a === 'pw') pwDialog();
  });

  function dialog(html, onSubmit) {
    const d = document.createElement('div'); d.className = 'ph-dlg';
    d.innerHTML = `<form>${html}<div class="ph-msg"></div><div class="ph-row"><button type="button" class="btn" data-x>${L('Funga', 'Close')}</button><button class="btn pri">${L('Hifadhi', 'Save')}</button></div></form>`;
    document.body.appendChild(d);
    const f = $('form', d), msg = $('.ph-msg', d), close = () => d.remove();
    $('[data-x]', d).addEventListener('click', close);
    d.addEventListener('click', e => { if (e.target === d) close(); });
    f.addEventListener('submit', async e => {
      e.preventDefault(); msg.className = 'ph-msg'; msg.textContent = L('Subiri...', 'Please wait...');
      try { const ok = await onSubmit(f.elements, t => { msg.className = 'ph-msg good'; msg.textContent = t; }); if (ok !== false) setTimeout(close, 1400); }
      catch (x) { msg.className = 'ph-msg bad'; msg.textContent = x.message; }
    });
    const first = f.querySelector('input'); if (first) first.focus();
    return d;
  }
  function pwDialog() {
    dialog(`<h3>${L('Badilisha nenosiri', 'Change password')}</h3>
      <label class="lbl">${L('Nenosiri jipya', 'New password')}<input class="inp" name="a" type="password" minlength="8" autocomplete="new-password" required></label>
      <label class="lbl">${L('Rudia nenosiri', 'Repeat password')}<input class="inp" name="b" type="password" minlength="8" autocomplete="new-password" required></label>`,
      async (E, ok) => {
        if (E.a.value !== E.b.value) throw new Error(L('Manenosiri hayalingani.', 'Passwords do not match.'));
        await window.phChangePassword(E.a.value); ok(L('Nenosiri limebadilishwa.', 'Password changed.'));
      });
  }

  /* ---------- admin: add users and set temporary passwords ---------- */
  const ROLE_L = { officer: 'Afisa nyuki', agent: 'Wakala mkusanyaji wa asali', qa: 'Quality assurance (QA)', store: 'Stookipa', manager: 'Factory manager', mkt: 'Marketing', acct: 'Mhasibu' };
  const ROLE_E = { officer: 'Bee officer', agent: 'Honey collection agent', qa: 'Quality assurance (QA)', store: 'Storekeeper', manager: 'Factory manager', mkt: 'Marketing', acct: 'Accountant' };
  const roleName = r => (isEn() ? ROLE_E : ROLE_L)[r] || r;
  const genPw = () => { const a = 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'; const r = new Uint32Array(10); crypto.getRandomValues(r); return [...r].map(x => a[x % a.length]).join(''); };
  const appUrl = () => location.origin;
  const share = (name, email, pw) => `${L('Habari', 'Hello')} ${name}, ${L('akaunti yako ya Precious Honey Field iko tayari.', 'your Precious Honey Field account is ready.')}\n${L('Link', 'Link')}: ${appUrl()}\n${L('Barua pepe', 'Email')}: ${email}\n${L('Nenosiri la muda', 'Temporary password')}: ${pw}\n${L('Ukiingia mara ya kwanza utaweka nenosiri lako jipya.', 'You will set your own password the first time you sign in.')}`;
  async function copy(text, btnEl) { try { await navigator.clipboard.writeText(text); const o = btnEl.textContent; btnEl.textContent = L('Imenakiliwa', 'Copied'); setTimeout(() => { btnEl.textContent = o; }, 1500); } catch (_) { prompt(L('Nakili ujumbe huu', 'Copy this message'), text); } }

  let usersCard = null, loading = false;
  async function renderUsers() {
    const anchor = $('#u-card'); if (!anchor || loading) return;
    if (!usersCard) {
      usersCard = document.createElement('div'); usersCard.className = 'card form'; usersCard.id = 'ph-users';
      anchor.insertAdjacentElement('afterend', usersCard);
    }
    loading = true;
    let list;
    try { list = (await window.phAdmin({ action: 'list' })).users; }
    catch (x) { loading = false; if (/admin/i.test(x.message)) { usersCard.remove(); usersCard = null; } else usersCard.innerHTML = `<p class="warn">${esc(x.message)}</p>`; return; }
    loading = false;
    const roleOpts = sel => Object.keys(ROLE_L).map(r => `<option value="${r}"${r === sel ? ' selected' : ''}>${esc(roleName(r))}</option>`).join('');
    usersCard.innerHTML = `<h3>${L('Ongeza mtumiaji', 'Add a user')}</h3>
      <p class="note">${L('Weka barua pepe na nenosiri la muda. Mfanyakazi ataingia mara moja bila kusubiri barua pepe, kisha ataweka nenosiri lake.', 'Enter an email and a temporary password. The person can sign in straight away and will then set their own password.')}</p>
      <form class="form" id="ph-add">
        <div class="two"><label class="lbl">${L('Jina kamili', 'Full name')}<input class="inp" name="name" required></label>
        <label class="lbl">${L('Barua pepe', 'Email')}<input class="inp" name="email" type="email" required autocomplete="off"></label></div>
        <div class="two"><label class="lbl">${L('Nenosiri la muda', 'Temporary password')}<span class="pwrow"><input class="inp" name="pw" minlength="8" required autocomplete="off" value="${genPw()}"><button type="button" class="btn" data-gen>${L('Jipya', 'New')}</button></span></label>
        <label class="lbl">${L('Nafasi', 'Role')}<select class="inp" name="role">${roleOpts('agent')}<option value="__admin">${L('Admin (ruhusa zote)', 'Admin (full access)')}</option></select></label></div>
        <button class="btn pri">${L('Ongeza mtumiaji', 'Add user')}</button><div class="ph-msg" id="ph-add-msg"></div>
      </form>
      <h3>${L('Watumiaji', 'Users')} (${list.length})</h3>
      <div class="ulist">${list.map(u => `<div class="urow"><div><b>${esc(u.name || u.email)}${u.is_admin ? `<span class="tag adm">Admin</span>` : u.role ? `<span class="tag">${esc(roleName(u.role))}</span>` : `<span class="tag">${L('Hana nafasi', 'No role')}</span>`}</b>
        <small>${esc(u.email)} · ${u.last_sign_in_at ? L('aliingia ', 'last in ') + new Date(u.last_sign_in_at).toLocaleDateString() : L('hajaingia bado', 'not signed in yet')}${u.must_change ? ' · ' + L('nenosiri la muda', 'temporary password') : ''}</small></div>
        <div class="uact"><button type="button" class="btn" data-reset="${esc(u.user_id)}" data-n="${esc(u.name || u.email)}" data-e="${esc(u.email)}">${L('Nenosiri jipya', 'New password')}</button></div></div>`).join('')}</div>`;
    const f = $('#ph-add', usersCard), msg = $('#ph-add-msg', usersCard);
    $('[data-gen]', f).addEventListener('click', () => { f.elements.pw.value = genPw(); });
    f.addEventListener('submit', async e => {
      e.preventDefault(); const E = f.elements; msg.className = 'ph-msg'; msg.textContent = L('Subiri...', 'Please wait...');
      const adm = E.role.value === '__admin';
      try {
        await window.phAdmin({ action: 'create', name: E.name.value.trim(), email: E.email.value.trim(), password: E.pw.value, role: adm ? '' : E.role.value, admin: adm });
        const text = share(E.name.value.trim(), E.email.value.trim().toLowerCase(), E.pw.value);
        msg.className = 'ph-msg good';
        msg.innerHTML = `${L('Mtumiaji ameongezwa. Mtumie ujumbe huu (WhatsApp au SMS):', 'User added. Send them this message (WhatsApp or SMS):')}<pre style="white-space:pre-wrap;background:#F6F5F1;padding:10px;border-radius:10px;margin:8px 0">${esc(text)}</pre><button type="button" class="btn" data-copy>${L('Nakili ujumbe', 'Copy message')}</button>`;
        $('[data-copy]', msg).addEventListener('click', ev => copy(text, ev.target));
        const keep = msg.innerHTML; await renderUsersKeep(keep, text);
      } catch (x) { msg.className = 'ph-msg bad'; msg.textContent = x.message; }
    });
    $$('[data-reset]', usersCard).forEach(b => b.addEventListener('click', () => {
      const pw = genPw();
      dialog(`<h3>${L('Nenosiri jipya la muda', 'New temporary password')}</h3><p class="note">${esc(b.dataset.n)} · ${esc(b.dataset.e)}</p>
        <label class="lbl">${L('Nenosiri la muda', 'Temporary password')}<input class="inp" name="pw" minlength="8" required value="${pw}"></label>
        <p class="note">${L('Akiingia kwa nenosiri hili atatakiwa kuweka lake jipya.', 'After signing in with it they must set a new one.')}</p>`,
        async (E, ok) => {
          await window.phAdmin({ action: 'reset', user_id: b.dataset.reset, password: E.pw.value });
          const text = share(b.dataset.n, b.dataset.e, E.pw.value);
          try { await navigator.clipboard.writeText(text); } catch (_) {}
          ok(L('Nenosiri limewekwa na ujumbe umenakiliwa. Mtumie mfanyakazi.', 'Password set and message copied. Send it to the person.'));
          return false;
        });
    }));
  }
  async function renderUsersKeep(keepHtml, text) {
    await renderUsers();
    const msg = usersCard && $('#ph-add-msg', usersCard);
    if (msg) { msg.className = 'ph-msg good'; msg.innerHTML = keepHtml; const c = $('[data-copy]', msg); if (c) c.addEventListener('click', ev => copy(text, ev.target)); }
  }
  const setup = $('#v-setup');
  if (setup) new MutationObserver(() => { if (setup.classList.contains('on') && !usersCard) renderUsers(); }).observe(setup, { attributes: true, attributeFilter: ['class'] });
  if (setup && setup.classList.contains('on')) setTimeout(renderUsers, 800);
})();

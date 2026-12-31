/* Precious Honey Field: layer 2 helpers. Tidy tile columns, avatars and chevrons on list rows. Presentation only. */
(() => {
  const PAL = [['#1F412F', '#3E7A57'], ['#E08E0B', '#F7C34A'], ['#2B6CB0', '#63A4E8'], ['#8A3FFC', '#B98AFF'], ['#C8492A', '#E8875F'], ['#0F766E', '#34B3A6'], ['#9D174D', '#E0679A']];
  const hash = s => { let h = 0; for (const c of String(s)) h = (h * 31 + c.charCodeAt(0)) | 0; return Math.abs(h); };
  const initials = n => String(n || '?').trim().split(/\s+/).filter(Boolean).map(w => w[0]).slice(0, 2).join('').toUpperCase() || '?';
  function tidyKpis(box) {
    const n = box.children.length;
    box.dataset.n = n;
    if (n <= 4) delete box.dataset.c; else box.dataset.c = n % 4 === 0 ? '4' : n % 3 === 0 ? '3' : '4';
  }
  function decorate(root) {
    root.querySelectorAll('.kpis').forEach(tidyKpis);
    root.querySelectorAll('.list>.row,.list>.frow>.row').forEach(r => r.classList.add('ph-chev'));
    root.querySelectorAll('#f-list .row[data-f]:not(.ph-has-av)').forEach(r => {
      const b = r.querySelector('b'); const name = b ? b.textContent : '';
      const [a, c] = PAL[hash(name) % PAL.length];
      const av = document.createElement('span'); av.className = 'ph-av'; av.setAttribute('aria-hidden', 'true');
      av.style.background = `linear-gradient(140deg,${a},${c})`; av.textContent = initials(name);
      r.prepend(av); r.classList.add('ph-has-av');
    });
  }
  let pend = false;
  const later = () => { if (pend) return; pend = true; requestAnimationFrame(() => { pend = false; decorate(document); }); };
  const main = document.querySelector('main');
  if (main) new MutationObserver(later).observe(main, { childList: true, subtree: true });
  decorate(document);
})();

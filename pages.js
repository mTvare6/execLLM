// Evidence filters and engineering-log charts. Both pages work without it.
(() => {
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---- Evidence: filter by place, search, expand limits, deep links.
  const list = document.getElementById('claims');
  if (list) {
    const cards = [...list.querySelectorAll('.claim')];
    const chips = [...document.querySelectorAll('.chip')];
    const search = document.getElementById('claim-search');
    const count = document.getElementById('claim-count');
    const empty = document.getElementById('claim-empty');
    let status = 'all';
    const params = new URLSearchParams(location.search);
    if (params.get('q')) search.value = params.get('q');
    if (params.get('place')) status = params.get('place');
    const apply = () => {
      const words = search.value.toLowerCase().split(/\s+/).filter(Boolean);
      let shown = 0;
      cards.forEach(card => {
        const ok = (status === 'all' || card.dataset.status === status) && words.every(w => card.dataset.text.includes(w));
        card.hidden = !ok;
        if (ok) shown++;
      });
      chips.forEach(c => c.setAttribute('aria-pressed', String(c.dataset.status === status)));
      count.textContent = `${shown} ${shown === 1 ? 'claim' : 'claims'}`;
      empty.hidden = shown > 0;
    };
    chips.forEach(chip => chip.addEventListener('click', () => { status = chip.dataset.status; apply(); }));
    search.addEventListener('input', apply);
    const expand = document.getElementById('expand-all');
    expand.addEventListener('click', () => {
      const open = expand.getAttribute('aria-pressed') !== 'true';
      expand.setAttribute('aria-pressed', String(open));
      expand.textContent = open ? 'Hide all limits' : 'Show all limits';
      cards.forEach(c => { c.querySelector('details').open = open; });
    });
    const focusHash = () => {
      const target = location.hash && document.getElementById(location.hash.slice(1));
      if (!target || !target.classList.contains('claim')) return;
      status = 'all'; search.value = ''; apply();
      target.querySelector('details').open = true;
      target.classList.remove('is-target'); void target.offsetWidth; target.classList.add('is-target');
      target.scrollIntoView({ block: 'center', behavior: still ? 'auto' : 'smooth' });
    };
    addEventListener('hashchange', focusHash);
    apply();
    focusHash();
  }

  // ---- Engineering: tabs and step charts.
  const tablist = document.querySelector('.track-tabs');
  if (!tablist) return;
  const ns = 'http://www.w3.org/2000/svg';
  const el = (name, attrs = {}) => { const n = document.createElementNS(ns, name); Object.entries(attrs).forEach(([k, v]) => n.setAttribute(k, v)); return n; };

  function draw(panel) {
    const fig = panel.querySelector('.step-chart');
    const items = [...panel.querySelectorAll('.steps li')];
    const values = items.map(li => Number(li.dataset.value));
    const lo = fig.dataset.refLo ? Number(fig.dataset.refLo) : null;
    const hi = fig.dataset.refHi ? Number(fig.dataset.refHi) : null;
    const W = 1000, H = 340, L = 64, R = 24, T = 24, B = 40;
    const all = values.concat(lo ?? [], hi ?? []);
    let min = Math.min(...all), max = Math.max(...all);
    const pad = (max - min) * .12 || 1;
    min = Math.max(0, min - pad); max += pad;
    const x = i => L + (items.length === 1 ? 0 : i * (W - L - R) / (items.length - 1));
    const y = v => T + (max - v) / (max - min) * (H - T - B);
    const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: 'none', class: 'chart-svg' });
    for (let k = 0; k <= 4; k++) {
      const v = min + (max - min) * k / 4;
      svg.append(el('line', { x1: L, x2: W - R, y1: y(v), y2: y(v), class: 'grid' }));
      const t = el('text', { x: L - 12, y: y(v) + 4, class: 'axis', 'text-anchor': 'end' });
      t.textContent = v >= 100 ? v.toFixed(0) : v >= 10 ? v.toFixed(1) : v.toFixed(2);
      svg.append(t);
    }
    if (lo !== null) {
      svg.append(el('rect', { x: L, width: W - L - R, y: y(hi), height: Math.max(3, y(lo) - y(hi)), class: 'ref-band' }));
      const t = el('text', { x: W - R, y: y(hi) - 8, class: 'ref-label', 'text-anchor': 'end' });
      t.textContent = fig.dataset.refLabel;
      svg.append(t);
    }
    const d = values.map((v, i) => `${i ? 'L' : 'M'}${x(i)},${y(v)}`).join(' ');
    svg.append(el('path', { d: `${d} L${x(values.length - 1)},${H - B} L${x(0)},${H - B} Z`, class: 'area' }));
    const line = el('path', { d, class: 'line' });
    svg.append(line);
    const dots = values.map((v, i) => { const c = el('circle', { cx: x(i), cy: y(v), r: 7, class: 'dot' }); svg.append(c); return c; });
    fig.replaceChildren(svg);
    const tip = document.createElement('div');
    tip.className = 'chart-tip'; tip.hidden = true;
    fig.append(tip);
    if (!still) {
      const len = line.getTotalLength();
      line.style.strokeDasharray = len;
      line.animate([{ strokeDashoffset: len }, { strokeDashoffset: 0 }], { duration: 1100, easing: 'cubic-bezier(.16,1,.3,1)' });
    }
    const pick = i => {
      items.forEach((li, j) => li.classList.toggle('is-on', j === i));
      dots.forEach((c, j) => c.classList.toggle('is-on', j === i));
      if (i < 0) { tip.hidden = true; return; }
      tip.hidden = false;
      tip.innerHTML = '';
      const b = document.createElement('b'); b.textContent = `${items[i].querySelector('.step-value').textContent}`;
      const s = document.createElement('span'); s.textContent = items[i].dataset.label;
      tip.append(b, s);
      tip.style.left = `${x(i) / W * 100}%`;
      tip.style.top = `${y(values[i]) / H * 100}%`;
      tip.classList.toggle('flip', x(i) / W > .7);
    };
    items.forEach((li, i) => {
      li.addEventListener('pointerenter', () => pick(i));
      li.addEventListener('focus', () => pick(i));
      li.addEventListener('pointerleave', () => pick(-1));
      li.addEventListener('blur', () => pick(-1));
    });
    svg.addEventListener('pointermove', event => {
      const box = svg.getBoundingClientRect();
      const px = (event.clientX - box.left) / box.width * W;
      let best = 0;
      values.forEach((_, i) => { if (Math.abs(x(i) - px) < Math.abs(x(best) - px)) best = i; });
      pick(best);
    });
    svg.addEventListener('pointerleave', () => pick(-1));
  }

  const tabs = [...tablist.querySelectorAll('[role="tab"]')];
  const show = (tab, focus) => {
    tabs.forEach(t => {
      const on = t === tab;
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
      const p = document.getElementById(t.getAttribute('aria-controls'));
      p.hidden = !on;
      if (on) draw(p);
    });
    if (focus) tab.focus();
    history.replaceState(null, '', `#${tab.id.slice(4)}`);
  };
  tabs.forEach((tab, i) => {
    tab.addEventListener('click', () => show(tab));
    tab.addEventListener('keydown', event => {
      const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
      if (!step) return;
      event.preventDefault();
      show(tabs[(i + step + tabs.length) % tabs.length], true);
    });
  });
  const start = tabs.find(t => `#${t.id.slice(4)}` === location.hash) || tabs[0];
  show(start);
  let resize;
  addEventListener('resize', () => { clearTimeout(resize); resize = setTimeout(() => draw(document.querySelector('.track:not([hidden])')), 150); });
})();

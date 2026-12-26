// Interaction layer (kept separate from site.js): section labels, scroll progress, active nav,
// count-up figures, pointer spotlight, PCB traces with streaming pulses, versus-bar entrance.
(() => {
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];

  // Scroll progress bar.
  const bar = document.createElement('div');
  bar.className = 'fx-progress';
  bar.setAttribute('aria-hidden', 'true');
  document.body.append(bar);
  const progress = () => {
    const max = document.documentElement.scrollHeight - innerHeight;
    bar.style.transform = `scaleX(${max > 0 ? Math.min(1, scrollY / max) : 0})`;
  };
  addEventListener('scroll', progress, { passive: true });
  progress();

  // Active nav link for in-page anchors.
  const links = $$('header nav a[href^="#"]:not(.nav-cta)');
  const targets = links.map(a => document.querySelector(a.getAttribute('href'))).filter(Boolean);
  if (targets.length) {
    const spy = new IntersectionObserver(es => es.forEach(e => {
      if (e.isIntersecting) links.forEach(a => a.classList.toggle('is-active', a.getAttribute('href') === `#${e.target.id}`));
    }), { rootMargin: '-45% 0px -50% 0px' });
    targets.forEach(t => spy.observe(t));
  }

  // Count-up for big figures; the final DOM is restored exactly.
  const figures = $$('.gpu-stat-value, .proof-value, .page-stats dd, .evidence-links b, .vs-val');
  if (!still) {
    const run = el => {
      const text = el.firstChild;
      if (!text || text.nodeType !== 3) return;
      const original = text.textContent;
      const m = original.match(/^(\s*)(\d+(?:\.\d+)?)(.*)$/s);
      if (!m) return;
      const target = Number(m[2]), dp = (m[2].split('.')[1] || '').length, t0 = performance.now();
      const step = now => {
        const t = Math.min(1, (now - t0) / 1000), k = 1 - Math.pow(1 - t, 4);
        text.textContent = m[1] + (target * k).toFixed(dp) + m[3];
        if (t < 1) requestAnimationFrame(step); else text.textContent = original;
      };
      requestAnimationFrame(step);
    };
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { io.unobserve(e.target); run(e.target); } }), { threshold: .6 });
    figures.forEach(f => io.observe(f));
  }

  // Pointer spotlight on panels.
  const panels = '.feature-index > div, .model-group, .gpu-stat, .claim, .evidence-links a, .track-tabs button, .next-card, .proof, .runs, .step-chart';
  $$(panels).forEach(p => p.classList.add('fx-spot'));
  document.addEventListener('pointermove', e => {
    const p = e.target.closest?.('.fx-spot');
    if (!p) return;
    const b = p.getBoundingClientRect();
    p.style.setProperty('--mx', `${e.clientX - b.left}px`);
    p.style.setProperty('--my', `${e.clientY - b.top}px`);
  }, { passive: true });

  // PCB traces behind every section and the footer.
  const ns = 'http://www.w3.org/2000/svg';
  const mk = (n, a) => { const el = document.createElementNS(ns, n); for (const k in a) el.setAttribute(k, a[k]); return el; };
  const rng = seed => () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
  const hosts = [...$$('main > section'), ...$$('body > footer')];
  hosts.forEach(h => h.classList.add('fx-pcb'));
  function traces(host, index) {
    host.querySelector(':scope > svg.pcb')?.remove();
    const w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    const r = rng(9157 + index * 7919), g = 24;
    const svg = mk('svg', { class: 'pcb', viewBox: `0 0 ${w} ${h}`, 'aria-hidden': 'true', preserveAspectRatio: 'none' });
    const n = Math.round(Math.min(22, Math.max(5, (w * h) / 70000)));
    for (let t = 0; t < n; t++) {
      const left = r() < .5, dir = left ? 1 : -1;
      let x = left ? -10 : w + 10, y = Math.round((r() * h) / g) * g;
      const pts = [[x, y]], segs = 2 + Math.floor(r() * 3);
      for (let s = 0; s < segs; s++) {
        x += dir * g * (2 + Math.floor(r() * 7)); pts.push([x, y]);
        if (s < segs - 1) { const dy = (r() < .5 ? -1 : 1) * g * (1 + Math.floor(r() * 3)); x += dir * Math.abs(dy); y = Math.max(g, Math.min(h - g, y + dy)); pts.push([x, y]); }
      }
      const d = pts.map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
      svg.append(mk('path', { d, class: 'trace' }));
      const [ex, ey] = pts[pts.length - 1];
      svg.append(mk('circle', { cx: ex, cy: ey, r: 4, class: 'via' }));
      if (r() < .3) svg.append(mk('rect', { x: ex + dir * 10 - 5, y: ey - 5, width: 10, height: 10, class: 'pad' }));
      if (!still && r() < .5) {
        const p = mk('path', { d, class: `pulse ${r() < .7 ? 'a' : 'v'}` });
        p.style.setProperty('--d', `${(4 + r() * 4).toFixed(2)}s`);
        p.style.setProperty('--delay', `${(-r() * 7).toFixed(2)}s`);
        svg.append(p);
      }
    }
    host.prepend(svg);
  }
  const all = () => hosts.forEach(traces);
  all();
  let rt; addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(all, 200); });
  // Re-draw once fonts and late layout settle.
  document.fonts?.ready.then(all);

  // Versus bars grow in when seen.
  const vs = document.querySelector('.versus');
  if (vs) new IntersectionObserver((es, o) => es.forEach(e => { if (e.isIntersecting) { vs.classList.add('is-in'); o.disconnect(); } }), { threshold: .35 }).observe(vs);
})();

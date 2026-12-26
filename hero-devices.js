// Hero: line drawings of the ordinary machines the results were measured on, wired together.
// Selecting a machine selects its result in the "Measured on real hardware" strip.
(() => {
  const host = document.querySelector('.hero-visual');
  if (!host) return;
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const ns = 'http://www.w3.org/2000/svg';
  const mk = (n, a = {}, parent) => { const e = document.createElementNS(ns, n); for (const k in a) e.setAttribute(k, a[k]); parent?.append(e); return e; };
  const S = 46, C = Math.cos(Math.PI / 6), Sn = .5;
  const P = (x, y, z = 0) => [(x - y) * C * S, (x + y) * Sn * S - z * S];
  const pts = arr => arr.map(p => P(...p).map(v => v.toFixed(1)).join(',')).join(' ');
  const poly = (g, arr, cls) => mk('polygon', { points: pts(arr), class: cls }, g);
  const line = (g, a, b, cls = 'detail') => { const [x1, y1] = P(...a), [x2, y2] = P(...b); mk('line', { x1, y1, x2, y2, class: cls }, g); };
  // Visible faces of a box: top, the +x face and the +y face.
  function box(g, x, y, z, w, d, h, cls = 'body') {
    poly(g, [[x + w, y, z], [x + w, y + d, z], [x + w, y + d, z + h], [x + w, y, z + h]], `${cls} side-r`);
    poly(g, [[x, y + d, z], [x + w, y + d, z], [x + w, y + d, z + h], [x, y + d, z + h]], `${cls} side-l`);
    poly(g, [[x, y, z + h], [x + w, y, z + h], [x + w, y + d, z + h], [x, y + d, z + h]], `${cls} top`);
  }
  const devices = [
    { id: 'multi', name: 'Desktop PCs', at: [0, -1.2], fp: [3.0, 2.0], draw(g) {
      for (const ox of [0, 1.55]) {
        const oy = this.at[1];
        box(g, ox, oy, 0, 1.15, 2.0, 2.5);
        for (let i = 0; i < 3; i++) line(g, [ox + .18, oy + 2.0, 2.1 - i * .28], [ox + .97, oy + 2.0, 2.1 - i * .28]);
        for (let i = 0; i < 6; i++) line(g, [ox + 1.15, oy + .3 + i * .22, .4], [ox + 1.15, oy + .3 + i * .22, 1.2], 'detail faint');
        line(g, [ox + .2, oy + 2.0, .35], [ox + .45, oy + 2.0, .35], 'led');
      }
    } },
    { id: 'pc', name: '2017 office PC', at: [5.0, -.6], fp: [1.9, 1.9], draw(g) {
      const [x, y] = this.at; box(g, x, y, 0, 1.9, 1.9, .42);
      for (let i = 0; i < 9; i++) line(g, [x + .3 + i * .14, y + 1.9, .12], [x + .3 + i * .14, y + 1.9, .3], 'detail faint');
      line(g, [x + 1.55, y + 1.9, .21], [x + 1.7, y + 1.9, .21], 'led');
    } },
    { id: 'gpu', name: 'Gaming laptop', at: [2.0, 3.4], fp: [3.3, 2.3], draw(g) {
      const [x, y] = this.at, w = 3.3, d = 2.3, h = .14;
      // Lid behind the base, hinged on its far edge.
      poly(g, [[x, y, h], [x + w, y, h], [x + w, y - .55, h + 2.05], [x, y - .55, h + 2.05]], 'body lid');
      poly(g, [[x + .14, y - .03, h + .12], [x + w - .14, y - .03, h + .12], [x + w - .14, y - .51, h + 1.93], [x + .14, y - .51, h + 1.93]], 'screen');
      for (let i = 1; i < 6; i++) { const t = i / 6; line(g, [x + .3, y - .03 - .48 * t, h + .12 + 1.81 * t], [x + .3 + (w - .6) * (i % 2 ? .62 : .44), y - .03 - .48 * t, h + .12 + 1.81 * t], 'text-line'); }
      box(g, x, y, 0, w, d, h);
      for (let r = 0; r < 4; r++) for (let c = 0; c < 12; c++) {
        const kx = x + .3 + c * .23, ky = y + .22 + r * .26;
        poly(g, [[kx, ky, h], [kx + .18, ky, h], [kx + .18, ky + .2, h], [kx, ky + .2, h]], 'key');
      }
      poly(g, [[x + 1.15, y + 1.4, h], [x + 2.15, y + 1.4, h], [x + 2.15, y + 2.05, h], [x + 1.15, y + 2.05, h]], 'key');
    } },
    { id: 'pi', name: 'Raspberry Pi', at: [7.4, 2.6], fp: [1.7, 1.15], draw(g) {
      const [x, y] = this.at; box(g, x, y, 0, 1.7, 1.15, .07, 'board');
      box(g, x + .25, y + .25, .07, .55, .55, .09, 'chip');
      box(g, x + 1.0, y + .2, .07, .45, .35, .07, 'chip');
      box(g, x + 1.0, y + .7, .07, .45, .3, .07, 'chip');
      for (let i = 0; i < 10; i++) line(g, [x + .12 + i * .15, y + 1.15, .07], [x + .12 + i * .15, y + 1.15, .0], 'detail faint');
    } },
    { id: 'uno', name: 'Arduino Uno Q', at: [-2.0, 4.6], fp: [1.8, 1.1], draw(g) {
      const [x, y] = this.at; box(g, x, y, 0, 1.8, 1.1, .07, 'board');
      box(g, x + .2, y + .05, .07, 1.4, .12, .14, 'chip');
      box(g, x + .2, y + .93, .07, 1.4, .12, .14, 'chip');
      box(g, x + .75, y + .35, .07, .45, .45, .08, 'chip');
    } },
  ];
  const hub = [3.65, 7.1];
  const svg = mk('svg', { class: 'devices-svg', role: 'presentation' });
  const floor = mk('g', { class: 'floor' }, svg);
  for (let i = -3; i <= 10; i++) { line(floor, [i, -2, 0], [i, 8, 0], 'grid'); line(floor, [-3, i - 1, 0], [10, i - 1, 0], 'grid'); }
  const wires = mk('g', { class: 'wires' }, svg);
  const drawn = mk('g', {}, svg);
  const groups = {};
  // Wires run along the floor from each machine's front corner to a shared point, like a cable run.
  devices.forEach((dev, i) => {
    const [x, y] = dev.at, [w, d] = dev.fp;
    const start = [x + w * .5, y + d];
    const path = [start, [start[0], hub[1] - .3 * (i % 3)], [hub[0], hub[1] - .3 * (i % 3)], hub];
    const d2 = path.map((p, k) => `${k ? 'L' : 'M'}${P(p[0], p[1]).map(v => v.toFixed(1)).join(',')}`).join(' ');
    mk('path', { d: d2, class: 'wire', 'data-for': dev.id }, wires);
    if (!still) { const p = mk('path', { d: d2, class: 'wire-pulse', 'data-for': dev.id }, wires); p.style.animationDelay = `${-i * 1.3}s`; }
  });
  const [hx, hy] = P(...hub);
  mk('rect', { x: hx - 9, y: hy - 5, width: 18, height: 10, class: 'switch-box' }, wires);
  // Draw back to front.
  [...devices].sort((a, b) => (a.at[0] + a.at[1]) - (b.at[0] + b.at[1])).forEach(dev => {
    const g = mk('g', { class: 'device', 'data-tab': dev.id }, drawn);
    dev.draw(g);
    const [x, y] = dev.at, [w, d] = dev.fp;
    const [lx, ly] = P(x + w, y + d, 0);
    const label = mk('text', { x: lx + 8, y: ly + 16, class: 'device-label' }, g);
    label.textContent = dev.name;
    groups[dev.id] = g;
  });
  host.replaceChildren(svg);
  const b1 = drawn.getBBox(), b2 = wires.getBBox();
  const bb = { x: Math.min(b1.x, b2.x), y: Math.min(b1.y, b2.y) };
  bb.width = Math.max(b1.x + b1.width, b2.x + b2.width) - bb.x; bb.height = Math.max(b1.y + b1.height, b2.y + b2.height) - bb.y;
  svg.setAttribute('viewBox', `${(bb.x - 12).toFixed(0)} ${(bb.y - 12).toFixed(0)} ${(bb.width + 24).toFixed(0)} ${(bb.height + 24).toFixed(0)}`);
  // Floor grid is long on purpose; clip it to the drawing.
  floor.setAttribute('clip-path', 'url(#devices-clip)');
  const defs = mk('defs', {}, svg); const cp = mk('clipPath', { id: 'devices-clip' }, defs);
  mk('rect', { x: bb.x - 12, y: bb.y - 12, width: bb.width + 24, height: bb.height + 24 }, cp);
  svg.prepend(defs);

  const alias = { cpu: 'gpu' };
  const select = id => {
    id = alias[id] || id;
    Object.entries(groups).forEach(([k, g]) => g.classList.toggle('is-on', k === id));
    wires.querySelectorAll('[data-for]').forEach(w => w.classList.toggle('is-on', w.dataset.for === id));
  };
  const tabFor = id => document.getElementById(`proof-tab-${id}`);
  Object.entries(groups).forEach(([id, g]) => {
    g.addEventListener('pointerenter', () => select(id));
    g.addEventListener('click', () => { tabFor(id)?.click(); });
  });
  svg.addEventListener('pointerleave', () => select(document.querySelector('.proof-tabs [aria-selected="true"]')?.id.replace('proof-tab-', '') || 'gpu'));
  document.querySelectorAll('.proof-tabs [role="tab"]').forEach(t => t.addEventListener('click', () => select(t.id.replace('proof-tab-', ''))));
  select('gpu');
})();

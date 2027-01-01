// Draw a deterministic dusk panorama once. The canvas scales with the hero.
function paintHorizon(canvas) {
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const w = canvas.width, h = canvas.height;
  let seed = 293;
  const random = () => ((seed = Math.imul(1664525, seed) + 1013904223 >>> 0) / 4294967296);
  const sky = ctx.createLinearGradient(0, 0, 0, h);
  for (const [position, color] of [
    [0, '#10191c'], [.35, '#203641'], [.53, '#31566a'], [.64, '#458588'],
    [.71, '#91a39a'], [.76, '#d9a77d'], [.81, '#d48756'], [.9, '#d7995c']
  ]) sky.addColorStop(position, color);
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, w, h);
  const glow = (x, y, rx, ry, color) => {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(rx, ry);
    const light = ctx.createRadialGradient(0, 0, 0, 0, 0, 1);
    light.addColorStop(0, color);
    light.addColorStop(1, color.slice(0, 7) + '00');
    ctx.fillStyle = light;
    ctx.fillRect(-1, -1, 2, 2);
    ctx.restore();
  };
  glow(w * .37, h * .82, w * .46, h * .17, '#eb7649bb');
  glow(w * .36, h * .792, w * .24, h * .08, '#ffd4a4');
  for (let i = 0; i < 900; i++) {
    ctx.fillStyle = 'rgba(215,243,255,' + random() ** 5 * .8 + ')';
    ctx.fillRect(random() * w, random() * h * .62, 1.6, 1.6);
  }
  // Each ridge has its own scale of erosion, from the skyline to the foreground.
  function ridge(profile, color, roughness) {
    const points = new Float32Array(w + 1);
    for (let x = 0; x < w; x++) {
      const u = x / w * (profile.length - 1), k = Math.floor(u);
      points[x] = h * (profile[k] + (profile[k + 1] - profile[k]) * (u - k));
    }
    for (let step = 128; step >= 1; step /= 2) {
      let a = random() - .5;
      for (let x = 0; x < w; x += step) {
        const b = random() - .5;
        for (let j = 0; j < step && x + j < w; j++) {
          points[x + j] += roughness * step ** .72 * (a + (b - a) * j / step);
        }
        a = b;
      }
    }
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(0,h);
    for (let x = 0; x < w; x++) ctx.lineTo(x, points[x]);
    ctx.lineTo(w, h);
    ctx.fill();
  }
  ridge([.68,.72,.7,.75,.74,.78,.765,.805,.79,.796,.76,.77,.72,.75,.68,.7,.65], '#5b544ca8', 1.1);
  ridge([.67,.7,.73,.76,.77,.81,.8,.82,.81,.78,.74,.76,.7,.68,.71], '#38474ade', 1.25);
  ridge([.63,.695,.68,.74,.785,.79,.825,.86,.84,.8,.79,.75,.73,.67,.63], '#243238', 1.35);
  ridge([.68,.7,.77,.82,.85,.87,.85,.82,.81,.78,.71], '#172227', 1.25);
  ridge([.74,.79,.81,.86,.89,.885,.85,.84,.79,.75,.72], '#101619', .94);
  const film = ctx.getImageData(0,0,w,h);
  const pixels = film.data;
  for (let i = 0; i < pixels.length; i += 4) {
    const grain = (random() + random() - 1) * Math.min(25, 5 + pixels[i + 1] * .44);
    for (let c = 0; c < 3; c++) pixels[i + c] += grain;
  }
  ctx.putImageData(film,0,0);
}
paintHorizon(document.querySelector('#horizon'));

// A request moves between pools of machines. Each handoff wakes a new cluster.
function animateNetwork(canvas) {
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const { width, height } = canvas;
  const sites = [[.04, .48], [.16, .59], [.28, .62], [.405, .71], [.52, .75],
    [.645, .66], [.74, .60], [.85, .5], [.96, .40]];
  const links = [[0,2], [1,3], [2,3], [3,4], [4,5], [4,6], [5,7], [6,8]];
  const nodes = sites.map(([x,y], i) => ({
    x: x * width, y: y * height,
    lights: Array.from({length: 58}, (_, k) => {
      const offset = 54 * Math.sin(k * 17 + i) * Math.sin(k * .52);
      return [offset, 11 * Math.cos(k * 27) + offset * (.5 - x) * .54, .6 + (k % 5) * .27];
    })
  }));
  function beacon(x, y, power, warm) {
    const radius = 21 + power * 30;
    const light = ctx.createRadialGradient(x,y,0,x,y,radius);
    light.addColorStop(0, warm ? '#ffab58' : '#83a598');
    light.addColorStop(1, 'transparent');
    ctx.globalAlpha = .16 + .39 * power;
    ctx.fillStyle = light;
    ctx.fillRect(x-radius,y-radius,radius*2,radius*2);
  }
  function draw(time) {
    ctx.clearRect(0,0,width,height);
    ctx.globalCompositeOperation = 'lighter';
    const pulses = nodes.map(() => 0);
    for (const [start,end] of links) {
      const a = nodes[start], b = nodes[end];
      const span = b.x - a.x;
      const phase = (time / 6 + 1 - sites[start][0]) % .5;
      const progress = phase / (sites[end][0] - sites[start][0]);
      pulses[start] = Math.max(pulses[start], Math.exp(-phase * 22));
      pulses[end] = Math.max(pulses[end], Math.exp(-Math.abs(progress - 1) * 6));
      for (let k = 0; k <= 80; k++) {
        const t = k / 80;
        const x = a.x + span * t;
        const y = a.y + (b.y-a.y)*t - 4*t*(1-t)*span*.44;
        const energy = Math.exp(-Math.abs(t - progress) * 14);
        ctx.fillStyle = '#c9e2de';
        ctx.globalAlpha = .34 + energy * .66;
        ctx.fillRect(x, y, 2 + energy*2, 2 + energy*2);
        if (Math.abs(t-progress) < .00625) beacon(x,y,.5,false);
      }
    }
    nodes.forEach(({x,y,lights},i) => {
      const power = pulses[i];
      beacon(x,y,power,true);
      ctx.fillStyle = '#ffbc77';
      for (const [dx,dy,r] of lights) {
        ctx.globalAlpha = .34 + .23 * Math.sin(dx + time*2) + .42*power;
        ctx.fillRect(x+dx,y+dy,r*1.9,r*1.4);
      }
      ctx.globalAlpha = .9;
      ctx.fillStyle = '#ffe4b8';
      ctx.beginPath();
      ctx.arc(x,y,2.1+power*2.6,0,Math.PI*2);
      ctx.fill();
    });
  }
  let frame, visible = false, last = 0;
  function tick(now) {
    if (now-last >= 1000/30) {
      draw(now/1000);
      last = now;
    }
    frame = requestAnimationFrame(tick);
  }
  function update() {
    cancelAnimationFrame(frame);
    if (motion.matches) draw(4.2);
    else if (visible && !document.hidden) frame = requestAnimationFrame(tick);
  }
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    update();
  }).observe(canvas);
  motion.addEventListener('change', update);
  document.addEventListener('visibilitychange', update);
}
animateNetwork(document.querySelector('#network'));

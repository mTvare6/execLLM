import * as THREE from './assets/vendor/three.module.min.js';

// A conceptual model, not a performance simulation. All benchmark data lives in app.js.
const canvas = document.querySelector('#model-scene');
const stage = canvas.parentElement;
const motion = matchMedia('(prefers-reduced-motion: reduce)');
let responseTokens = [...stage.querySelectorAll('.model-response .model-tokens span')];
const examples = [
  ['Explain the benefits of running a language model locally.', 'Your prompts stay on your machines. Run language models on hardware you already own, without sending data to a cloud service. Connect your apps through a familiar API, and distribute larger models across multiple machines.'],
  ['How does execLLM run larger models across machines?', 'Split a model across multiple machines instead of fitting everything into one. Combine available memory for larger models, or run independent replicas to handle more requests. Your applications connect through one local endpoint.'],
  ['How do I connect my application to execLLM?', 'Point your application at a local OpenAI-style API. Send prompts and stream responses from your own infrastructure. Keep control of your models, your deployment and the hardware behind every request.'],
];
function setExample(index) {
  ['.model-prompt', '.model-response'].forEach((selector, part) => {
    const tokens = examples[index][part].split(' ').map(word => {
      const token = document.createElement('span');
      token.textContent = word;
      return token;
    });
    stage.querySelector(`${selector} .model-tokens`).replaceChildren(...tokens);
  });
  responseTokens = [...stage.querySelectorAll('.model-response .model-tokens span')];
}
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'low-power' });
} catch {
  // The feature list and measured results remain available without WebGL.
}

if (renderer) {
  stage.hidden = false;
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-5.6, 5.6, 2.7, -2.7, .1, 50);
  camera.position.set(7, 6.5, 10);
  camera.lookAt(0, -.2, 0);
  scene.add(new THREE.AmbientLight(0xffffff, 2.1));
  const light = new THREE.DirectionalLight(0xffffff, 3.2);
  light.position.set(-3, 8, 5);
  scene.add(light);
  const fill = new THREE.DirectionalLight(0xbeb0ff, 1.2);
  fill.position.set(3, 1, -4);
  scene.add(fill);

  const model = new THREE.Group();
  scene.add(model);
  const crystal = new THREE.Color('#75b5c4');
  const pulse = new THREE.Color('#ffac6d');
  const muted = new THREE.Color('#163648');
  const white = new THREE.Color('#eeeae0');
  const matrix = new THREE.Object3D();
  const tint = new THREE.Color();
  const layers = 32;
  const rows = 10;
  const columns = 10;
  const count = layers * rows * columns;
  const cells = new THREE.InstancedMesh(
    new THREE.BoxGeometry(.065, .115, .115),
    new THREE.MeshStandardMaterial({ roughness: .52, metalness: .18 }),
    count
  );
  cells.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  cells.frustumCulled = false;
  model.add(cells);

  // Four compute surfaces sit beneath the actual layer groups.
  const machines = [];
  const edgeMaterial = new THREE.LineBasicMaterial({ color: '#7cb9cb', transparent: true, opacity: .65 });
  const baseGeometry = new THREE.BoxGeometry(1.28, .065, 1.95);
  for (let i = 0; i < 4; i++) {
    const machine = new THREE.Group();
    const base = new THREE.Mesh(baseGeometry, new THREE.MeshStandardMaterial({ color: '#1d323c', roughness: .8 }));
    machine.add(base);
    machine.add(new THREE.LineSegments(new THREE.EdgesGeometry(baseGeometry), edgeMaterial));
    // Small physical contacts, without numbering or simulated hardware readings.
    for (let pin = 0; pin < 9; pin++) {
      const contact = new THREE.Mesh(new THREE.BoxGeometry(.045, .016, .14), new THREE.MeshBasicMaterial({ color: '#75b5c4' }));
      contact.position.set((pin - 4) * .12, -.015, .98);
      machine.add(contact);
    }
    machine.position.y = -.91;
    model.add(machine);
    machines.push(machine);
  }

  let spread = 1;
  let target = spread;
  let pointer = null;
  let tilt = 0;
  let targetTilt = 0;
  let visible = false;
  let frame = 0;
  let last = 0;
  let time = 0;
  let dirty = true;
  let lost = false;
  let revealed = -1;
  let example = 0;
  let exampleStart = 0;
  const clamp = value => Math.max(0, Math.min(1, value));
  const layerX = (layer, amount) => (layer - 15.5) * (.125 + amount * .015) + (Math.floor(layer / 8) - 1.5) * amount * .91;
  function updateValue() {
    if (target < .95) stage.classList.add('has-interacted');
    canvas.setAttribute('aria-valuenow', String(Math.round(target * 100)));
    canvas.setAttribute('aria-valuetext', target < .15 ? 'Model layers combined' : target > .8 ? 'Model layers spread across four machines' : 'Model layers partially spread across four machines');
  }
  function resize() {
    const { width, height } = canvas.getBoundingClientRect();
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    // Keep the whole distributed model visible, even on a narrow screen.
    const halfWidth = width < 550 ? 5.05 : 5.35;
    const halfHeight = halfWidth * height / width;
    camera.left = -halfWidth;
    camera.right = halfWidth;
    camera.top = halfHeight;
    camera.bottom = -halfHeight;
    camera.updateProjectionMatrix();
    dirty = true;
    wake();
  }
  function draw() {
    const combined = 1 - spread;
    const wave = motion.matches ? -8 : (time * 40) % 40 - 4;
    const pulseWidth = 3.2 + combined * 1.8;
    // Complete each illustrative response, hold it, then move to the next prompt.
    if (!motion.matches && time - exampleStart > responseTokens.length / 5 + 4) {
      example = (example + 1) % examples.length;
      exampleStart = time;
      revealed = -1;
      setExample(example);
    }
    const nextReveal = motion.matches ? responseTokens.length : Math.min(responseTokens.length, 1 + Math.floor((time - exampleStart) * 5));
    if (nextReveal !== revealed) {
      revealed = nextReveal;
      responseTokens.forEach((token, index) => {
        token.toggleAttribute('data-visible', index < revealed);
        token.toggleAttribute('data-current', !motion.matches && revealed < responseTokens.length && index === revealed - 1);
      });
    }
    for (let layer = 0; layer < layers; layer++) {
      const x = layerX(layer, spread);
      const activation = Math.max(0, 1 - Math.abs(layer - wave) / pulseWidth);
      for (let row = 0; row < rows; row++) {
        for (let col = 0; col < columns; col++) {
          const index = layer * rows * columns + row * columns + col;
          matrix.position.set(x, (row - 4.5) * .139, (col - 4.5) * .139);
          matrix.rotation.set(0, 0, 0);
          matrix.scale.set(1, 1, 1);
          matrix.updateMatrix();
          cells.setMatrixAt(index, matrix.matrix);
          const pattern = ((layer * 13 + row * 7 + col * 17) % 29) / 29;
          tint.copy(muted).lerp(crystal, .25 + pattern * .65);
          const active = activation * (pattern > .25 ? 1 : .55 + combined * .35);
          tint.lerp(pulse, active);
          if (pattern > .94 && activation < .1) tint.lerp(white, .25);
          cells.setColorAt(index, tint);
        }
      }
    }
    cells.instanceMatrix.needsUpdate = true;
    cells.instanceColor.needsUpdate = true;
    machines.forEach((machine, i) => {
      machine.position.x = (layerX(i * 8, spread) + layerX(i * 8 + 7, spread)) / 2;
    });
    model.rotation.y = tilt;
    renderer.render(scene, camera);
  }
  function tick(now) {
    frame = 0;
    if (!visible || document.hidden || lost) { last = 0; return; }
    const elapsed = last ? Math.min((now - last) / 1000, .05) : 0;
    last = now;
    const smoothing = motion.matches ? 1 : 1 - Math.exp(-elapsed * 12);
    const moving = Math.abs(spread - target) > .0001 || Math.abs(tilt - targetTilt) > .0001;
    spread += (target - spread) * smoothing;
    tilt += (targetTilt - tilt) * smoothing;
    // Keep phase continuous as bringing the machines together accelerates the flow.
    if (!motion.matches) time += elapsed * (.85 + (1 - spread) * 1.35);
    if (dirty || moving || !motion.matches) draw();
    dirty = false;
    if (!motion.matches || moving) frame = requestAnimationFrame(tick);
    else last = 0;
  }
  function wake() {
    if (!frame && visible && !document.hidden && !lost) frame = requestAnimationFrame(tick);
  }
  const observer = new IntersectionObserver(entries => {
    visible = entries[0].isIntersecting;
    if (visible) { dirty = true; wake(); }
    else if (frame) { cancelAnimationFrame(frame); frame = 0; last = 0; }
  });
  observer.observe(stage);
  new ResizeObserver(resize).observe(stage);
  document.addEventListener('visibilitychange', wake);
  motion.addEventListener('change', () => { revealed = -1; dirty = true; wake(); });
  canvas.addEventListener('pointerdown', event => {
    if (!event.isPrimary || (event.pointerType === 'mouse' && event.button !== 0)) return;
    pointer = { id: event.pointerId, x: event.clientX, value: target };
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener('pointermove', event => {
    if (pointer && event.pointerId === pointer.id) {
      target = clamp(pointer.value + (event.clientX - pointer.x) / (canvas.clientWidth * .6));
      updateValue();
    } else if (event.pointerType === 'mouse') {
      targetTilt = (event.offsetX / canvas.clientWidth - .5) * .12;
    }
    wake();
  });
  const release = () => { pointer = null; targetTilt = 0; wake(); };
  canvas.addEventListener('pointerup', release);
  canvas.addEventListener('pointercancel', release);
  canvas.addEventListener('lostpointercapture', release);
  canvas.addEventListener('pointerleave', () => { if (!pointer) { targetTilt = 0; wake(); } });
  canvas.addEventListener('keydown', event => {
    if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End'].includes(event.key)) return;
    event.preventDefault();
    target = event.key === 'Home' ? 0 : event.key === 'End' ? 1 : clamp(target + (['ArrowRight', 'ArrowUp'].includes(event.key) ? .1 : -.1));
    updateValue();
    wake();
  });
  canvas.addEventListener('webglcontextlost', event => { event.preventDefault(); lost = true; stage.hidden = true; });
  canvas.addEventListener('webglcontextrestored', () => { lost = false; stage.hidden = false; dirty = true; resize(); });
  resize();
}

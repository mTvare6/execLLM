const ryzen = [
  { label: 'Q8', prompt: 64, prefill: [760.20, 320.54], decode: [54.25, 47.52] },
  { label: 'Q8', prompt: 512, prefill: [776.01, 384.35], decode: [51.97, 45.88] },
  { label: 'Q4', prompt: 64, prefill: [815.98, 407.14], decode: [78.82, 68.27] },
  { label: 'Q4', prompt: 512, prefill: [841.42, 458.52], decode: [74.47, 65.46] },
];
// data/2027-01-01/gemma-cpu.json and distributed-cpu.json. Rates are
// ordered [execLLM, llama.cpp]. Round only after computing the ratios.
const intel = [
  { label: 'Q8', prompt: 64, prefill: [368.139979, 297.578917], decode: [30.545556, 29.07135] },
  { label: 'Q8', prompt: 512, prefill: [363.835271, 324.33083], decode: [29.22008, 28.300145] },
  { label: 'Q4', prompt: 64, prefill: [480.113133, 346.230416], decode: [45.027319, 41.681553] },
  { label: 'Q4', prompt: 512, prefill: [490.197147, 361.834899], decode: [42.280016, 38.73886] },
];
const scalingModels = {
  llama: [
    { label: '4 PCs', decode: [0.884172, 0.454917], aggregate: [0.633812, 0.437913] },
    { label: '8 PCs', decode: [0.387842, 0.449982], aggregate: [0.323562, 0.433262] },
    { label: '2 × 4 PCs', decode: [0.870242, 0.454831], aggregate: [1.248942, 0.874565] },
  ],
  qwen: [
    { label: '2 PCs', decode: [1.2653, 0.967279], aggregate: [0.905875, 0.90536] },
    { label: '4 PCs', decode: [1.697486, 0.962161], aggregate: [0.957347, 0.902773] },
    { label: '2 × 2 PCs', decode: [1.268618, 0.969589], aggregate: [1.806618, 1.815185] },
  ],
};
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
function animateChart(figure, previousHeights = null) {
  figure.classList.remove('chart-pending');
  if (reducedMotion.matches) return;
  figure.querySelectorAll('.chart-bar').forEach((bar, index) => {
    bar.animate(
      [{ height: previousHeights?.[index] || '0%' }, { height: bar.style.height }],
      { duration: previousHeights ? 480 : 780, delay: previousHeights ? 0 : index * 35, fill: 'backwards', easing: 'cubic-bezier(.16,1,.3,1)' }
    );
  });
}
const chartObserver = new IntersectionObserver(entries => {
  entries.forEach(entry => {
    if (!entry.isIntersecting) return;
    animateChart(entry.target);
    chartObserver.unobserve(entry.target);
  });
}, { threshold: .15 });
const engineMarks = {
  'execLLM': 'img/execllm-arch.svg',
  'llama.cpp': 'assets/engines/llama.svg',
  'Strata': 'assets/engines/strata.png',
  'Magnitude': 'assets/engines/magnitude.svg',
  'whisper.cpp': 'assets/engines/audio.svg',
  'ONNX Runtime': 'assets/engines/onnx.png',
};

function engineLabel(name, showName = false) {
  const label = document.createElement('span');
  label.className = 'engine';
  label.title = name;
  const mark = new Image();
  mark.alt = showName ? '' : name;
  mark.src = engineMarks[name];
  mark.addEventListener('error', () => label.replaceChildren(name));
  label.append(mark);
  if (showName) label.append(name);
  return label;
}
document.querySelector('#engine-key').append(...Object.keys(engineMarks).map(name => engineLabel(name, true)));

function drawChart(table, series, unit, gainColumn = null) {
  const holder = table.parentElement;
  const previousFigure = holder.querySelector('.performance-chart');
  const previousHeights = previousFigure ? [...previousFigure.querySelectorAll('.chart-bar')].map(bar => `${bar.getBoundingClientRect().height / bar.parentElement.getBoundingClientRect().height * 100}%`) : null;
  if (previousFigure) chartObserver.unobserve(previousFigure);
  previousFigure?.remove();
  const rows = [...table.tBodies[0].rows];
  const maximum = Math.max(...rows.flatMap(row => series.map(item => Number(row.cells[item.column].textContent))));
  const figure = document.createElement('figure');
  figure.className = 'performance-chart';
  figure.style.setProperty('--series', series.length);
  if (!previousHeights) figure.classList.add('chart-pending');
  const caption = table.caption?.classList.contains('sr-only') ? '' : table.caption?.textContent.trim();
  if (table.caption) figure.setAttribute('aria-label', table.caption.textContent.trim());
  if (caption) {
    const title = document.createElement('figcaption');
    title.textContent = caption;
    figure.append(title);
  }
  rows.forEach(row => {
    const group = document.createElement('div');
    group.className = 'chart-row';
    const heading = document.createElement('div');
    heading.className = 'chart-row-heading';
    const label = document.createElement('span');
    label.className = 'chart-label';
    label.textContent = [...row.cells[0].childNodes].map(node => node.textContent.trim()).filter(Boolean).join(' · ');
    heading.append(label);
    if (gainColumn !== null) {
      const gain = document.createElement('span');
      gain.className = 'chart-gain';
      gain.textContent = `${row.cells[gainColumn].textContent}×`;
      heading.append(gain);
    }
    const rowHardware = row.dataset.hardware || table.closest('section').dataset.hardware;
    if (!row.cells[0].classList.contains('sr-only')) group.append(heading);
    series.forEach((item, index) => {
      const cell = row.cells[item.column];
      const name = item.label === 'Baseline' ? label.textContent.replace(/ (FP32|Q8)$/, '') : item.label;
      const hardware = cell.dataset.hardware || rowHardware;
      const numeric = Number(cell.textContent.trim());
      const text = cell.dataset.display || cell.textContent.trim();
      const line = document.createElement('div');
      line.className = `chart-line series-${index}`;
      line.setAttribute('aria-label', `${name}: ${text} ${unit}`);
      const track = document.createElement('div');
      track.className = 'chart-track';
      const bar = document.createElement('div');
      bar.className = 'chart-bar';
      bar.style.height = `${numeric / maximum * 100}%`;
      if (cell.dataset.low) {
        const low = Number(cell.dataset.low);
        bar.style.setProperty('--range-start', `${low / numeric * 100}%`);
        bar.classList.add('has-range');
      }
      track.append(bar);
      const value = document.createElement(hardware ? 'button' : 'span');
      value.className = 'chart-value';
      if (hardware) {
        value.type = 'button';
        value.dataset.hardware = hardware;
        value.setAttribute('aria-expanded', 'false');
        value.setAttribute('aria-label', `${label.textContent}, ${name}: ${text} ${unit}. Hardware details`);
      }
      value.append(document.createTextNode(text));
      const unitLabel = document.createElement('small');
      unitLabel.className = 'value-unit';
      unitLabel.textContent = unit;
      value.append(document.createTextNode(' '), unitLabel);
      bar.append(value);
      line.append(track);
      if (engineMarks[name]) line.append(engineLabel(name));
      group.append(line);
    });
    if (table.closest('#speech')) label.textContent = label.textContent.replace('whisper.cpp ', '');
    figure.append(group);
  });
  table.hidden = true;
  holder.append(figure);
  if (previousHeights) animateChart(figure, previousHeights);
  else chartObserver.observe(figure);
}
const comparisonEngines = [{ column: 1, label: 'execLLM' }, { column: 2, label: 'llama.cpp' }];
function compare(section, data, metric, decimals, hardware) {
  const table = section.querySelector('table');
  const selected = [...section.querySelectorAll('[aria-pressed=true]')];
  table.caption.textContent = [section.querySelector('h3').textContent, ...selected.map(b => b.textContent)].join(', ');
  table.tBodies[0].replaceChildren(...data.map(({ label, prompt, [metric]: rates }) => {
    const row = document.createElement('tr');
    const title = document.createElement('th');
    title.scope = 'row';
    title.textContent = label;
    if (prompt) {
      const length = document.createElement('span');
      length.textContent = prompt + '-token prompt';
      title.append(length);
    }
    row.append(title);
    row.dataset.hardware = hardware + (label.includes('×') ? ' · Two independent groups, one request each' : '');
    for (const value of [...rates.map(rate => rate.toFixed(decimals)), (rates[0] / rates[1]).toFixed(2)]) {
      row.insertCell().textContent = value;
    }
    return row;
  }));
  drawChart(table, comparisonEngines, 'tok/s', 3);
}

function bindComparison(selector, render) {
  const section = document.querySelector(selector);
  const active = key => section.querySelector('[data-' + key + '][aria-pressed=true]').dataset[key];
  section.querySelectorAll('.switch button').forEach(button => {
    button.addEventListener('click', () => {
      if (button.getAttribute('aria-pressed') === 'true') return;
      button.parentElement.querySelector('[aria-pressed=true]').setAttribute('aria-pressed', 'false');
      button.setAttribute('aria-pressed', 'true');
      render(section, active);
    });
  });
  render(section, active);
}

bindComparison('#results', (section, active) => {
  const metric = active('metric');
  const useIntel = active('cpu') === 'intel';
  const data = useIntel ? intel : ryzen;
  const hardware = useIntel ? 'Intel Core i7-13700 · 4 P-core threads · Linux · native CPU builds' : section.dataset.hardware;
  compare(section, data, metric, 2, hardware);
  const peak = Math.max(...data.map(row => row[metric][0] / row[metric][1]));
  document.querySelector('#peak').textContent = 'Up to ' + peak.toFixed(2) + '× faster';
});

bindComparison('#scale', (section, active) => {
  const metric = active('rate');
  const model = active('scale');
  const weights = model === 'llama' ? '68.26 GiB' : '32.42 GiB';
  const timing = metric === 'decode' ? 'Decode per request' : 'Combined output including prompt time';
  compare(section, scalingModels[model], metric, 4, section.dataset.hardware + ' · ' + weights + ' Q8 weights · ' + timing);
});

const gpu = document.querySelector('#gpu-comparison');
const engines = [...gpu.tHead.rows[0].cells].slice(1).map(cell => ({
  column: cell.cellIndex, label: cell.textContent,
}));
drawChart(gpu, engines, 'tok/s');

const speechTables = document.querySelectorAll('#speech table');
drawChart(speechTables[0], [{ column: 1, label: 'execLLM' }, { column: 2, label: 'Baseline' }], 's', 3);


const tooltip = document.querySelector('#hardware-tooltip');
let activeHardware = null;
let dismissTimer;
function hideHardware() {
  clearTimeout(dismissTimer);
  if (activeHardware) {
    activeHardware.removeAttribute('aria-describedby');
    activeHardware.setAttribute('aria-expanded', 'false');
  }
  activeHardware = null;
  tooltip.hidden = true;
}
function showHardware(button) {
  hideHardware();
  activeHardware = button;
  tooltip.textContent = button.dataset.hardware;
  tooltip.hidden = false;
  button.setAttribute('aria-describedby', tooltip.id);
  button.setAttribute('aria-expanded', 'true');
  const anchor = button.getBoundingClientRect();
  const bounds = tooltip.getBoundingClientRect();
  tooltip.style.left = `${Math.min(Math.max(12, anchor.right - bounds.width), innerWidth - bounds.width - 12)}px`;
  tooltip.style.top = `${anchor.bottom + bounds.height + 16 < innerHeight ? anchor.bottom + 8 : Math.max(12, anchor.top - bounds.height - 8)}px`;
}
function hardwareTrigger(target) {
  return target.closest('button.chart-value[data-hardware]');
}
document.addEventListener('pointerover', event => {
  const button = hardwareTrigger(event.target);
  if (button && !button.contains(event.relatedTarget)) showHardware(button);
});
document.addEventListener('pointerout', event => {
  const button = hardwareTrigger(event.target);
  if (button && !button.contains(event.relatedTarget)) dismissTimer = setTimeout(hideHardware, 160);
});
document.addEventListener('focusin', event => {
  const button = hardwareTrigger(event.target);
  if (button) showHardware(button);
});
document.addEventListener('focusout', event => {
  if (hardwareTrigger(event.target)) hideHardware();
});
document.addEventListener('click', event => {
  const button = hardwareTrigger(event.target);
  if (button) showHardware(button);
  else if (!event.target.closest('#hardware-tooltip')) hideHardware();
});
tooltip.addEventListener('mouseenter', () => clearTimeout(dismissTimer));
tooltip.addEventListener('mouseleave', hideHardware);
document.addEventListener('keydown', event => { if (event.key === 'Escape') hideHardware(); });
window.addEventListener('scroll', () => {
  if (!activeHardware) return;
  const anchor = activeHardware.getBoundingClientRect();
  if (anchor.bottom < 0 || anchor.top > innerHeight) hideHardware();
  else showHardware(activeHardware);
}, { passive: true });
window.addEventListener('resize', hideHardware);

// Motion is finite and pauses under the system's reduced-motion preference.
if (!reducedMotion.matches) {
  document.querySelector('.hero h1').animate(
    [{ clipPath: 'inset(0 0 100% 0)', transform: 'translateY(8px)' }, { clipPath: 'inset(0)', transform: 'translateY(0)' }],
    { duration: 650, easing: 'cubic-bezier(.16,1,.3,1)' }
  );
}
reducedMotion.addEventListener('change', event => {
  if (event.matches) document.getAnimations().forEach(animation => animation.cancel());
});

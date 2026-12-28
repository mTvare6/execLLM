const benchmarks = [
  { label: 'Q8', prompt: 64, prefill: [760.20, 320.54], decode: [54.25, 47.52] },
  { label: 'Q8', prompt: 512, prefill: [776.01, 384.35], decode: [51.97, 45.88] },
  { label: 'Q4', prompt: 64, prefill: [815.98, 407.14], decode: [78.82, 68.27] },
  { label: 'Q4', prompt: 512, prefill: [841.42, 458.52], decode: [74.47, 65.46] },
];
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
function animateChart(figure, previousWidths = null) {
  figure.classList.remove('chart-pending');
  if (reducedMotion.matches) return;
  figure.querySelectorAll('.chart-bar').forEach((bar, index) => {
    bar.animate(
      [{ width: previousWidths?.[index] || '0%' }, { width: bar.style.width }],
      { duration: previousWidths ? 480 : 780, delay: previousWidths ? 0 : index * 35, fill: 'backwards', easing: 'cubic-bezier(.16,1,.3,1)' }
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
function drawChart(table, series, unit, direction, gainColumn = null) {
  const holder = table.parentElement;
  const previousFigure = holder.querySelector('.performance-chart');
  const previousWidths = previousFigure ? [...previousFigure.querySelectorAll('.chart-bar')].map(bar => `${bar.getBoundingClientRect().width / bar.parentElement.getBoundingClientRect().width * 100}%`) : null;
  if (previousFigure) chartObserver.unobserve(previousFigure);
  previousFigure?.remove();
  const rows = [...table.tBodies[0].rows];
  const maximum = Math.max(...rows.flatMap(row => series.map(item => Number(row.cells[item.column].textContent))));
  const figure = document.createElement('figure');
  figure.className = 'performance-chart';
  if (!previousWidths) figure.classList.add('chart-pending');
  const caption = table.caption?.classList.contains('sr-only') ? '' : table.caption?.textContent.trim();
  if (caption) {
    const title = document.createElement('figcaption');
    title.textContent = caption;
    figure.append(title);
  }
  const meta = document.createElement('div');
  meta.className = 'chart-meta';
  if (series.length > 1) {
    const legend = document.createElement('div');
    legend.className = 'chart-legend';
    series.forEach((item, index) => {
      const key = document.createElement('span');
      key.className = `series-${index}`;
      key.textContent = item.label;
      legend.append(key);
    });
    meta.append(legend);
  }
  if (series.length > 1) figure.append(meta);
  rows.forEach(row => {
    const group = document.createElement('div');
    group.className = 'chart-row';
    const heading = document.createElement('div');
    heading.className = 'chart-row-heading';
    const label = document.createElement('span');
    label.className = 'chart-label';
    label.textContent = [...row.cells[0].childNodes].map(node => node.textContent.trim()).filter(Boolean).join(' · ');
    if (table.tHead.rows[0].cells[0].textContent.trim() === 'Nodes') {
      label.textContent += label.textContent === '1' ? ' node' : ' nodes';
    }
    heading.append(label);
    if (gainColumn !== null) {
      const gain = document.createElement('span');
      gain.className = 'chart-gain';
      gain.textContent = `${row.cells[gainColumn].textContent}×`;
      heading.append(gain);
    }
    const rowHardware = row.querySelector('td:empty[data-hardware]')?.dataset.hardware || table.closest('section').dataset.hardware;
    if (!row.cells[0].classList.contains('sr-only')) group.append(heading);
    series.forEach((item, index) => {
      const cell = row.cells[item.column];
      const hardware = cell.dataset.hardware || rowHardware;
      const numeric = Number(cell.textContent.trim());
      const text = cell.dataset.display || cell.textContent.trim();
      const line = document.createElement('div');
      line.className = `chart-line series-${index}`;
      line.setAttribute('aria-label', `${item.label}: ${text} ${unit}`);
      const track = document.createElement('div');
      track.className = 'chart-track';
      track.setAttribute('aria-hidden', 'true');
      const bar = document.createElement('div');
      bar.className = 'chart-bar';
      bar.style.width = `${numeric / maximum * 100}%`;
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
        value.setAttribute('aria-label', `${item.label}: ${text} ${unit}. Hardware details`);
      }
      value.append(document.createTextNode(text));
      const unitLabel = document.createElement('small');
      unitLabel.className = 'value-unit';
      unitLabel.textContent = unit;
      value.append(document.createTextNode(' '), unitLabel);
      line.append(track, value);
      group.append(line);
    });
    figure.append(group);
  });
  table.hidden = true;
  holder.append(figure);
  if (previousWidths) animateChart(figure, previousWidths);
  else chartObserver.observe(figure);
}
const chart = document.querySelector('#comparisons');
function showMetric(metric) {
  chart.replaceChildren(...benchmarks.map(({ label, prompt, [metric]: values }) => {
    const row = document.createElement('tr');
    row.innerHTML = `<th scope="row">${label}<span>${prompt}-token prompt</span></th><td>${values[0].toFixed(2)}</td><td>${values[1].toFixed(2)}</td><td>${(values[0] / values[1]).toFixed(2)}</td>`;
    return row;
  }));
  drawChart(chart.closest('table'), [{ column: 1, label: 'execLLM' }, { column: 2, label: 'llama.cpp' }], 'tok/s', 'higher', 3);
  document.querySelector('#peak').textContent = metric === 'prefill' ? 'Up to 2.37× faster' : 'Up to 1.15× faster';
  document.querySelectorAll('[data-metric]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.metric === metric)));
}
document.querySelectorAll('[data-metric]').forEach(button => button.addEventListener('click', () => showMetric(button.dataset.metric)));
showMetric('prefill');
const gpu = document.querySelector('#gpu-comparison');
const engines = [...gpu.tHead.rows[0].cells].slice(1).map(cell => ({
  column: cell.cellIndex, label: cell.textContent,
}));
drawChart(gpu, engines, 'tok/s', 'higher');

const largeTables = document.querySelectorAll('[aria-labelledby="large-title"] table');
const scalingModels = {
  llama: {
    summary: 'Llama 2 70B across CPU workstations. A 68 GiB model payload, with 31 GiB RAM per machine.',
    generation: [['4', '0.289', '1.00'], ['8', '0.409', '1.42']],
    throughput: [['One four-node group', '0.208', '1.00'], ['Two four-node groups', '0.370', '1.78']],
  },
  qwen: {
    summary: 'Qwen3-32B runs across CPU workstations, with a model payload larger than the memory of any one node.',
    generation: [['2', '0.782', '1.00'], ['4', '1.174', '1.50']],
    throughput: [['One two-node group', '0.541', '1.00'], ['Two two-node groups', '1.041', '1.92']],
  },
};
function showScale(name) {
  const data = scalingModels[name];
  document.querySelector('#scale-summary').textContent = data.summary;
  [data.generation, data.throughput].forEach((rows, index) => {
    largeTables[index].tBodies[0].replaceChildren(...rows.map(values => {
      const row = document.createElement('tr');
      values.forEach((value, col) => {
        const cell = document.createElement(col ? 'td' : 'th');
        cell.textContent = value;
        if (!col) cell.scope = 'row';
        row.append(cell);
      });
      return row;
    }));
    drawChart(largeTables[index], [{ column: 1, label: index ? 'Aggregate throughput' : 'Decode' }], 'tok/s', 'higher', 2);
  });
  document.querySelectorAll('[data-scale]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.scale === name)));
}
document.querySelectorAll('[data-scale]').forEach(button => button.addEventListener('click', () => showScale(button.dataset.scale)));
showScale('llama');
const speechTables = document.querySelectorAll('#speech table');
drawChart(speechTables[0], [{ column: 1, label: 'execLLM' }, { column: 2, label: 'Baseline' }], 's', 'lower', 3);
drawChart(document.querySelector('#devices table'), [{ column: 1, label: 'Generation' }], 'tok/s', 'higher');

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

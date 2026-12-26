import { beijing, sceneAt, scenes, imagePath, nextBoundary } from './clock.js';

const el = id => document.getElementById(id);
const compact = matchMedia('(max-width: 900px)');
const quiet = matchMedia('(prefers-reduced-motion: reduce)');
const choices = document.querySelectorAll('[data-scene]');
const formats = document.querySelectorAll('[data-size]');
const pair = n => String(n).padStart(2, '0');
let selection = 'auto', layout = 'fit', still = quiet.matches;
let offset = 0, lastSync = 0, previous = '', requestID = 0, activeSlot = -1;
let retryTimer, pending = false;
const time = () => Date.now() + offset;

function render(force = false) {
  const ms = time();
  const auto = selection === 'auto';
  const scene = auto ? sceneAt(ms) : scenes.find(s => s.key === selection);
  const small = layout === 'fit' ? compact.matches : layout === 'phone';
  const variant = (small ? '-mobile' : '') + (still ? '-still' : '');
  const path = imagePath(selection, variant);
  const slot = nextBoundary(ms);
  const newSlot = auto && slot !== activeSlot && activeSlot > 0;
  activeSlot = slot;
  document.body.dataset.scene = scene.key;
  el('frame').dataset.format = small ? 'phone' : 'wide';
  el('motion').querySelector('use').setAttribute('href', still ? '#play' : '#still');
  el('motion').querySelector('span').textContent = still ? '播放动画' : '切换静帧';
  el('open').href = path;
  for (const b of choices) b.setAttribute('aria-pressed', String(b.dataset.scene === 'auto' ? auto : b.dataset.scene === scene.key));
  for (const b of formats) b.setAttribute('aria-pressed', String(layout === b.dataset.size));
  const caption = auto
    ? '此刻' + scene.name + '，' + pair(scene.end) + ':00 转入' + sceneAt(slot).name
    : '预览' + scene.name + ' · ' + pair(scene.start) + ':00 – ' + pair(scene.end) + ':00';
  if (el('caption').textContent !== caption) el('caption').textContent = caption;
  if (previous === path && !newSlot && !force) return;
  previous = path;
  const ticket = ++requestID;
  clearTimeout(retryTimer);
  el('frame').setAttribute('aria-busy', 'true');
  el('retry').hidden = true;
  const picture = new Image();
  picture.id = 'art';
  picture.alt = scene.name + ' · 丙等天才。青衫散修立于松下，灵草园记录近一年的 GitHub 贡献。';
  picture.onload = () => {
    if (ticket !== requestID) return;
    el('art').replaceWith(picture);
    el('status').hidden = true;
    el('frame').setAttribute('aria-busy', 'false');
  };
  picture.onerror = () => {
    if (ticket !== requestID) return;
    el('art').hidden = true;
    el('frame').setAttribute('aria-busy', 'false');
    el('status').hidden = false;
    el('status').querySelector('span').textContent = '画卷暂时无法加载';
    el('retry').hidden = false;
    retryTimer = setTimeout(() => { if (!document.hidden) render(true); }, 30000);
  };
  // 跨过边界时主动触发新请求，避免当前标签复用同一张已解码的图。
  picture.src = path + (auto && (newSlot || force) ? '?slot=' + slot : '');
}

function tick() {
  const now = time();
  el('time').textContent = beijing(now).toISOString().slice(11, 19);
  if (activeSlot !== nextBoundary(now)) render();
}

async function sync() {
  if (pending) return;
  pending = true;
  try {
    const start = Date.now();
    const response = await fetch('/clock.json', {cache: 'no-store', signal: AbortSignal.timeout(6000)});
    if (!response.ok) throw new Error('clock');
    const data = await response.json();
    offset = data.now - (start + Date.now()) / 2;
    lastSync = Date.now();
    el('snapshot').textContent = data.snapshot.replaceAll('-', '.');
  } catch {
    if (!lastSync) el('snapshot').textContent = '暂不可用';
  } finally {
    pending = false;
    tick();
  }
}

for (const button of choices) button.onclick = () => { selection = button.dataset.scene; render(); };
for (const button of formats) button.onclick = () => { layout = button.dataset.size; render(); };
el('motion').onclick = () => { still = !still; render(); };
el('retry').onclick = () => render(true);
quiet.addEventListener('change', () => { still = quiet.matches; render(); });
compact.addEventListener('change', () => render());
document.addEventListener('visibilitychange', () => {
  if (document.hidden) return;
  tick();
  if (Date.now() - lastSync > 60000) sync();
  if (!el('retry').hidden) render(true);
});
window.addEventListener('pageshow', e => { if (e.persisted) sync(); });
tick();
sync();
setInterval(() => {
  if (document.hidden) return;
  tick();
  if (!lastSync && Date.now() % 60000 < 1000) sync();
}, 1000);

import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { variants, scenes, sceneAt, nextBoundary, imagePath } from '../public/clock.js';
import bundled from '../../assets/valley/snapshot.json' with {type: 'json'};
const base = new URL(process.argv[2] || 'http://127.0.0.1:8787/');
const request = (path, options = {}) => fetch(new URL(path, base), { redirect: 'error', signal: AbortSignal.timeout(30000), ...options });
const html = await request('/');
assert.equal(html.status, 200);
assert.match(await html.text(), /山谷四时/);
const clock = await (await request('/clock.json')).json();
console.log(base.origin, clock);
assert.equal(sceneAt(clock.now).key, clock.scene);
assert.equal(nextBoundary(clock.now), clock.next);
const catalog = clock.snapshot === bundled.snapshot ? bundled : await (await fetch(
  'https://raw.githubusercontent.com/CWDONG404/CWDONG404/main/assets/valley/snapshot.json',
  {signal: AbortSignal.timeout(12000)})).json();
assert.equal(clock.snapshot, catalog.snapshot);
const live = {};
async function verify(path, file) {
  const res = await request(path);
  const name = file.slice(5);
  assert.equal(res.status, 200, path + ' status: ' + res.status);
  assert.match(res.headers.get('content-type') || '', /image\/svg\+xml/i, path);
  assert.match(res.headers.get('cache-control') || '', /no-cache/, path);
  assert.match(res.headers.get('cache-control') || '', /(?:^|,\s*)max-age=0(?:,|$)/, path);
  const bytes = Buffer.from(await res.arrayBuffer());
  assert.equal(createHash('sha256').update(bytes).digest('hex'), catalog.files[name], path);
  assert.equal(res.headers.get('x-valley-snapshot'),catalog.snapshot);
  if (catalog === bundled) assert.equal(bytes.compare(readFileSync(new URL('../.assets' + file, import.meta.url))), 0);
  assert.equal(res.headers.get('x-valley-scene'), file.split('/').at(-1).split(/[.-]/)[0]);
  const tag = res.headers.get('etag');
  assert.ok(tag && tag.includes(catalog.files[name]), path + ': ' + tag);
  return tag;
}
for (const s of scenes) {
  await Promise.all(variants.map(async v => {
    const p = imagePath(s.key, v);
    live[p] = await verify(p,p);
  }));
  console.log(s.name + ' · 原图 4/4');
}
await Promise.all(variants.map(async v => {
  const p = imagePath('auto', v);
  const now = await (await request('/clock.json')).json();
  const file = imagePath(now.scene, v);
  const tag = await verify(p, file);
  const h = await request(p,{method:'HEAD'});
  assert.equal(h.status, 200);
  assert.equal(h.headers.get('etag'),tag);
  const match = await request(p,{headers:{'If-None-Match':tag}});
  assert.equal(match.status,304, p + ' same scene returned ' + match.status);
  const other = imagePath(now.scene === 'night' ? 'dusk' : 'night', v);
  const changed = await request(p,{headers:{'If-None-Match':live[other]}});
  assert.equal(changed.status,200);
  assert.equal(changed.headers.get('etag'), tag);
  await changed.arrayBuffer();
  console.log(p, h.headers.get('x-valley-scene'), h.headers.get('x-valley-source'), h.headers.get('x-valley-snapshot'), 'GET/HEAD/304/200');
}));
assert.equal((await request('/not-a-preview-page')).status,404);
console.log('OK · 16 个指定画面、4 个动态入口、时间与缓存');

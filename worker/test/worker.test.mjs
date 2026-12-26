import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { sceneAt, nextBoundary, imagePath, variants } from '../public/clock.js';
import { serve } from '../src/worker.js';
import catalog from '../../assets/valley/snapshot.json' with { type: 'json' };

const read = file => {
  const source = file.startsWith('/art/') ? '../../assets/valley/' + file.slice(5) : '../public' + file;
  return Buffer.from(readFileSync(new URL(source, import.meta.url),'utf8').replaceAll('\r\n','\n'));
};
const t = s => Date.parse('2026-12-26T' + s + '+08:00');
const env = { ASSETS: { fetch(url) {
  assert.equal(url.origin, 'https://test.example');
  assert.equal(url.search, '');
  return new Response(read(url.pathname), {headers: {'Content-Type': 'text/html', ETag: '"stale"'}});
} } };
const request = (path, ms, options, bindings = env) =>
  serve(new Request('https://test.example' + path, options), bindings, ms);
const expectScenes = ['night', 'dawn', 'day', 'dusk', 'night'];
const boundaries = [0, 300, 480, 1020, 1140, 1740];

test('分秒边界、跨午夜、跨年与闰日均按北京时间选择', () => {
  for (const day of ['2026-12-26', '2026-12-31', '2028-02-29']) {
    const start = Date.parse(day + 'T00:00:00+08:00');
    for (let minute = 0; minute < 1440; minute++) {
      const index = boundaries.findIndex(n => minute < n);
      for (const offset of [0, 59999]) {
        const ms = start + minute * 60000 + offset;
        assert.equal(sceneAt(ms).key, expectScenes[index - 1]);
        assert.equal(nextBoundary(ms), start + boundaries[index] * 60000);
      }
    }
  }
});

test('四个固定入口与 16 张指定场景图片逐字节一致，查询参数不能修改时段', async () => {
  const tags = new Set();
  for (const [hour, key] of [['05', 'dawn'], ['08', 'day'], ['17', 'dusk'], ['19', 'night']]) {
    for (const v of variants) {
      const path = imagePath('auto', v);
      const fixed = imagePath(key, v);
      const now = t(hour + ':00');
      const raw = read(fixed);
      const res = await request(path + '?scene=dusk&hour=11', now);
      assert.equal(res.status, 200);
      assert.equal(res.headers.get('X-Valley-Scene'), key);
      assert.match(res.headers.get('Content-Type'), /^image\/svg\+xml/);
      assert.match(res.headers.get('Cache-Control'), /no-cache/);
      assert.match(res.headers.get('Cache-Control'), /(?:^|,\s*)max-age=0(?:,|$)/);
      assert.equal(res.headers.get('Cloudflare-CDN-Cache-Control'), 'no-store');
      assert.deepEqual(Buffer.from(await res.arrayBuffer()), raw);
      assert.deepEqual(Buffer.from(await (await request(fixed, t('04:00'))).arrayBuffer()), raw);
      const tag = res.headers.get('ETag');
      const digest = createHash('sha256').update(raw).digest('hex');
      assert.ok(tag.includes(digest));
      assert.equal(catalog.files[fixed.slice(5)], digest);
      tags.add(tag);
      const head = await request(path, now, {method: 'HEAD'});
      assert.equal(head.headers.get('ETag'), tag);
      assert.equal(head.headers.get('Cache-Control'), res.headers.get('Cache-Control'));
      assert.equal(head.body, null);
      for (const match of [tag, tag.substring(2), '"other", ' + tag, '*']) {
        const cached = await request(path, now, {headers: {'If-None-Match': match}});
        assert.equal(cached.status, 304);
        assert.equal(cached.body, null);
        assert.equal(cached.headers.get('ETag'), tag);
        assert.equal(cached.headers.get('Cache-Control'), res.headers.get('Cache-Control'));
      }
    }
  }
  assert.equal(tags.size, 16);
});

test('跨时段复用旧校验值必定返回新图，未来时间的 If-Modified-Since 也不会挡住换景', async () => {
  for (const hour of ['05','08','17','19']) {
    for (const v of variants) {
      const ms = t(hour + ':00');
      const path = imagePath('auto', v);
      const last = await request(path, ms - 1, {method: 'HEAD'});
      const oldTag = last.headers.get('ETag');
      const next = await request(path, ms, {headers: {
        'If-None-Match': oldTag, 'If-Modified-Since': 'Thu, 01 Jan 2099 00:00:00 GMT'
      }});
      assert.equal(next.status, 200);
      assert.notEqual(next.headers.get('ETag'), oldTag);
      assert.notEqual(next.headers.get('X-Valley-Scene'), last.headers.get('X-Valley-Scene'));
      assert.equal((await next.arrayBuffer()).byteLength, read(imagePath(sceneAt(ms).key, v)).length);
    }
  }
});

test('预览时钟返回服务端当前时段、下一边界和固定快照', async () => {
  const now = t('18:59:59');
  const clock = await request('/clock.json', now);
  assert.equal(clock.headers.get('Cache-Control'), 'no-store');
  assert.deepEqual(await clock.json(), {now, scene:'dusk', next:t('19:00'), snapshot:catalog.snapshot});
});

test('未知路径和写请求被拒绝，失败响应不缓存', async () => {
  for (const path of ['/account', '/valley-night.svg', '/art/cloud.svg', '/wrangler.jsonc', '/art/../src/worker.js']) {
    assert.equal((await request(path, 0)).status, 404);
  }
  for (const method of ['POST', 'PUT', 'DELETE']) {
    assert.equal((await request('/valley.svg', 0, {method})).status, 405);
  }
  const res = await request('/valley.svg', 0, {}, {ASSETS: {fetch: () => new Response(null, {status:404})}});
  assert.equal(res.status, 503);
  assert.equal(res.headers.get('Cache-Control'), 'no-store');
});

// 用与正式入口相同的读图逻辑模拟第二天发布、断网和静态资源分发不同步。
function upstream() {
  const saved = new Map();
  const writes = [];
  const data = structuredClone(catalog);
  data.snapshot = '2099-01-01 08:17';
  const next = Buffer.from(read('/art/night.svg').toString().replace(catalog.snapshot, data.snapshot));
  data.files['night.svg'] = createHash('sha256').update(next).digest('hex');
  const io = {
    cache: {
      match: async key => saved.get(key)?.clone(),
      put: async (key, value) => saved.set(key, value)
    },
    save: task => writes.push(task),
    fetch: async url => {
      const parsed = new URL(url);
      assert.equal(parsed.host, 'raw.githubusercontent.com');
      if (url.endsWith('snapshot.json')) return Response.json(data);
      assert.equal(parsed.pathname, '/CWDONG404/CWDONG404/main/assets/valley/night.svg');
      assert.equal(parsed.searchParams.get('rev'), data.files['night.svg']);
      return new Response(next);
    }
  };
  const image = (moment = t('20:00'), headers) => serve(
    new Request('https://test.example/valley.svg?scene=day', {headers}), env, moment, io
  );
  return {data, io, saved, writes, next, image};
}

test('无需重新部署，第二天的新日历替换旧版本，断网时仍按时选景', async () => {
  const {io, saved, writes, next, image} = upstream();
  const tag = (await request('/valley.svg',t('20:00'))).headers.get('ETag');
  const updated = await image(t('20:00'), {'If-None-Match':tag});
  assert.equal(updated.status, 200);
  assert.equal(updated.headers.get('X-Valley-Source'),'github');
  assert.notEqual(updated.headers.get('ETag'),tag);
  assert.deepEqual(Buffer.from(await updated.arrayBuffer()), next);
  await Promise.all(writes);
  assert.equal(saved.size, 1);
  io.fetch = async () => { throw new Error('离线'); };
  const savedNight = await image();
  assert.equal(savedNight.headers.get('X-Valley-Source'),'cache');
  assert.deepEqual(Buffer.from(await savedNight.arrayBuffer()), next);
  const morning = await image(t('05:00'));
  assert.equal(morning.headers.get('X-Valley-Source'),'bundle');
  assert.equal(morning.headers.get('X-Valley-Scene'),'dawn');
  assert.deepEqual(Buffer.from(await morning.arrayBuffer()), read('/art/dawn.svg'));
});

test('半成品、摘要不符、超限响应均不覆盖有效画卷', async () => {
  const {io, saved, data, image} = upstream();
  const manifest = JSON.stringify(data);
  for (const invalid of [new Response('<svg>'),new Response('bad',{status:404}),new Response('x'.repeat(2097153))]) {
    io.fetch = async u => u.endsWith('snapshot.json') ? new Response(manifest) : invalid;
    assert.equal((await image()).headers.get('X-Valley-Source'),'bundle');
    assert.equal(saved.size,0);
  }
  delete data.files['dawn.svg'];
  for (const invalid of ['{}',JSON.stringify(data),'invalid JSON','0'.repeat(9000)]) {
    io.fetch = async () => new Response(invalid);
    assert.equal((await image()).headers.get('X-Valley-Source'),'bundle');
    assert.equal(saved.size,0);
  }
});

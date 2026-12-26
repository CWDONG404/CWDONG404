import bundled from '../../assets/valley/snapshot.json' with {type: 'json'};

// 只读取本仓库中已发布的公开文件。不向上游转发访客的请求头、查询参数或 Cookie。
const source = 'https://raw.githubusercontent.com/CWDONG404/CWDONG404/main/assets/valley/';
const expected = Object.keys(bundled.files);
const warn = (message, error) => console.warn(JSON.stringify({message, error: error.name}));

async function download(io, file, limit, seconds) {
  const res = await io.fetch(source + file, {
    redirect: 'error',
    signal: AbortSignal.timeout(2200),
    cf: {cacheEverything: true, cacheTtlByStatus: {'200': seconds, '400-599': -1}}
  });
  if (res.status !== 200 || !res.body || Number(res.headers.get('Content-Length')) > limit) {
    await res.body?.cancel();
    throw new Error('上游不可用');
  }
  const reader = res.body.getReader();
  const bytes = new Uint8Array(limit);
  let length = 0;
  while (true) {
    const {done, value} = await reader.read();
    if (done) return bytes.subarray(0, length);
    if (length + value.byteLength > limit) {
      await reader.cancel();
      throw new Error('文件超出预期范围');
    }
    bytes.set(value, length);
    length += value.byteLength;
  }
}

export async function latest(io) {
  if (!io) return bundled;
  try {
    const raw = await download(io, 'snapshot.json', 8192, 180);
    const data = JSON.parse(new TextDecoder().decode(raw));
    if (!/^\d{4}-\d\d-\d\d \d\d:\d\d$/.test(data.snapshot) ||
        data.snapshot < bundled.snapshot ||
        Object.keys(data.files).length !== expected.length ||
        !expected.every(k => /^[a-f0-9]{64}$/.test(data.files[k]))) {
      throw new Error('快照清单不完整');
    }
    return data;
  } catch (error) {
    warn('使用最近可用的贡献日历', error);
    return bundled;
  }
}

async function readPrevious(io, cacheKey) {
  try {
    const res = await io.cache.match(cacheKey);
    if (res) return {snapshot: res.headers.get('X-Valley-Snapshot'),
                     hash: res.headers.get('X-Valley-Hash'), body: res.body, source: 'cache'};
  } catch (error) {
    warn('读取画卷缓存失败', error);
  }
}

// 选景在前，读取日历在后。缓存按具体画卷分开，跨时段不会退回上一幅天色。
export async function resolveArt(file, origin, io) {
  const fallback = {snapshot: bundled.snapshot, hash: bundled.files[file], source: 'bundle'};
  if (!io) return fallback;
  const key = new URL('/_calendar/' + file, origin).href;
  const [manifest, saved] = await Promise.all([latest(io), readPrevious(io, key)]);
  const hash = manifest.files[file];
  if (saved && (saved.hash === hash || saved.snapshot > manifest.snapshot)) return saved;
  if (fallback.hash === hash) return fallback;
  try {
    const bytes = await download(io, file + '?rev=' + hash, 2 * 1024 * 1024, 86400);
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
    const hex = Array.from(digest, b => b.toString(16).padStart(2,'0')).join('');
    if (hash !== hex) throw new Error('摘要校验失败');
    const response = new Response(bytes, {headers: {
      'Cache-Control': 'public, max-age=604800',
      'X-Valley-Snapshot': manifest.snapshot,
      'X-Valley-Hash': hash
    }});
    io.save(io.cache.put(key, response).catch(e => warn('更新画卷缓存失败', e)));
    return {snapshot: manifest.snapshot, hash, body: bytes, source: 'github'};
  } catch (error) {
    warn('未能取得完整新图，保留同一时段的旧日历', error);
    return saved && saved.snapshot >= fallback.snapshot ? saved : fallback;
  }
}

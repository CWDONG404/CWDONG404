import { sceneAt, nextBoundary, imagePath, variants } from '../public/clock.js';
import catalog from '../../assets/valley/snapshot.json' with {type: 'json'};
import { latest, resolveArt } from './calendar.js';

const dynamic = new Map(variants.map(variant => [imagePath('auto', variant), variant]));
const pageFiles = new Set(['/index.html', '/preview.js', '/clock.js', '/style.css', '/seal.svg']);
const common = {
  'X-Content-Type-Options': 'nosniff',
  'X-Robots-Tag': 'noindex, nofollow',
  'Referrer-Policy': 'no-referrer'
};
const changing = {
  ...common,
  // GitHub 图片代理的 Fastly 缓存需要明确的 max-age，单独 no-cache 仍可能沿用默认过期时间。
  'Cache-Control': 'max-age=0, no-cache, must-revalidate',
  'Cloudflare-CDN-Cache-Control': 'no-store'
};
const svgPolicy = "default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'";
const pagePolicy = "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'";

function fail(status, headers = {}) {
  return new Response(null, { status, headers: { ...common, 'Cache-Control': 'no-store', ...headers } });
}

// 先选中当下的资源，再评估访客的缓存校验值。禁止把旧场景的条件请求透传给静态资源。
function isCurrent(header, tag) {
  if (!header) return false;
  return header.split(',').some(value => {
    const normalized = value.trim().replace(/^W\//, '');
    return normalized === '*' || normalized === tag;
  });
}

export async function serve(request, env, now, io = null) {
  if (request.method !== 'GET' && request.method !== 'HEAD') return fail(405, { Allow: 'GET, HEAD' });
  const url = new URL(request.url);
  const path = url.pathname;
  const head = request.method === 'HEAD';
  if (path === '/clock.json') {
    const value = { now, next: nextBoundary(now), scene: sceneAt(now).key, snapshot: (await latest(io)).snapshot };
    return new Response(head ? null : JSON.stringify(value), {
      headers: { ...changing, 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' }
    });
  }

  const auto = dynamic.has(path);
  const file = auto ? imagePath(sceneAt(now).key, dynamic.get(path)) : (path === '/' ? '/index.html' : path);
  const filename = file.slice('/art/'.length);
  const art = file.startsWith('/art/') && Object.hasOwn(catalog.files, filename);
  if (!art && !pageFiles.has(file)) return fail(404);

  const headers = new Headers(changing);
  if (art) {
    const name = filename.slice(0,-4);
    const current = await resolveArt(filename, url.origin, io);
    const tag = '"' + name + '-' + current.hash + '"';
    headers.set('Content-Type', 'image/svg+xml; charset=utf-8');
    headers.set('ETag', 'W/' + tag);
    headers.set('X-Valley-Snapshot', current.snapshot);
    headers.set('X-Valley-Source', current.source);
    headers.set('X-Valley-Scene', name.split('-')[0]);
    headers.set('Content-Security-Policy', svgPolicy);
    if (isCurrent(request.headers.get('If-None-Match'), tag)) return new Response(null, { status: 304, headers });
    if (head) return new Response(null, { headers });
    if (current.body) return new Response(current.body, { headers });
  } else {
    headers.set('Content-Security-Policy', pagePolicy);
  }

  // 页面和备用图片始终可从同一部署内的静态资源读取。
  const response = await env.ASSETS.fetch(new URL(file, url.origin));
  if (response.status !== 200) return fail(503, { 'Retry-After': '30' });
  if (!art) headers.set('Content-Type', response.headers.get('Content-Type') || 'application/octet-stream');
  return new Response(head ? null : response.body, { headers });
}

export default {
  fetch(request, env, ctx) {
    return serve(request, env, Date.now(), {
      fetch: (url, init) => fetch(url, init),
      cache: caches.default,
      save: task => ctx.waitUntil(task)
    });
  }
};

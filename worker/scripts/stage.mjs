import { mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { strict as assert } from 'node:assert';
import { scenes, variants, imagePath } from '../public/clock.js';
import catalog from '../../assets/valley/snapshot.json' with {type: 'json'};

// 为当前部署保留一整套随包画卷。只复制白名单文件，不把源码、日志或本地配置发布出去。
const staged = new URL('../.assets/', import.meta.url);
const original = new URL('../../assets/valley/', import.meta.url);
const pageFiles = ['clock.js', 'index.html', 'preview.js', 'seal.svg', 'style.css'];
mkdirSync(new URL('art/', staged), {recursive: true});
for (const p of pageFiles) {
  writeFileSync(new URL(p, staged), readFileSync(new URL('../public/' + p, import.meta.url)));
}
const names = [];
for (const scene of scenes) {
  for (const variant of variants) {
    const file = imagePath(scene.key, variant).slice('/art/'.length);
    const svg = readFileSync(new URL(file, original), 'utf8').replaceAll('\r\n','\n');
    assert.ok(svg.includes(' · ' + scene.name + '</title>') && svg.includes('贡献快照，' + catalog.snapshot + ' 北京时间'));
    assert.equal(createHash('sha256').update(svg).digest('hex'),catalog.files[file],file);
    assert.equal(/<animate|@keyframes/.test(svg), !variant.endsWith('still'));
    assert.doesNotMatch(svg, /<script\b|<foreignObject\b|\son\w+\s*=|\bhref\s*=\s*["'](?!data:image\/|#)/i);
    writeFileSync(new URL('art/' + file, staged), svg);
    names.push(file);
  }
}
assert.deepEqual(Object.keys(catalog.files).sort(),names.sort());
assert.deepEqual(readdirSync(new URL('art/', staged)).sort(),names);
assert.deepEqual(readdirSync(staged).sort(),['art',...pageFiles].sort());
console.log('已经验证全部画卷，备用日历快照 ' + catalog.snapshot + ' 北京时间');

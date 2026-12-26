import { chromium } from 'playwright-core';
import { mkdirSync } from 'node:fs';
import assert from 'node:assert/strict';
import { scenes, imagePath } from '../public/clock.js';
const origin = new URL(process.argv[2] || 'http://127.0.0.1:8787/');
const remote = origin.protocol === 'https:';
const out = '.preview/' + (remote ? 'remote' : 'local');
mkdirSync(out, {recursive:true});
const errors = [];
const browser = await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions','--disable-sync']});
try {
  const configs = [{width:1440,height:900}, {width:390,height:844}, {width:320,height:740}, {width:901,height:720}, {width:768,height:1024}, {width:1280,height:720}, {width:430,height:870}];
  const context = await browser.newContext({locale:'zh-CN',timezoneId:'America/Los_Angeles',viewport:configs[0]});
  const page = await context.newPage();
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', e => { if(e.type()==='error') errors.push(e.text()); });
  page.setDefaultTimeout(20000);
  const wait = async (file) => {
    await page.waitForFunction(f => {
      const img = document.getElementById('art');
      return img.complete && img.naturalWidth>0 && !img.hidden && document.getElementById('frame').getAttribute('aria-busy')==='false' && new URL(img.src).pathname === f;
    }, file);
    const w = await page.locator('#art').evaluate(img => img.naturalWidth);
    assert.equal(w, file.includes('mobile') ? 616 : 1148);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'layout overflow ' + page.viewportSize().width);
  };
  const check = async name => {
    await page.waitForTimeout(230);
    await page.screenshot({path:out+'/'+name+'.png',fullPage:true,animations:'disabled'});
  };
  // Compare rendered pixels, not PNG compression bytes. Ignore tiny antialiasing variations.
  const delta = (before, after) => page.evaluate(async ([a,b]) => {
    const rgba = async encoded => {
      const bytes = Uint8Array.from(atob(encoded), ch => ch.charCodeAt(0));
      const bitmap = await createImageBitmap(new Blob([bytes], { type: 'image/png' }));
      const canvas = new OffscreenCanvas(bitmap.width, bitmap.height);
      const ctx = canvas.getContext('2d');
      ctx.drawImage(bitmap, 0, 0);
      bitmap.close();
      return ctx.getImageData(0, 0, canvas.width, canvas.height).data;
    };
    const [x,y] = await Promise.all([rgba(a),rgba(b)]);
    if (x.length !== y.length) throw new Error('unexpected image dimensions');
    let changed = 0, visible = 0, max = 0;
    for (let i=0; i<x.length; i+=4) {
      const n = Math.max(Math.abs(x[i]-y[i]),Math.abs(x[i+1]-y[i+1]),Math.abs(x[i+2]-y[i+2]));
      if (n > 0) changed++;
      if (n > 16) visible++;
      max = Math.max(n,max);
    }
    return { changed, visible, max, count:x.length/4 };
  },[before.toString('base64'),after.toString('base64')]);
  await page.goto(origin.href, {waitUntil:'domcontentloaded', timeout:35000});
  await wait('/valley.svg');
  await page.waitForFunction(() => /^\d{4}\.\d\d\.\d\d/.test(document.getElementById('snapshot').textContent));
  const live = await page.locator('body').getAttribute('data-scene');
  console.log('自动选择', live, await page.locator('#caption').textContent());
  await check('desktop');
  const a = await page.locator('#art').screenshot();
  await page.waitForTimeout(900);
  const b = await page.locator('#art').screenshot();
  const motion = await delta(a,b);
  console.log('动画像素对照',motion);
  assert.ok(motion.visible > 100,'animated image should move');
  await page.emulateMedia({reducedMotion:'reduce'});
  await wait('/valley-still.svg');
  await page.locator('#art').evaluate(img => img.decode());
  await page.waitForTimeout(400);
  // Chrome 对缩放后的页面截图可能做不同的抗锯齿处理。额外比较原始分辨率的整幅 RGBA 图。
  const frameDigest = () => page.locator('#art').evaluate(async img => {
    const w = img.naturalWidth, h = img.naturalHeight;
    const canvas = new OffscreenCanvas(w,h);
    const ctx = canvas.getContext('2d', {willReadFrequently:true});
    ctx.drawImage(img,0,0,w,h);
    const pixels = ctx.getImageData(0,0,w,h).data;
    return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',pixels)));
  });
  const first = await frameDigest();
  const c = await page.locator('#art').screenshot({path:out+'/still-first.png'});
  await page.waitForTimeout(900);
  const d = await page.locator('#art').screenshot({path:out+'/still-next.png'});
  assert.deepEqual(await frameDigest(),first,'静帧在原始分辨率下的每一个像素都应完全相同');
  console.log('静帧原尺寸 RGBA 逐像素一致');
  const still = await delta(c,d);
  console.log('静帧像素对照',still);
  for (const v of configs.slice(1)) {
    await page.setViewportSize(v);
    await wait(v.width<=900?'/valley-mobile-still.svg':'/valley-still.svg');
    await check('screen-'+v.width);
  }
  for (const [viewport, format, suffix] of [[configs[0],'wide',''], [configs[1],'phone','-mobile']]) {
    await page.setViewportSize(viewport);
    await page.getByRole('button',{name:'自动跟随北京时间'}).click();
    await page.locator('[data-size="'+format+'"]').click();
    for(const s of scenes) {
      await page.locator('button[data-scene="'+s.key+'"]').click();
      await wait(imagePath(s.key, suffix+'-still'));
      assert.match(await page.locator('#caption').textContent(), new RegExp('预览'+s.name));
      await check(s.key+'-'+format);
      await page.locator('#motion').click();
      await wait(imagePath(s.key, suffix));
      await page.locator('#motion').click();
      await wait(imagePath(s.key, suffix+'-still'));
    }
    console.log('手动选择', format, '4 个场景 × 动静切换 OK');
  }
  await page.locator('#auto').click();
  await wait('/valley-mobile-still.svg');
  assert.equal(await page.locator('#auto').getAttribute('aria-pressed'),'true');
  assert.equal(await page.locator('#open').getAttribute('href'),'/valley-mobile-still.svg');
  assert.ok(still.changed < still.count / 1000, 'unexpected movement in scaled browser screenshot');
  console.log('错误',errors);
  assert.deepEqual(errors, []);
  console.log('OK · 7 种屏幕宽度、异地时区、动画动静对照、自动与 16 种手动组合');
} finally {await browser.close()}

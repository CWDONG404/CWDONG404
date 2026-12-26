import { chromium } from 'playwright-core';
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { serve } from '../src/worker.js';

// 浏览器模拟四个切换点。测试时钟只在本机存在，不给线上图片加入调时开关。
const host = 'https://local-valley.invalid';
const assets = {
  async fetch(url) {
    const content = readFileSync(new URL('../.assets' + url.pathname, import.meta.url));
    const type = url.pathname.split('.').at(-1);
    return new Response(content, {headers:{'Content-Type':({css:'text/css',js:'text/javascript',html:'text/html',svg:'image/svg+xml'})[type]}});
  }
};
const browser = await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-extensions','--disable-sync']});
try {
  const context = await browser.newContext({locale:'zh-CN',timezoneId:'America/New_York',viewport:{width:390,height:844},reducedMotion:'reduce'});
  let clock;
  const frames = [];
  await context.route(host+'/**', async route => {
    const req = route.request();
    const response = await serve(new Request(req.url(),{headers:req.headers()}),{ASSETS:assets},clock);
    const scene = response.headers.get('X-Valley-Scene');
    if (scene) frames.push([scene, new URL(req.url()).pathname]);
    await route.fulfill({status:response.status,headers:Object.fromEntries(response.headers),body:Buffer.from(await response.arrayBuffer())});
  });
  for (const [hh, before, after] of [['05','night','dawn'],['08','dawn','day'],['17','day','dusk'],['19','dusk','night']]) {
    frames.length=0;
    clock = Date.parse('2026-12-26T'+hh+':00:00+08:00')-2500;
    const page = await context.newPage();
    await page.clock.install({time:new Date(clock-10000)});
    await page.clock.pauseAt(new Date(clock));
    await page.goto(host);
    const waitForFrame = key => page.waitForFunction(expected =>
      document.body.dataset.scene===expected &&
      /^\d{4}\.\d\d\.\d\d/.test(document.querySelector('#snapshot').textContent) &&
      document.getElementById('frame').getAttribute('aria-busy')==='false' &&
      document.querySelector('#art').naturalHeight===818,key,{polling:100,timeout:8000});
    await waitForFrame(before);
    clock+=3000;
    await page.clock.runFor(3000);
    await waitForFrame(after);
    assert.deepEqual(frames,[[before,'/valley-mobile-still.svg'],[after,'/valley-mobile-still.svg']]);
    console.log(hh+':00',before,'->',after,'无需刷新');
    await page.close();
  }
} finally {await browser.close()}

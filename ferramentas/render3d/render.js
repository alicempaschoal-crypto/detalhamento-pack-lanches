const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const DIR = __dirname;
const jobs = JSON.parse(fs.readFileSync(process.argv[2]));
const W = +(process.argv[3]||1920), H = +(process.argv[4]||1080);
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--js-flags=--max-old-space-size=8000'] });
  const p = await b.newPage({ viewport: { width: W, height: H } });
  p.on('console', m => console.log('page:', m.text()));
  p.on('pageerror', e => console.log('err:', e.message));
  await p.route('http://local/**', async route => {
    const f = path.join(DIR, decodeURIComponent(new URL(route.request().url()).pathname));
    const ct = f.endsWith('.html') ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : 'application/octet-stream';
    await route.fulfill({ body: fs.readFileSync(f), contentType: f.endsWith('.json')?'application/json':ct });
  });
  await p.goto('http://local/index.html');
  await p.waitForFunction('window.ready===true', null, { timeout: 600000 });
  for (const j of jobs) {
    const t = Date.now();
    const url = await p.evaluate(c => window.shot(c), j);
    fs.writeFileSync(j.out, Buffer.from(url.split(',')[1], 'base64'));
    console.log('ok', j.out, Date.now() - t, 'ms');
  }
  await b.close();
})();

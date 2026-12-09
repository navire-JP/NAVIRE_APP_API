// Rend index.html image par image et l'encode en MP4 1080x1920.
//   node render.js                 -> prepa_adjuris_9x16.mp4
//   node render.js --preview 2,8,13 -> captures PNG aux secondes données
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');

const FPS = 30;
const OUT = path.join(__dirname, 'prepa_adjuris_9x16.mp4');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.join(__dirname, 'index.html'));
  await page.evaluate(() => Promise.all([...document.images].map(i => i.decode().catch(() => {}))));
  await page.evaluate(() => document.fonts.ready);

  const pi = process.argv.indexOf('--preview');
  if (pi > -1) {
    for (const s of process.argv[pi + 1].split(',').map(Number)) {
      await page.evaluate(t => seek(t), s);
      await page.screenshot({ path: path.join(process.argv[pi + 2] || __dirname, `preview_${s}.png`) });
    }
    await browser.close();
    return;
  }

  const duration = await page.evaluate(() => DURATION);
  const total = Math.round(duration * FPS);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error',
    '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
    '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', OUT], { stdio: ['pipe', 'inherit', 'inherit'] });

  for (let f = 0; f < total; f++) {
    await page.evaluate(t => seek(t), f / FPS);
    const buf = await page.screenshot({ type: 'jpeg', quality: 95 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 150 === 0) console.log(`${(f / FPS).toFixed(0)} s / ${duration} s`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await browser.close();
  console.log('OK ->', OUT);
})();

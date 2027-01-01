// Small driver: opens a wallpaper in a headless, muted browser and saves exact frames drawn by the engine.
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { pathToFileURL } from 'node:url';
const EXE = ['C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(f => fs.existsSync(f));
export async function open() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'ascii-test-')), p = spawn(EXE, ['--headless=new', '--mute-audio', '--remote-debugging-port=0', `--user-data-dir=${dir}`, '--no-first-run', '--no-default-browser-check', '--use-angle=d3d11', '--ignore-gpu-blocklist', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
  const url = await new Promise((r, j) => { let s = ''; p.stderr.on('data', d => { s += d; const m = s.match(/ws:\/\/\S+/); if (m) r(m[0]); }); setTimeout(() => j(new Error('browser did not start ' + s)), 20000); });
  const ws = new WebSocket(url); await new Promise(r => { ws.onopen = r; }); let id = 0; const wait = new Map(), on = [];
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { const w = wait.get(m.id); wait.delete(m.id); m.error ? w.j(new Error(m.error.message)) : w.r(m.result); } else on.forEach(f => f(m)); };
  const send = (method, params = {}, sessionId) => new Promise((r, j) => { wait.set(++id, { r, j }); ws.send(JSON.stringify({ id, method, params, sessionId })); });
  return {
    async page(folder, query = '', { test = true, w = 1280, h = 720, pre = '' } = {}) {
      const { targetId } = await send('Target.createTarget', { url: 'about:blank' }), { sessionId: s } = await send('Target.attachToTarget', { targetId, flatten: true }), log = [], cdp = (m, q) => send(m, q, s);
      on.push(m => { if (m.sessionId !== s) return; if (m.method === 'Runtime.exceptionThrown') log.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text); if (m.method === 'Runtime.consoleAPICalled') log.push(m.params.args.map(a => a.value ?? a.description).join(' ')); if (m.method === 'Log.entryAdded') log.push(m.params.entry.text + ' ' + (m.params.entry.url || '')); });
      await cdp('Runtime.enable'); await cdp('Log.enable'); await cdp('Page.enable'); await cdp('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: false });
      if (test) await cdp('Page.addScriptToEvaluateOnNewDocument', { source: 'window.ASCII_TEST=true;' });
      if (pre) await cdp('Page.addScriptToEvaluateOnNewDocument', { source: pre });
      const loaded = new Promise(r => on.push(m => { if (m.sessionId === s && m.method === 'Page.loadEventFired') r(); })); await cdp('Page.navigate', { url: pathToFileURL(path.resolve(folder, 'index.html')).href + query }); await loaded;
      const run = async js => { const r = await cdp('Runtime.evaluate', { expression: js, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error((r.exceptionDetails.exception?.description || r.exceptionDetails.text) + '\n' + log.join('\n')); return r.result.value; };
      return { log, run, cdp, close: () => send('Target.closeTarget', { targetId }),
        async frame(f, W, H, file, warm = 8) { const d = await run(`(async()=>{await ASCII.renderAt(${f},${W},${H},${warm});return document.getElementById('screen').toDataURL('image/png').split(',')[1]})()`); fs.writeFileSync(file, Buffer.from(d, 'base64')); },
        async shot(file) { const r = await cdp('Page.captureScreenshot', { format: 'png' }); fs.writeFileSync(file, Buffer.from(r.data, 'base64')); } };
    },
    async close() { try { await send('Browser.close'); } catch {} await new Promise(r => { p.exitCode !== null ? r() : p.on('exit', r); setTimeout(r, 4000); }); for (let i = 0; i < 8; i++) { try { fs.rmSync(dir, { recursive: true, force: true }); break; } catch { await new Promise(r => setTimeout(r, 300)); } } },
  };
}

// Stills and short clips of a scroll story, for an illustrated (non-scrolling) version of it. Drives a local Chrome
// over the DevTools protocol like qa-scrolly.mjs (Node 22+, Chrome, no npm install) and encodes clips with ffmpeg.
//
//   node capture-stills.mjs <config.json> [--url <page url>] [--out <dir>] [--only still|clips]
//
// The config (JSON, paths relative to the working folder):
//   { "url": "http://127.0.0.1:8000/story/?still=1",  // the story, in a mode that hides the cards (the page's job)
//     "out": "site/story/illustrated/media",          // stills, clips, posters and media.json go here
//     "viewport": [1280, 800], "steps": ".scrolly-step", "clip": ".scrolly-stage",
//     "ready": "document.body.dataset.ready",          // truthy once the page has drawn (30 s at most)
//     "stepReady": "document.body.dataset.step === '${i}'",   // optional; ${i} is the step index
//     "settle": "true",                                 // optional; truthy when the stage has stopped moving
//     "wait": 600,                                      // ms after settle, before the still
//     "alt": "document.querySelector('.chip').textContent",   // optional; the still's alt text, read on the page
//     "format": "webp", "quality": 80,                  // stills: webp, jpeg or png
//     "apply": "window.story.still(${opts})",           // optional; run before each still listed in "stills", with its
//                                                       // "opts" as JSON (the page decides what the options mean:
//                                                       // layers to hide, framing, labels)
//     "stills": [ { "step": 0, "name": "observed", "opts": { ... }, "viewport": [1000, 1000], "alt": "..." } ],
//                                                       // optional; only these steps, each with its own options and
//                                                       // size; without it, one still per step at the config's size
//     "crf": 30, "ffmpeg": "/opt/homebrew/bin/ffmpeg",
//     "clips": [ { "name": "periods", "step": 3, "clip": ".scrolly-stage", "alt": "...",
//                  "frames": [ { "eval": "js", "hold": 1200 },                     // one frame, held 1.2 s
//                              { "eval": "js", "record": 1500, "every": 80 },          // frames for 1.5 s
//                              { "each": "js giving an array", "eval": "show(${v})", "hold": 1000 } ] } ] }  // one per value
// A clip scrolls to its step (if given), then runs each frame's eval and screenshots. Clips are H.264 MP4 with no
// audio (yuv420p, faststart), each with a poster in the stills' format: the last frame, or the first with
// "poster": "first" (use it when the clip starts on the step's own state).
// Writes media.json: { url, viewport, steps: [{ index, id, still, alt, viewport }], clips: [{ name, step, file, poster, alt, seconds }] }.
// Keep the stills few and calm: one per chapter, the one layer the text talks about, no chips or controls.
// CHROME (browser binary) and CDP_PORT (default 9351) may be set. Look at every still afterwards.
import { spawn, spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const argv = process.argv.slice(2);
const flags = new Map(); const pos = [];
for (let i = 0; i < argv.length; i++) if (argv[i].startsWith("--")) flags.set(argv[i].slice(2), argv[++i]); else pos.push(argv[i]);
if (!pos[0]) { console.error("usage: node capture-stills.mjs <config.json> [--url <page url>] [--out <dir>] [--only still|clips]"); process.exit(2); }
const C = JSON.parse(readFileSync(pos[0], "utf8"));
const URL_ = flags.get("url") || C.url, OUT = flags.get("out") || C.out, ONLY = flags.get("only");
const [W, H] = C.viewport || [1280, 800];
const FORMAT = C.format || "webp", QUALITY = C.quality ?? 80, EXT = FORMAT === "jpeg" ? "jpg" : FORMAT;
const FFMPEG = C.ffmpeg || "ffmpeg";
mkdirSync(OUT, { recursive: true });
const work = mkdtempSync(path.join(tmpdir(), "capture-stills-"));

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const port = Number(process.env.CDP_PORT) || 9351;
const chrome = spawn(CHROME, ["--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", "--hide-scrollbars", `--remote-debugging-port=${port}`, `--user-data-dir=${work}/profile`, "about:blank"], { stdio: "ignore" });
process.on("exit", () => { chrome.kill(); rmSync(work, { recursive: true, force: true }); });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let targets; for (let i = 0; i < 50 && !targets; i++) { try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const pending = new Map(); const errors = [];
ws.onmessage = (e) => { const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  if (m.method === "Runtime.exceptionThrown") errors.push((m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 300)); };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true }); return r.result?.result?.value ?? r.result?.exceptionDetails?.exception?.description; };
const until = async (expr, ms = 15000) => { if (!expr) return true; const t = Date.now(); while (Date.now() - t < ms) { if (await ev(expr)) return true; await sleep(100); } return false; };
await send("Runtime.enable"); await send("Page.enable");
await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: URL_ });
if (!(await until(`document.readyState === 'complete' && !!(${C.ready || "true"})`, 30000))) { console.error("the page did not get ready"); process.exit(1); }
await ev("document.fonts.ready.then(() => true)"); await sleep(1500);

const boxOf = (sel) => ev(`(() => { const b = document.querySelector(${JSON.stringify(sel)}).getBoundingClientRect(); return { x: Math.round(b.left + scrollX), y: Math.round(b.top + scrollY), width: Math.round(b.width), height: Math.round(b.height) }; })()`);
const shot = async (file, sel, format = FORMAT) => {
  const clip = { ...(await boxOf(sel)), scale: 1 };
  const s = await send("Page.captureScreenshot", { format, ...(format === "png" ? {} : { quality: QUALITY }), clip, captureBeyondViewport: false });
  writeFileSync(file, Buffer.from(s.result.data, "base64"));
};
const stepSel = C.steps || ".scrolly-step";
const toStep = async (i) => {
  await ev(`(() => { const el = document.querySelectorAll(${JSON.stringify(stepSel)})[${i}]; const r = el.getBoundingClientRect(); scrollTo(0, scrollY + r.top + r.height / 2 - innerHeight / 2); })()`);
  await until(C.stepReady && C.stepReady.replaceAll("${i}", String(i)));
  await sleep(300); await until(C.settle, 20000); await sleep(C.wait ?? 600); await until(C.settle, 10000);
};
const manifest = { url: URL_, viewport: [W, H], made: new Date().toISOString().slice(0, 10), steps: [], clips: [] };
const prev = (() => { try { return JSON.parse(readFileSync(path.join(OUT, "media.json"), "utf8")); } catch { return null; } })();

const size = async ([w, h]) => { await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false }); await sleep(400); };
if (ONLY !== "clips") {
  const n = await ev(`document.querySelectorAll(${JSON.stringify(stepSel)}).length`);
  const list = C.stills || [...Array(n).keys()].map((i) => ({ step: i }));
  for (const st of list) {
    const i = st.step, vp = st.viewport || [W, H];
    await size(vp);
    await toStep(i);
    if (C.apply) { await ev(C.apply.replaceAll("${opts}", JSON.stringify(st.opts || {}))); await sleep(300); await until(C.settle, 20000); await sleep(C.wait ?? 600); await until(C.settle, 10000); }
    const file = `${st.name || `step-${String(i).padStart(2, "0")}`}.${EXT}`;
    await shot(path.join(OUT, file), C.clip || ".scrolly-stage");
    const alt = st.alt || (C.alt ? String(await ev(C.alt) || "").trim() : "");
    const sid = await ev(`document.querySelectorAll(${JSON.stringify(stepSel)})[${i}].id || null`);
    manifest.steps.push({ index: i, id: sid, still: file, alt, ...(st.viewport ? { viewport: vp } : {}) });
    console.log(`still ${file} (${Math.round(statSync(path.join(OUT, file)).size / 1024)} kB) ${alt}`);
  }
  await size([W, H]);
} else if (prev) manifest.steps = prev.steps;

if (ONLY !== "still") {
  for (const clip of C.clips || []) {
    if (clip.step != null) await toStep(clip.step);
    const dir = path.join(work, clip.name); mkdirSync(dir, { recursive: true });
    const frames = []; // [file, seconds]
    let k = 0;
    const file = `${clip.name}.mp4`, poster = `${clip.name}-poster.${EXT}`, sel = clip.clip || C.clip || ".scrolly-stage";
    const grab = async () => {
      const f = path.join(dir, `f${String(k).padStart(4, "0")}.png`); await shot(f, sel, "png");
      if (k++ === 0 && clip.poster === "first") await shot(path.join(OUT, poster), sel);
      return f;
    };
    const expanded = [];
    for (const fr of clip.frames) {
      if (!fr.each) { expanded.push(fr); continue; }
      for (const v of await ev(fr.each)) expanded.push({ ...fr, each: undefined, eval: fr.eval && fr.eval.replaceAll("${v}", JSON.stringify(v)) });
    }
    for (const fr of expanded) {
      if (fr.eval) await ev(fr.eval);
      if (fr.record) {
        const t0 = Date.now(); let last = null;
        while (Date.now() - t0 < fr.record) { const t = Date.now(); const f = await grab(); if (last) last[1] = (t - last[2]) / 1000; last = [f, (fr.every || 80) / 1000, t]; frames.push(last); const wait = (fr.every || 80) - (Date.now() - t); if (wait > 0) await sleep(wait); }
        if (last) last[1] = Math.max(0.04, (Date.now() - last[2]) / 1000);
      } else {
        await sleep(fr.settle ?? 250); await until(fr.until || C.settle, 15000); await sleep(fr.wait ?? 200);
        frames.push([await grab(), (fr.hold ?? 1000) / 1000]);
      }
    }
    // ffmpeg concat list: each frame with its duration; the last frame is repeated, as the concat demuxer requires
    const list = frames.map(([f, s]) => `file '${f}'\nduration ${s.toFixed(3)}`).join("\n") + `\nfile '${frames.at(-1)[0]}'\n`;
    writeFileSync(path.join(dir, "list.txt"), list);
    const r = spawnSync(FFMPEG, ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", path.join(dir, "list.txt"),
      "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p", "-r", "25", "-c:v", "libx264", "-preset", "slow", "-crf", String(C.crf ?? 30),
      "-movflags", "+faststart", "-an", path.join(OUT, file)], { stdio: "inherit" });
    if (r.status !== 0) { console.error(`ffmpeg failed for ${clip.name}`); process.exit(1); }
    if (clip.poster !== "first") await shot(path.join(OUT, poster), sel); // the page still shows the last frame
    const seconds = Math.round(frames.reduce((a, [, s]) => a + s, 0) * 10) / 10;
    manifest.clips.push({ name: clip.name, step: clip.step ?? null, file, poster, alt: clip.alt || "", seconds });
    console.log(`clip ${file}: ${frames.length} frames, ${seconds} s, ${Math.round(statSync(path.join(OUT, file)).size / 1024)} kB`);
  }
} else if (prev) manifest.clips = prev.clips;

writeFileSync(path.join(OUT, "media.json"), JSON.stringify(manifest, null, 1) + "\n");
if (errors.length) { console.error(`page errors:\n  ${errors.join("\n  ")}`); process.exit(1); }
ws.close(); chrome.kill();

// A small Chrome DevTools protocol harness for the Mozambique report and its check: no npm dependencies, Node's own
// WebSocket and fetch (the pattern of tools/smoke-mozambique-story.mjs, gathered here so the two report tools share it).
//   const b = await launch({ port, profile });   b.send(method, params), b.ev(expression), b.messages, b.close()
import { spawn } from "node:child_process";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// Outside hosts whose failed requests are not the page's fault: the base map (OpenFreeMap), the satellite base map (EOX)
// and the relief tiles (Mapzen on S3). Matched against the address of the failed request only, never against its status:
// a 404 from our own site is a missing data file and fails the check (review of 22 Dec 2026).
export const OUTSIDE_HOSTS = /favicon|openfreemap\.org|eox\.at|elevation-tiles-prod/;
// A thrown or rejected expression: ev() throws an Error with this name and the page's own message
export class PageError extends Error { constructor(message) { super(message); this.name = "PageError"; } }

export async function launch({ port, profile, ignore = OUTSIDE_HOSTS }) {
  const chrome = spawn(CHROME, ["--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", "--hide-scrollbars",
    `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, "about:blank"], { stdio: "ignore" });
  const kill = () => { try { chrome.kill(); } catch { /* already gone */ } };
  process.on("exit", kill);
  let targets;
  for (let i = 0; i < 75 && !targets; i++) { try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); } catch { await sleep(200); } }
  if (!targets) { kill(); throw new Error(`Chrome did not answer on port ${port}`); }
  const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  let id = 0; const pending = new Map(); const messages = [];
  ws.onmessage = (e) => {
    const m = JSON.parse(e.data);
    if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
    if (m.method === "Runtime.consoleAPICalled" && !["debug", "warning"].includes(m.params.type)) messages.push(`${m.params.type}: ${m.params.args.map((a) => a.value ?? a.description).join(" ").slice(0, 300)}`);
    if (m.method === "Runtime.exceptionThrown") messages.push((m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 300));
    if (m.method === "Log.entryAdded" && m.params.entry.level === "error" && !ignore.test(m.params.entry.url || m.params.entry.text)) messages.push(`${m.params.entry.source}: ${m.params.entry.text} ${m.params.entry.url || ""}`);
  };
  const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  const ev = async (expression) => {
    const r = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
    // a throw, and with awaitPromise a rejected promise, both come back as exceptionDetails
    if (r.result?.exceptionDetails) throw new PageError(r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text);
    if (r.error) throw new PageError(r.error.message);
    return r.result?.result?.value;
  };
  await send("Runtime.enable"); await send("Page.enable"); await send("Log.enable");
  const open = async (url, ready = "document.readyState === 'complete' ? '1' : ''", tries = 150) => {
    // the test server (python http.server) can drop a connection: one retry on a network error
    for (let attempt = 0; attempt < 2; attempt++) {
      const nav = await send("Page.navigate", { url });
      if (nav.result?.errorText && attempt === 0) { await sleep(1000); continue; }
      if (nav.result?.errorText) throw new Error(`${url}: ${nav.result.errorText}`);
      for (let i = 0; i < tries; i++) { await sleep(200); let v = ""; try { v = await ev(ready); } catch { /* page not ready */ } if (v) return v; }
      return "";
    }
    return "";
  };
  const close = () => { try { ws.close(); } catch { /* closed */ } kill(); };
  return { send, ev, open, messages, close };
}

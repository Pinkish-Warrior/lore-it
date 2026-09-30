// Drives headless Chrome over CDP (no deps; Node 24 has WebSocket) to capture Lore-IT screenshots.
import { spawn } from "node:child_process";
import { writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const OUT = dirname(fileURLToPath(import.meta.url));
const BASE = "https://lore-it.netlify.app";
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const PORT = 9333;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const chrome = spawn(CHROME, [
  "--headless=new", `--remote-debugging-port=${PORT}`, "--no-first-run", "--no-default-browser-check",
  `--user-data-dir=${mkdtempSync(join(tmpdir(), "lore-shot-"))}`, "about:blank",
], { stdio: "ignore" });

let targets;
for (let i = 0; i < 50; i++) {
  try { targets = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json(); break; } catch { await sleep(200); }
}
const page = targets.find((t) => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener("open", r));
let id = 0; const pending = new Map();
ws.addEventListener("message", (e) => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
});
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const evaluate = async (expr) => (await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true })).result?.result?.value;

await send("Page.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1000, height: 900, deviceScaleFactor: 2, mobile: false });
await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: "light" }] });

async function goto(path) {
  await send("Page.navigate", { url: BASE + path });
  for (let i = 0; i < 100; i++) { await sleep(200); if (await evaluate("document.readyState === 'complete' && !!document.querySelector('textarea')")) break; }
  await sleep(800);
}
const fill = (idx, text) => evaluate(`(() => {
  const el = document.querySelectorAll('textarea')[${idx}];
  const set = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
  set.call(el, ${JSON.stringify(text)});
  el.dispatchEvent(new Event('input', { bubbles: true }));
  return true; })()`);
async function submitAndWait() {
  const before = await evaluate("document.querySelector('main').innerText.length");
  await evaluate("document.querySelector('button[type=submit]').click()");
  let last = -1, stable = 0;
  for (let i = 0; i < 300; i++) {
    await sleep(500);
    const len = await evaluate("document.querySelector('main').innerText.length");
    const busy = await evaluate("document.querySelector('button[type=submit]').disabled");
    if (len > before + 100 && !busy) { stable = len === last ? stable + 1 : 0; if (stable >= 3) break; }
    last = len;
  }
  await sleep(500);
}
const hideBadge = () => evaluate(`[...document.querySelectorAll('body *')].filter(e => getComputedStyle(e).position === 'fixed' || e.tagName === 'IFRAME' || /netlify/i.test(e.tagName + (e.id || ''))).forEach(e => e.style.display = 'none')`);
const labelTop = (t) => `[...document.querySelectorAll('main *')].find(e => e.children.length === 0 && e.textContent.trim().toLowerCase() === ${JSON.stringify(t)}.toLowerCase()).getBoundingClientRect().top + scrollY`;
async function crop(name, topExpr, bottomExpr) {
  await hideBadge(); await sleep(300);
  const box = await evaluate(`(() => { const m = document.querySelector('main').getBoundingClientRect();
    const top = ${topExpr}, bottom = ${bottomExpr};
    return { x: m.left + 8, y: top, width: m.width - 16, height: bottom - top }; })()`);
  const r = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true, clip: { ...box, scale: 1 } });
  writeFileSync(join(OUT, name), Buffer.from(r.result.data, "base64"));
  console.log("saved", name, JSON.stringify(box));
}
async function shot(name) {
  const h = await evaluate("Math.ceil(document.documentElement.scrollHeight)");
  const r = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true, clip: { x: 0, y: 0, width: 1280, height: h, scale: 1 } });
  writeFileSync(join(OUT, name), Buffer.from(r.result.data, "base64"));
  console.log("saved", name, "height", h);
}

await goto("/troubleshoot");
await fill(0, "User's Outlook stuck in Outbox, status bar says Disconnected, emails not sending since this morning");
await submitAndWait();
await crop("fb-troubleshoot.png", `${labelTop("answer")} - 44`, `[...document.querySelectorAll("main *")].find(e => e.children.length === 0 && e.textContent.trim().toLowerCase() === "escalate if").closest("[class*=border]").getBoundingClientRect().top + scrollY - 8`);

// Client-side nav keeps sessionStorage, so Escalate pre-fills from Troubleshoot.
await evaluate("[...document.querySelectorAll('a')].find(a => a.getAttribute('href') === '/escalate').click()");
for (let i = 0; i < 50; i++) { await sleep(200); if (await evaluate("location.pathname === '/escalate' && !!document.querySelector('textarea')")) break; }
await sleep(800);
await fill(1, "Toggled Work Offline off\nRe-authenticated via Credential Manager\nOutlook web app also fails to send");
await submitAndWait();
await crop("fb-escalate.png", `document.querySelector("button[type=submit]").getBoundingClientRect().bottom + scrollY + 10`, `[...document.querySelectorAll("main *")].find(e => e.children.length === 0 && e.textContent.trim().toLowerCase() === "capture before escalating").closest("[class*=border]").getBoundingClientRect().top + scrollY - 8`);

await goto("/translate");
await fill(0, "The account lockout was triggered by failed Kerberos pre-authentication attempts. The KDC returned KRB5KDC_ERR_PREAUTH_FAILED. Check the domain controller event log ID 4771.");
await submitAndWait();
await crop("fb-translate.png", `document.querySelector("textarea").getBoundingClientRect().top + scrollY - 44`, `document.querySelector("main").getBoundingClientRect().bottom + scrollY - 16`);

ws.close(); chrome.kill();

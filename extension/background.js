// Nilvo Browser Helper: polls your own bot, shows each request for your approval, runs only on sites you allowed.
const BASE = "https://nilvo-bot.nilvo-ai.workers.dev";
chrome.alarms.create("poll", { periodInMinutes: 0.5 });
chrome.alarms.onAlarm.addListener(a => { if (a.name === "poll") poll(); });
chrome.runtime.onMessage.addListener((m, _s, reply) => {
  if (m.t === "poll") poll().then(() => reply());
  if (m.t === "approve") run(m.i).then(() => reply());
  if (m.t === "deny") deny(m.i).then(() => reply());
  return true;
});
async function S() { return chrome.storage.local.get(["token", "on", "onUntil", "pending", "sites"]); }
async function api(path, token, body) { const r = await fetch(BASE + path, { method: body ? "POST" : "GET", headers: { authorization: "Bearer " + token, "content-type": "application/json" }, body: body ? JSON.stringify(body) : undefined }); return r.ok ? r.json() : null; }
async function poll() {
  const s = await S(); if (!s.token) return;
  if (!s.on || !(s.onUntil > Date.now())) { await chrome.storage.local.set({ on: false, pending: [] }); chrome.action.setBadgeText({ text: "" }); return; }
  const j = await api("/ext/poll", s.token); if (!j || !j.job) return;
  const p = s.pending || []; if (p.some(x => x.id === j.job.id)) return;
  p.push(j.job); await chrome.storage.local.set({ pending: p });
  chrome.action.setBadgeText({ text: String(p.length) });
  chrome.notifications.create({ type: "basic", iconUrl: chrome.runtime.getURL("icon128.png"), title: "Nilvo wants to act", message: "Open the extension to review and approve." });
}
async function deny(i) { const s = await S(); const p = s.pending || []; const [j] = p.splice(i, 1); await chrome.storage.local.set({ pending: p }); chrome.action.setBadgeText({ text: p.length ? String(p.length) : "" }); if (j) await api("/ext/result", s.token, { id: j.id, ok: false, log: ["denied by you in the browser"], text: "", url: "" }); }
async function run(i) {
  const s = await S(); const p = s.pending || []; const [job] = p.splice(i, 1); await chrome.storage.local.set({ pending: p }); chrome.action.setBadgeText({ text: p.length ? String(p.length) : "" }); if (!job) return;
  const log = []; let text = "", shot = "", ok = true, tab = null;
  let cur = s; const allowed = o => (cur.sites || []).includes(o);
  const live = () => cur.on === true && cur.onUntil > Date.now();
  try {
    for (const [k, st] of job.steps.slice(0, 15).entries()) {
      try {
        cur = await S(); if (!live()) throw new Error("extension is switched off or expired");
        if (st.op === "goto") { const u = new URL(st.url); if (u.protocol !== "https:" || !allowed(u.origin)) throw new Error("site not allowed: " + u.origin); if (!tab) tab = await chrome.tabs.create({ url: st.url, active: true }); else await chrome.tabs.update(tab.id, { url: st.url }); await new Promise(r => { const f = (id, c) => { if (id === tab.id && c.status === "complete") { chrome.tabs.onUpdated.removeListener(f); r(); } }; chrome.tabs.onUpdated.addListener(f); setTimeout(r, 20000); }); }
        else {
          if (!tab) throw new Error("open a page first with goto");
          tab = await chrome.tabs.get(tab.id); const o = new URL(tab.url).origin; if (!allowed(o)) throw new Error("site not allowed: " + o);
          if (st.op === "wait") await new Promise(r => setTimeout(r, Math.min(5000, +st.ms || 1000)));
          else if (st.op === "screenshot") throw new Error("screenshots are not supported in the extension (Chrome needs all-sites access for that); use text");
          else { const [r] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, args: [st], func: step }); if (r.result && r.result.err) throw new Error(r.result.err); if (st.op === "text") text = (r.result.text || "").slice(0, 12000); if (st.op === "click") await new Promise(r => setTimeout(r, 1200)); }
        }
        log.push((k + 1) + " " + st.op + " ok");
      } catch (e) { log.push((k + 1) + " " + st.op + " FAILED: " + String(e.message).slice(0, 80)); ok = false; break; }
    }
  } finally { const url = tab ? (await chrome.tabs.get(tab.id).catch(() => ({}))).url || "" : ""; await api("/ext/result", s.token, { id: job.id, ok, log, text, url, shot: shot.length < 900000 ? shot : "" }); }
}
function step(st) {
  const bad = el => el && el.tagName === "INPUT" && ["password"].includes((el.type || "").toLowerCase());
  if (st.op === "text") return { text: "TITLE: " + document.title + "\nURL: " + location.href + "\n\n" + document.body.innerText };
  if (st.op === "click") { let el = null; if (st.selector) el = document.querySelector(st.selector); else { const c = [...document.querySelectorAll("a,button,[role=button],input[type=submit]")]; el = c.find(e => (e.innerText || e.value || "").includes(st.text)); } if (!el) return { err: "element not found" }; el.click(); return {}; }
  if (st.op === "fill") { const el = document.querySelector(st.selector); if (!el) return { err: "field not found" }; if (bad(el)) return { err: "password fields are blocked" }; el.focus(); el.value = String(st.value || ""); el.dispatchEvent(new Event("input", { bubbles: true })); el.dispatchEvent(new Event("change", { bubbles: true })); return {}; }
  if (st.op === "press") { const el = document.activeElement || document.body; for (const t of ["keydown", "keypress", "keyup"]) el.dispatchEvent(new KeyboardEvent(t, { key: st.key, bubbles: true })); if (st.key === "Enter" && el.form) el.form.requestSubmit(); return {}; }
  return { err: "unknown op" };
}

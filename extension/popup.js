const BASE = "https://nilvo-bot.nilvo-ai.workers.dev";
const $ = id => document.getElementById(id);
const say = t => { $("msg").firstChild.textContent = t; };
async function st() { return chrome.storage.local.get(["token", "on", "onUntil", "pending", "sites"]); }
async function render() {
  const s = await st(); const paired = !!s.token;
  $("unpaired").hidden = paired; $("paired").hidden = !paired; if (!paired) return;
  const active = s.on && s.onUntil > Date.now(); $("on").checked = !!active;
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  let origin = ""; try { origin = new URL(tab.url).origin; } catch {}
  const allowed = (s.sites || []).includes(origin);
  const site = $("site"); site.textContent = "";
  if (!origin.startsWith("https://")) { site.textContent = "Open an https site to allow it."; }
  else { const d = document.createElement("div"); d.className = "b"; d.append("Site: " + origin, document.createElement("br")); const b = document.createElement("button"); if (allowed) { d.append("Allowed. "); b.className = "d"; b.id = "rev"; b.textContent = "Remove"; } else { b.id = "allow"; b.textContent = "Allow Nilvo on this site"; } d.append(b); site.append(d); }
  if ($("allow")) $("allow").onclick = async () => { const ok = await chrome.permissions.request({ origins: [origin + "/*"] }); if (ok) { await chrome.storage.local.set({ sites: [...(s.sites || []), origin] }); render(); } };
  if ($("rev")) $("rev").onclick = async () => { await chrome.permissions.remove({ origins: [origin + "/*"] }); await chrome.storage.local.set({ sites: (s.sites || []).filter(x => x !== origin) }); render(); };
  const p = s.pending || []; const box = $("pending"); box.textContent = "";
  p.forEach((j, i) => {
    const d = document.createElement("div"); d.className = "b"; const h = document.createElement("b"); h.textContent = "Request from Nilvo"; d.append(h);
    j.steps.forEach((x, k) => { d.append(document.createElement("br")); d.append((k + 1) + ". " + x.op + " " + (x.url || x.text || x.selector || x.key || "") + (x.value ? " = " + String(x.value).slice(0, 40) : "")); });
    d.append(document.createElement("br"));
    const a = document.createElement("button"); a.textContent = "Approve and run"; a.onclick = () => chrome.runtime.sendMessage({ t: "approve", i }, () => setTimeout(render, 300));
    const n = document.createElement("button"); n.className = "d"; n.textContent = "Deny"; n.onclick = () => chrome.runtime.sendMessage({ t: "deny", i }, () => setTimeout(render, 300));
    d.append(a, n); box.append(d);
  });
}
$("pair").onclick = async () => {
  const code = $("code").value.trim(); if (!/^\d{8}$/.test(code)) return say("Enter the 8 digits from the bot.");
  try { const r = await fetch(BASE + "/ext/pair", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ code }) }); const j = await r.json(); if (!r.ok || !j.token) return say("Pairing failed or code expired."); await chrome.storage.local.set({ token: j.token, on: false, pending: [], sites: [] }); say("Paired. Turn it on below when you want Nilvo to work here."); render(); } catch (e) { say("Network error."); }
};
$("on").onchange = async e => { await chrome.storage.local.set({ on: e.target.checked, onUntil: e.target.checked ? Date.now() + 3600000 : 0 }); chrome.runtime.sendMessage({ t: "poll" }); };
$("unpair").onclick = async () => { const s = await st(); try { await fetch(BASE + "/ext/unpair", { method: "POST", headers: { authorization: "Bearer " + s.token } }); } catch {} await chrome.storage.local.clear(); say("Disconnected."); render(); };
render();

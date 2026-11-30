// Nilvo cloud browser job runner. Gets a step list from the worker (private), runs it, posts the result back.
// Never prints page content to the log (this repo is public).
import puppeteer from "puppeteer-core";
const BASE = "https://nilvo-bot.nilvo-ai.workers.dev", ID = process.env.JOB_ID, KEY = process.env.TRAIN_KEY;
const H = { authorization: "Bearer " + KEY, "content-type": "application/json" };
const job = await (await fetch(`${BASE}/browse/job/${ID}`, { headers: H })).json();
const log = []; let text = "", shot = "", url = "", ok = true;
const b = await puppeteer.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox", "--disable-gpu"], headless: "new" });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 800 });
p.setDefaultTimeout(15000); p.setDefaultNavigationTimeout(30000);
const deadline = Date.now() + 150000;
try {
  for (const [i, s] of (job.steps || []).slice(0, 15).entries()) {
    if (Date.now() > deadline) { log.push("stopped: time limit"); ok = false; break; }
    try {
      if (s.op === "goto") { if (!/^https:\/\//i.test(s.url)) throw new Error("https only"); await p.goto(s.url, { waitUntil: "networkidle2" }); }
      else if (s.op === "click") { if (s.text) { const [h] = await p.$$(`xpath/.//*[self::a or self::button or @role='button' or self::input[@type='submit']][contains(normalize-space(.), ${JSON.stringify(s.text)})]`); if (!h) throw new Error("no element with that text"); await h.click(); } else await p.click(s.selector); await new Promise(r => setTimeout(r, 1200)); }
      else if (s.op === "fill") { const t = await p.$eval(s.selector, e => (e.type || "").toLowerCase()); if (t === "password") throw new Error("password fields are blocked"); await p.click(s.selector, { clickCount: 3 }); await p.type(s.selector, String(s.value || "")); }
      else if (s.op === "press") await p.keyboard.press(s.key);
      else if (s.op === "wait") await new Promise(r => setTimeout(r, Math.min(5000, +s.ms || 1000)));
      else if (s.op === "text") text = ("TITLE: " + (await p.title()) + "\nURL: " + p.url() + "\n\n" + (await p.evaluate(() => document.body.innerText))).slice(0, 12000);
      else if (s.op === "screenshot") shot = Buffer.from(await p.screenshot({ type: "jpeg", quality: 55 })).toString("base64");
      else throw new Error("unknown op");
      log.push(`${i + 1} ${s.op} ok`);
    } catch (e) { log.push(`${i + 1} ${s.op} FAILED: ${String(e.message).slice(0, 100)}`); ok = false; break; }
  }
  if (!text) text = (await p.evaluate(() => document.body.innerText).catch(() => "")).slice(0, 12000);
  url = p.url(); if (!shot && ok) shot = Buffer.from(await p.screenshot({ type: "jpeg", quality: 55 }).catch(() => "")).toString("base64");
} finally { await b.close(); }
const r = await fetch(`${BASE}/browse/result/${ID}`, { method: "POST", headers: H, body: JSON.stringify({ ok, log, text, url, shot: shot.length < 900000 ? shot : "" }) });
console.log("steps:", log.join(" | ").replace(/FAILED: .*?(?= \||$)/g, "FAILED"), "posted", r.status);

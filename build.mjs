import fs from "fs";
const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const NILVO_LOGO = "data:image/png;base64," + fs.readFileSync("/tmp/logo.png").toString("base64");
function voicedHtml(o) {
  const sc = o.scenes, dur = o.durs, N = sc.length; const e = s => esc(String(s || "")); let t = 0; let css = "", body = ""; const starts = [];
  const hues = ["#2dd4bf", "#38bdf8", "#a78bfa", "#fbbf24", "#fb7185", "#34d399"];
  sc.forEach((s, i) => {
    const d = dur[i], t0 = t; starts.push(t0); t += d; const words = String(s.text || "").trim().split(/\s+/).filter(Boolean); const span = Math.max(0.6, d * 0.72); const per = span / Math.max(1, words.length); const c = hues[i % hues.length];
    css += `.s${i}{animation:sc ${d.toFixed(2)}s linear ${t0.toFixed(2)}s both}.s${i} .bar{animation:barg ${d.toFixed(2)}s linear ${t0.toFixed(2)}s both;background:${c}}.s${i} .num{color:${c}}.s${i} .orb{background:radial-gradient(circle,${c}55,transparent 65%);animation:orb ${(d + 1).toFixed(2)}s ease-in-out ${t0.toFixed(2)}s both}`;
    body += `<section class="s s${i}"><div class="orb"></div><div class="num">${String(i + 1).padStart(2, "0")}</div><h1>` + words.map((w, k) => `<span class="w" style="animation-delay:${(t0 + 0.15 + k * per).toFixed(2)}s">${e(w)}</span>`).join(" ") + `</h1>` + (s.sub ? `<p class="sub" style="animation-delay:${(t0 + 0.3 + words.length * per).toFixed(2)}s">${e(s.sub)}</p>` : "") + `<div class="bar"></div></section>`;
  });
  const total = t + 0.6;
  return `<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link href="https://fonts.googleapis.com/css2?family=Cairo:wght@600;800;900&display=swap" rel="stylesheet"><title>${e(o.title)}</title><style>
*{box-sizing:border-box;margin:0}html,body{width:100%;height:100%;background:#0b0f14;overflow:hidden;font-family:Cairo,"Noto Sans Arabic",Tahoma,sans-serif;color:#f2fbfa}
body:before{content:"";position:fixed;inset:0;background:radial-gradient(120% 90% at 80% 10%,#10303a 0,#0b0f14 60%);animation:bgm ${total.toFixed(1)}s linear both}
@keyframes bgm{from{transform:scale(1)}to{transform:scale(1.15) translateX(-3%)}}
.s{position:fixed;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:8vmin;text-align:center;opacity:0;visibility:hidden}
@keyframes sc{0%{opacity:0;visibility:visible}6%{opacity:1}92%{opacity:1}100%{opacity:0;visibility:visible}}
h1{font-weight:900;font-size:min(9.5vw,15vh);line-height:1.45;max-width:90%}
.w{display:inline-block;opacity:0;animation:wi .55s cubic-bezier(.2,.9,.2,1) both}
@keyframes wi{from{opacity:0;transform:translateY(.5em) scale(.92);filter:blur(10px)}to{opacity:1;transform:none;filter:none}}
.sub{margin-top:3vmin;font-size:min(3.6vw,5.6vh);font-weight:600;color:#9fd8d2;opacity:0;animation:wi .6s ease both}
.num{position:absolute;top:5vmin;inset-inline-start:6vmin;font-weight:900;font-size:min(6vw,9vh);opacity:.9;font-variant-numeric:tabular-nums}
.bar{position:absolute;bottom:0;inset-inline-start:0;height:1.2vmin;width:100%;transform-origin:right;transform:scaleX(0)}
@keyframes barg{from{transform:scaleX(0)}to{transform:scaleX(1)}}
.orb{position:absolute;width:70vmin;height:70vmin;border-radius:50%;inset-inline-end:-10vmin;top:-10vmin;filter:blur(12px)}
@keyframes orb{from{transform:translate(0,0) scale(.8)}to{transform:translate(-8vmin,10vmin) scale(1.2)}}
.logo{position:fixed;bottom:4vmin;inset-inline-end:5vmin;height:7vmin;opacity:.9;z-index:3}
${css}</style><body>${body}<img class="logo" src="{{LOGO}}"></body></html>`.replace("{{LOGO}}", NILVO_LOGO).replace(/<\/body>/, "</body>") + `<!--total:${total.toFixed(2)}-->`;
}

const j = JSON.parse(fs.readFileSync("/tmp/scenes.json","utf8")); const durs = JSON.parse(fs.readFileSync("/tmp/durs.json","utf8"));
fs.writeFileSync("/tmp/page.html", voicedHtml({ title: j.title, scenes: j.scenes, durs }));
console.log("total", durs.reduce((a,b)=>a+b,0)+0.6);

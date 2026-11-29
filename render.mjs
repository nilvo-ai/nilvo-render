import puppeteer from "puppeteer-core"; import fs from "fs";
const [,, file, out, secs="8", fps="15", w="1280", h="720"] = process.argv;
fs.rmSync(out,{recursive:true,force:true}); fs.mkdirSync(out,{recursive:true});
const b = await puppeteer.launch({executablePath:process.env.CHROME||"/usr/bin/google-chrome",args:["--no-sandbox","--disable-gpu"],headless:"new"});
const p = await b.newPage(); await p.setViewport({width:+w,height:+h});
await p.goto("file://"+file,{waitUntil:"networkidle0",timeout:30000}).catch(()=>{}); await p.evaluate(()=>document.fonts&&document.fonts.ready); await new Promise(r=>setTimeout(r,500));
const n = Math.round(+secs * +fps);
for (let i=0;i<n;i++){ const t=i*1000/+fps; await p.evaluate(t=>document.getAnimations().forEach(a=>{a.pause();a.currentTime=t}),t); await p.screenshot({path:`${out}/${String(i).padStart(4,"0")}.png`}); }
await b.close(); console.log("frames",n);

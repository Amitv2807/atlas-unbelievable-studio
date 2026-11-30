// Preview stills of a client compilation (cheap check before the full render).
// node tools/compilation/stills.js PROJECT OUT.jpg t1,t2,...   (serve the repo root on :8790 first: python3 -m http.server 8790 --bind 127.0.0.1 --directory .)
const {chromium}=require('playwright');const {execFileSync}=require('child_process');const fs=require('fs');
(async()=>{const [pj,out,ts]=process.argv.slice(2);const b=await chromium.launch();
 const p=await b.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:.5});p.on('pageerror',e=>console.log('pageerror',e.message));
 await p.goto(`http://127.0.0.1:8790/tools/compilation/fx/index.html?p=${pj}`);const dir=out+'.d';fs.mkdirSync(dir,{recursive:true});const files=[];
 for(const [i,t] of ts.split(',').entries()){await p.evaluate(t=>window.__render(t),+t);const f=`${dir}/${String(i).padStart(3,'0')}.jpg`;await p.screenshot({path:f,type:'jpeg',quality:80});files.push(f);}
 await b.close();const n=files.length,cols=Math.min(3,n),rows=Math.ceil(n/cols);
 execFileSync('ffmpeg',['-v','error','-y','-framerate','1','-i',`${dir}/%03d.jpg`,'-vf',`tile=${cols}x${rows}`,'-frames:v','1',out]);console.log('wrote',out);})();

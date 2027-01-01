// Erzeugt png/, panels/ und stinger.webm neu:  node quelle/export.js  (braucht playwright + ffmpeg)
const {chromium}=require("playwright"),{execFileSync}=require("child_process"),fs=require("fs"),os=require("os"),path=require("path");
const R=path.resolve(__dirname,".."),u=(f,q="")=>"file://"+path.join(R,f)+q;
const PANELS={"ueber-mich":"Über mich",shop:"Shop",regeln:"Regeln",socials:"Socials",setup:"Setup",discord:"Discord",streamplan:"Streamplan",support:"Support"};
(async()=>{
  const b=await chromium.launch(),p=await b.newPage({viewport:{width:1920,height:1080}});
  const ready=()=>p.evaluate(()=>document.fonts.ready);
  for(const s of ["start","pause","ende","kamera","just-chatting","spiel"]){await p.goto(u(s+".html","?still"));await ready();await p.screenshot({path:`${R}/png/${s}.png`,omitBackground:true})}
  await p.goto(u("quelle/grafik.html"));
  for(const [f,t] of Object.entries(PANELS)){await p.evaluate(t=>panel(t),t);await ready();await p.locator("#panel").screenshot({path:`${R}/panels/${f}.png`})}
  await p.evaluate(()=>banner("highwans.com"));await ready();await p.locator("#banner").screenshot({path:`${R}/png/profilbanner.png`});
  const T=fs.mkdtempSync(path.join(os.tmpdir(),"st-")),N=72;
  await p.evaluate(()=>stinger());
  for(let i=0;i<N;i++){await p.evaluate(x=>frame(x),i/(N-1));await p.screenshot({path:`${T}/${String(i).padStart(3,"0")}.png`,omitBackground:true})}
  await b.close();
  execFileSync("ffmpeg",["-y","-loglevel","error","-framerate","60","-i",T+"/%03d.png","-c:v","libvpx-vp9","-pix_fmt","yuva420p","-auto-alt-ref","0","-crf","20","-b:v","0",R+"/stinger.webm"]);
  fs.rmSync(T,{recursive:true});
})();

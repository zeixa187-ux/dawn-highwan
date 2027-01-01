(function(){
  const c=window.HW, scene=document.body.dataset.szene, t=c[scene]||{};
  const still=location.search.includes("still");
  const esc=s=>String(s).replace(/[&<>]/g,m=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[m]));
  const svg=(k="")=>`<svg class="${k}" viewBox="0 0 1525 350.5"><path fill-rule="evenodd" d="${window.HW_LOGO}"/></svg>`;
  const cut=`<div class="cut">${svg("a")}${svg("b")}<div class="blade"></div></div>`;
  const b=document.body;
  b.classList.toggle("still",still);
  if(scene==="spiel"){
    b.innerHTML=`<div class="camw ${esc(c.kamera)}"><div class="frame"></div><div class="lab">${cut}<span class="mono">${esc(c.url)}</span></div></div>`;
    return;
  }
  if(scene==="kamera"){
    const z=c.zaehler,e=c.event,KEY="hw-dabs";
    b.classList.add("kamera");
    b.innerHTML=cut+`<div class="zaehler"><div class="offen"><span>${esc(z.offenText)}</span><b></b></div><div class="fertig"><span>${esc(z.fertigText)}</span><b></b></div></div>`
      +(e.text?`<div class="event"><span>${esc(e.text)}</span><b>${esc(e.datum)}</b></div>`:"");
    const start=()=>({offen:z.offen,fertig:z.fertig,von:z.offen+"/"+z.fertig});
    let v=start();
    // Stand merken; neue Startwerte in config.js setzen ihn zurück
    if(!still)try{const m=JSON.parse(localStorage.getItem(KEY));if(m&&m.von===v.von)v=m}catch(_){}
    const show=()=>{
      for(const k of ["offen","fertig"]){
        const el=b.querySelector("."+k+" b");
        if(el.textContent!==String(v[k])){if(el.textContent){el.classList.remove("hit");void el.offsetWidth;el.classList.add("hit")}el.textContent=v[k]}
      }
      if(!still)try{localStorage.setItem(KEY,JSON.stringify(v))}catch(_){}
    };
    const dazu=n=>{v.offen=Math.max(0,v.offen+n);show()};
    const weg=n=>{n=n>0?Math.min(n,v.offen):Math.max(n,-v.fertig);v.offen-=n;v.fertig+=n;show()};
    show();
    // OBS > Rechtsklick auf die Quelle > Interagieren: Klick = +1, Rechtsklick = -1
    for(const [k,f] of [["offen",dazu],["fertig",weg]]){
      const el=b.querySelector("."+k);
      el.onclick=()=>f(1);el.oncontextmenu=ev=>{ev.preventDefault();f(-1)};
    }
    const kanal=String(z.kanal||"").trim().toLowerCase().replace(/^[#@]/,"");
    if(kanal&&!still)(function verbinden(){
      // liest den Chat anonym mit, kein Login nötig
      const ws=new WebSocket("wss://irc-ws.chat.twitch.tv:443");
      ws.onopen=()=>{ws.send("CAP REQ :twitch.tv/tags");ws.send("NICK justinfan"+Math.floor(10000+Math.random()*80000));ws.send("JOIN #"+kanal)};
      ws.onmessage=m=>{for(const l of String(m.data).split("\r\n")){
        if(l.startsWith("PING")){ws.send("PONG :tmi.twitch.tv");continue}
        const t=l.match(/^@(\S+) \S+ PRIVMSG #\S+ :(.*)$/);
        if(!t||!/(^|;)mod=1(;|$)|(^|[;,=])(broadcaster|moderator|lead_moderator)\//.test(t[1]))continue;
        const [bef,arg]=t[2].trim().toLowerCase().split(/\s+/);
        if(bef!==z.befehl.toLowerCase())continue;
        if(!arg)weg(1);
        else if(arg==="reset"){v=start();show()}
        else if(/^[+-]\d{1,3}$/.test(arg))dazu(+arg);
      }};
      ws.onclose=()=>setTimeout(verbinden,5000);
    })();
    return;
  }
  const head=`<div><div class="mono">${esc(t.zeile)}</div><div class="display"><span id="t">${esc(t.titel)}</span>${scene==="chat"?" ":"<br>"}<span class="gold">${esc(t.gold)}</span></div></div>`;
  if(scene==="chat"){
    b.classList.add("chat");
    b.innerHTML=`<div class="bg">${svg()}</div><div class="frame cam"></div><div class="frame box"><div class="mono">Chat</div></div>
      <div class="bar">${head}<div class="right">${cut}<div class="mono">${esc(c.url)}</div></div></div>`;
    return;
  }
  b.classList.add("full");
  const timer=scene==="start"&&c.countdownMinuten>0&&!still;
  b.innerHTML=`<div class="bg">${svg()}</div>${cut.replace('"cut"','"cut mark"')}
    <div class="foot">${head}<div class="right">${timer?'<div class="count"></div>':""}<div class="mono pill">${esc(c.url)}</div></div></div>`;
  if(timer){
    const end=Date.now()+c.countdownMinuten*60000, el=b.querySelector(".count");
    const tick=()=>{
      const s=Math.max(0,Math.ceil((end-Date.now())/1000));
      if(!s){el.remove();document.getElementById("t").textContent=t.danach;clearInterval(iv);return}
      const x=String(Math.floor(s/60)).padStart(2,"0")+":"+String(s%60).padStart(2,"0");
      el.innerHTML=[...x].map(k=>`<i class="${k===":"?"c":""}">${k}</i>`).join("");
    };
    const iv=setInterval(tick,250);tick();
  }
})();

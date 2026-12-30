/* FAN1 • read-only recording, isolated from the active gateway and its ledger. */
(() => {
  "use strict";
  const ids = ["left", "both", "stop"];
  const labels = {
    title: ["Bench results", "बेंच परीक्षण के नतीजे", "சோதனை முடிவுகள்"],
    recorded: ["Recorded hardware", "वास्तविक उपकरण की रिकॉर्डिंग", "பதிவான சாதனத் தரவு"],
    date: ["29 Dec 2026", "29 दिस॰ 2026", "29 டிச 2026"],
    bench: ["12 V DC fan", "12 V DC पंखा", "12 V DC விசிறி"],
    export: ["Export readings", "रीडिंग डाउनलोड करें", "அளவுகளைப் பதிவிறக்கவும்"],
    measured: ["Measured difference", "मापा गया अंतर", "அளவிடப்பட்ட வேறுபாடு"],
    measuredInfo: ["Running control minus acknowledged stop", "लगातार चलने और पुष्टि के बाद रुकने का अंतर", "தொடர்ந்து ஓடியதற்கும் உறுதிசெய்து நிறுத்தியதற்கும் உள்ள வேறுபாடு"],
    credit: ["KAAN estimate", "KAAN का अनुमान", "KAAN மதிப்பீடு"],
    creditInfo: ["Credited for the acknowledged stop", "पुष्टि के साथ रोकने पर दर्ज बचत", "உறுதிசெய்து நிறுத்தியதற்கான பதிவு"],
    noCredit: ["Stop without Done", "पुष्टि के बिना रोका", "உறுதிப்படுத்தாமல் நிறுத்தியது"],
    noCreditInfo: ["Power fell. No credit was issued.", "बिजली की खपत घटी। बचत दर्ज नहीं हुई।", "மின்நுகர்வு குறைந்தது. சேமிப்பு பதிவாகவில்லை."],
    trace: ["Fan power", "पंखे की पावर", "விசிறியின் மின்திறன்"],
    energy: ["Break energy", "विराम में खपत", "இடைவேளை மின்நுகர்வு"],
    energyInfo: ["Cumulative use through minute 15", "15 मिनट तक की कुल खपत", "15 நிமிடங்கள் வரையிலான மொத்தப் பயன்பாடு"],
    aligned: ["Three runs aligned by elapsed time", "तीनों परीक्षण एक समय पैमाने पर", "மூன்று சோதனைகளும் ஒரே நேர அளவில்"],
    play: ["Play at 16×", "16× गति से चलाएँ", "16× வேகத்தில் இயக்கு"],
    pause: ["Pause", "रोकें", "இடைநிறுத்து"],
    scrub: ["Elapsed time", "बीता समय", "கடந்த நேரம்"],
    left: ["Left running", "चलता रहा", "தொடர்ந்து ஓடியது"],
    both: ["Done + stop", "पुष्टि और बंद", "உறுதிசெய்து நிறுத்தியது"],
    stop: ["Stop only", "सिर्फ़ बंद", "நிறுத்தம் மட்டும்"],
    alert: ["Alert", "चेतावनी", "எச்சரிக்கை"],
    done: ["Done", "पुष्टि", "உறுதி"],
    off: ["Stop cue", "बंद करने का संकेत", "நிறுத்துவதற்கான குறிப்பு"],
    end: ["Break ends", "विराम समाप्त", "இடைவேளை முடிவு"],
    used: ["Used", "खपत", "பயன்பாடு"],
    saved: ["Credited", "दर्ज बचत", "பதிவான சேமிப்பு"],
    ledger: ["Break comparison", "विराम की तुलना", "இடைவேளை ஒப்பீடு"],
    case: ["Trial", "परीक्षण", "சோதனை"],
    details: ["How to read these results", "इन नतीजों को कैसे समझें", "முடிவுகளைப் புரிந்துகொள்ள"],
    explanation: ["Each run lasted 16 minutes. The first 15 minutes count towards break energy. The final minute closes the ledger.", "हर परीक्षण 16 मिनट का था। पहले 15 मिनट की खपत गिनी गई। अंतिम मिनट में बचत का हिसाब पूरा हुआ।", "ஒவ்வொரு சோதனையும் 16 நிமிடங்கள். முதல் 15 நிமிடங்கள் மட்டுமே கணக்கில் சேரும். கடைசி நிமிடத்தில் பதிவு நிறைவடைகிறது."],
    method: ["In the second run, software clicked Done at the operator’s request. The operator switched the fan off by hand in both stop trials.", "दूसरे परीक्षण में ऑपरेटर के निर्देश पर सॉफ़्टवेयर ने पुष्टि की। दोनों बार ऑपरेटर ने पंखा हाथ से बंद किया।", "இரண்டாவது சோதனையில் இயக்குநரின் வேண்டுகோளின்படி மென்பொருள் உறுதிசெய்தது. இரண்டு சோதனைகளிலும் இயக்குநரே விசிறியை நிறுத்தினார்."],
    seen: ["Sustained stop detected", "लगातार बंद होने की पुष्टि", "தொடர்ந்து நின்றது உறுதியான நேரம்"],
    caution: ["One uncalibrated sensor measured all three runs. Startup voltage dips occurred before the timed runs and remain unresolved. These results apply to this fan only.", "तीनों परीक्षणों में एक ही सेंसर का उपयोग हुआ। इसका स्वतंत्र अंशांकन नहीं हुआ। परीक्षण शुरू होने से पहले वोल्टेज में गिरावट का कारण अभी अज्ञात है। ये नतीजे केवल इस पंखे के हैं।", "மூன்று சோதனைகளிலும் ஒரே உணரி பயன்படுத்தப்பட்டது. அதன் துல்லியம் தனியாகச் சரிபார்க்கப்படவில்லை. சோதனைகளுக்கு முன் ஏற்பட்ட மின்னழுத்தச் சரிவின் காரணம் தெரியவில்லை. இந்த முடிவுகள் இந்த விசிறிக்கு மட்டுமே பொருந்தும்."],
    unavailable: ["Recording unavailable", "रिकॉर्डिंग उपलब्ध नहीं है", "பதிவு கிடைக்கவில்லை"],
    select: ["Show or hide traces", "रेखाएँ दिखाएँ या छिपाएँ", "வரைவுகளைக் காட்டு அல்லது மறை"],
    jump: ["Jump to event", "घटना पर जाएँ", "நிகழ்வுக்குச் செல்"],
    timer: ["min", "मिनट", "நிமி"],
  };
  function translate() {
    const lang = document.documentElement.lang.split("-")[0];
    const index = { en: 0, hi: 1, ta: 2 }[lang] || 0;
    return Object.fromEntries(Object.entries(labels).map(([key, values]) => [key, values[index]]));
  }
  const clock = s => String(Math.floor(s / 60)).padStart(2,"0") + ":" + String(s % 60).padStart(2,"0");
  const wh = v => `${v ? v.toFixed(5) : "0"} <span>Wh</span>`;
  const svg = path => `<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${path}"/></svg>`;
  const events = d => [[d.both.alert_s,"alert"],[d.both.done_s,"done"],[300,"off"],[900,"end"]];
  const data = window.FAN1_TRIALS;

  window.fan1Page = function () {
    const t = translate();
    if (!data) return `<h1>${t.title}</h1><p>${t.unavailable}</p>`;
    const facts = [
      ["measured",data.left.measured_Wh - data.both.measured_Wh],
      ["credit",data.both.estimated_Wh],
      ["noCredit",data.stop.estimated_Wh]
    ];
    // Bind after the synchronous mount even if a previous route still awaits the gateway.
    queueMicrotask(window.bindFan1);
    return `<section class="fan1" id="fan1-record">
      <div class="fn-head">
        <div><h1>${t.title}</h1><div class="fn-sub"><b>${t.recorded}</b><span>FAN1 · ${t.bench} · ${t.date}</span></div></div>
        <button type="button" class="fn-btn" id="fn-download">${svg("M12 3v12m-5-5 5 5 5-5M4 15v6h16v-6")}${t.export}</button>
      </div>
      <dl class="fn-stats">${facts.map(([key,v])=>`<div><dt>${t[key]}</dt><dd>${wh(v)}</dd><dd class="fn-caption">${t[key+"Info"]}</dd></div>`).join("")}</dl>
      <section class="fn-panel">
        <div class="fn-head">
          <div><div class="fn-view">
            <button type="button" aria-pressed="true">${t.trace}</button>
            <button type="button" aria-pressed="false">${t.energy}</button>
          </div><p id="fn-info">${t.aligned}</p></div>
          <div class="fn-player"><b id="fn-clock"></b><button type="button" class="fn-btn" id="fn-play"></button></div>
        </div>
        <div class="fn-legend" role="group" aria-label="${t.select}">
          ${ids.map(k=>`<button type="button" data-fn-series="${k}" class="fn-${k}" aria-pressed="true"><i aria-hidden="true"></i>${t[k]}<strong></strong></button>`).join("")}
        </div>
        <div class="fn-graph"><canvas aria-hidden="true"></canvas></div>
        <input class="fn-seek" type="range" min="0" step="1" max="959" aria-label="${t.scrub}" value="302">
        <div class="fn-events" role="group" aria-label="${t.jump}">
          ${events(data).map(([s,key])=>`<button type="button" data-fn-time="${s}"><b>${clock(s)}</b>${t[key]}</button>`).join("")}
        </div>
      </section>
      <div class="fn-foot">
        <section class="fn-panel">
          <h2>${t.ledger}</h2>
          <table><thead><tr><th scope="col">${t.case}</th><th scope="col">${t.used} (Wh)</th><th scope="col">${t.saved} (Wh)</th></tr></thead>
          <tbody>${ids.map(k=>`<tr><th scope="row">${t[k]}</th><td>${data[k].measured_Wh.toFixed(5)}</td><td>${data[k].estimated_Wh || "0"}</td></tr>`).join("")}</tbody></table>
          <p>${t.explanation}</p>
        </section>
        <section class="fn-panel"><h2>${t.details}</h2><p>${t.method}</p>
          <p class="fn-seen">${t.seen}<br>
            ${t.both} <b>${clock(data.both.first_sustained_off_index)}</b> · ${t.stop} <b>${clock(data.stop.first_sustained_off_index)}</b>
          </p>
          <p class="fn-caution">${t.caution}</p>
        </section>
      </div>
    </section>`;
  };

  function download() {
    const lines = ["second,left_running_W,done_and_stop_W,stop_only_W"];
    for (let i = 0; i < data.left.watts.length; i++) {
      lines.push([i, ...ids.map(k=>data[k].watts[i])].join(","));
    }
    const url = URL.createObjectURL(new Blob([lines.join("\r\n")+"\r\n"],{type:"text/csv;charset=utf-8"}));
    const a = document.createElement("a");
    a.href = url; a.download = "KAAN-FAN1-2026-12-29-watts.csv";
    document.body.append(a); a.click(); a.remove();
    setTimeout(()=>URL.revokeObjectURL(url),10000);
  }

  window.bindFan1 = function () {
    const root = document.getElementById("fan1-record");
    if (!root || root.dataset.bound) return;
    root.dataset.bound = "1";
    const t = translate(), $ = s => root.querySelector(s);
    const canvas = $("canvas"), seek = $(".fn-seek"), play = $("#fn-play");
    const series = [...root.querySelectorAll("[data-fn-series]")];
    const keys = [...root.querySelectorAll("[data-fn-time]")];
    const visible = [true,true,true];
    // Index i is the start of the i-th one-second interval. Its energy contribution
    // first appears at i+1. The closing minute is outside the measured break.
    const energy = {};
    for (const id of ids) {
      let total=0;
      energy[id]=data[id].watts.map((_,j)=>{
        if(j>0 && j<=900)total+=data[id].watts[j-1]/3600;
        return total;
      });
    }
    let second=Number(seek.value), frame=0, cumulative=false, initial=true;
    const values = k => cumulative ? energy[k] : data[k].watts;
    const reading = k => values(k)[second].toFixed(cumulative?5:4) + (cumulative?" Wh":" W");
    const max = Number(seek.max);

    function draw() {
      const css = getComputedStyle(root), color = name=>css.getPropertyValue("--"+name).trim();
      const w=canvas.clientWidth, h=canvas.clientHeight;
      if (!w || !h) return;
      const ratio = Math.min(3,window.devicePixelRatio || 1);
      canvas.width=Math.round(w*ratio); canvas.height=Math.round(h*ratio);
      const ctx=canvas.getContext("2d");
      ctx.scale(ratio,ratio);
      const ceiling=cumulative ? .56 : 2.25;
      const x=j=>46+(w-58)*j/max, y=v=>h-25-v*(h-40)/ceiling;
      function line(ax,ay,bx,by,c,pattern=[]) {
        ctx.strokeStyle=c; ctx.lineWidth=1; ctx.setLineDash(pattern);
        ctx.beginPath(); ctx.moveTo(ax,ay); ctx.lineTo(bx,by); ctx.stroke();
      }
      ctx.font="12px Segoe UI, Arial, sans-serif";
      ctx.fillStyle=color("surface-2"); ctx.fillRect(x(900),y(ceiling),x(max)-x(900),y(0)-y(ceiling));
      ctx.textAlign="right";
      for (const v of (cumulative?[0,.1,.2,.3,.4,.5]:[0,.5,1,1.5,2])) {
        line(x(0),y(v),x(max),y(v),color("border"));
        ctx.fillStyle=color("text-2"); ctx.fillText(v+(cumulative?" Wh":" W"),41,y(v)+4);
      }
      const labelSpace=ctx.measureText("16 "+t.timer).width+12;
      const step=[2,4,8,16].find(n=>(w-58)*n/16>=labelSpace*1.5)||16;
      for(let m=0;m<=16;m+=step) {
        ctx.textAlign=m===0?"left":m===16?"right":"center";
        ctx.fillText(m+" "+t.timer,x(Math.min(m*60,max)),h-5);
      }
      events(data).forEach(([s])=>line(x(s),y(ceiling),x(s),y(0),color("fn-guide"),[3,4]));
      // A dashed line exposes coincident stopped readings from the two trials.
      const pens=series.map(el=>getComputedStyle(el).getPropertyValue("--fn-pen").trim());
      ids.forEach((k,i)=>{
        if(!visible[i])return;
        ctx.lineJoin="round"; ctx.lineWidth=2; ctx.setLineDash([[],[],[7,5]][i]);
        ctx.strokeStyle=pens[i]; ctx.beginPath();
        values(k).forEach((v,j)=>ctx.lineTo(x(j),y(v)));
        ctx.stroke();
        if(i===1) {
          ctx.lineTo(x(max),y(0)); ctx.lineTo(x(0),y(0)); ctx.closePath();
          const tint=ctx.createLinearGradient(0,y(ceiling),0,y(0));
          tint.addColorStop(0,"rgba(61,205,88,.17)"); tint.addColorStop(1,"rgba(61,205,88,.025)");
          ctx.fillStyle=tint; ctx.fill();
        }
      });
      line(x(second),y(ceiling),x(second),y(0),color("text"));
      ids.forEach((k,i)=>{
        if(!visible[i])return;
        const v=values(k)[second];
        ctx.beginPath(); ctx.arc(x(second),y(v),i===1?6:4,0,2*Math.PI);
        ctx.fillStyle=pens[i]; ctx.fill();
        ctx.strokeStyle=color("surface"); ctx.lineWidth=1; ctx.stroke();
      });
    }
    function move(n) {
      second=Math.max(0,Math.min(max,n));
      seek.value=String(second);
      $("#fn-clock").textContent=clock(second);
      const spoken=[clock(second)];
      ids.forEach((k,i)=>{
        const v=reading(k);
        series[i].querySelector("strong").textContent=visible[i]?v:"—";
        if(visible[i])spoken.push(t[k]+" "+v);
        series[i].setAttribute("aria-pressed",String(visible[i]));
        series[i].setAttribute("aria-disabled",String(visible[i] && visible.filter(Boolean).length===1));
      });
      seek.setAttribute("aria-valuetext",spoken.join(", "));
      keys.forEach((el,i)=>{
        const current=second>=Number(el.dataset.fnTime) &&
          (!keys[i+1] || second<Number(keys[i+1].dataset.fnTime));
        if(current)el.setAttribute("aria-current","step");
        else el.removeAttribute("aria-current");
      });
      draw();
    }
    function pause() {
      cancelAnimationFrame(frame); frame=0;
      play.innerHTML=svg("M7 4v16l13-8Z")+t.play;
    }
    function jump(n) {
      initial=false; pause(); move(n);
    }
    play.onclick=()=>{
      if(frame)return pause();
      const base=initial || second===max ? 0 : second, start=performance.now();
      initial=false;
      play.innerHTML=svg("M8 5v14M16 5v14")+t.pause;
      function step(now) {
        if(!root.isConnected)return pause();
        const n=Math.floor(base+Math.max(0,now-start)*.016);
        if(n!==second)move(n);
        if(second>=max)return pause();
        frame=requestAnimationFrame(step);
      }
      frame=requestAnimationFrame(step);
    };
    series.forEach((el,i)=>el.onclick=()=>{
      if(el.getAttribute("aria-disabled")==="true")return;
      visible[i]=!visible[i]; move(second);
    });
    const modes = [...root.querySelectorAll(".fn-view button")];
    modes.forEach((el,i)=>el.onclick=()=>{
      cumulative=i===1;
      modes.forEach(b=>b.setAttribute("aria-pressed",String(b===el)));
      $("#fn-info").textContent=cumulative?t.energyInfo:t.aligned;
      move(second);
    });
    keys.forEach(el=>el.onclick=()=>jump(+el.dataset.fnTime));
    seek.oninput=()=>jump(Number(seek.value));
    function pick(e) {
      const box=canvas.getBoundingClientRect();
      jump(Math.round(max*(e.clientX-box.left-46)/(box.width-58)));
    }
    canvas.onpointerdown=e=>{
      if(e.button!==0)return;
      canvas.setPointerCapture(e.pointerId); pick(e);
    };
    canvas.onpointermove=e=>{if(canvas.hasPointerCapture(e.pointerId))pick(e)};
    $("#fn-download").onclick=download;

    const size=new ResizeObserver(draw), theme=new MutationObserver(draw);
    const disposal=new MutationObserver(()=>{
      if(root.isConnected)return;
      pause(); size.disconnect(); theme.disconnect(); disposal.disconnect();
    });
    size.observe(canvas);
    theme.observe(document.documentElement,{attributes:true,attributeFilter:["data-theme"]});
    disposal.observe(root.parentElement,{childList:true});
    pause(); move(second);
  };
})();

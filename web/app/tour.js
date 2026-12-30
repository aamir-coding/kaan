/* The tour is a read-only worked example. The last two steps read archived evidence. */
(() => {
  "use strict";
  const words = {
    title:["Guided tour","निर्देशित डेमो","வழிகாட்டியுடன் செயல்விளக்கம்"],
    steps:["Tour steps","डेमो के चरण","செயல்விளக்கப் படிகள்"],
    one:["Waste","बर्बादी","விரயம்"], two:["Alert","अलर्ट","எச்சரிக்கை"],
    three:["Credit","बचत","பதிவு"], four:["Fan trials","पंखे के परीक्षण","விசிறி சோதனைகள்"], five:["Evidence","प्रमाण","சான்றுகள்"],
    next:["Next","आगे","அடுத்து"], back:["Back","पीछे","பின்"], exit:["Exit tour","डेमो बंद करें","வெளியேறு"],
    restart:["Start over","फिर से देखें","மீண்டும் தொடங்கு"], finish:["Explore dashboard","डैशबोर्ड खोलें","முகப்புக்குச் செல்"],
    example:["Worked example","गणना का उदाहरण","கணக்கீட்டு எடுத்துக்காட்டு"],
    source:["Recorded hardware · 29 Dec 2026","हार्डवेयर की रिकॉर्डिंग · 29 दिस॰ 2026","சாதனப் பதிவு · 29 டிச 2026"],
    simulation:["Factory simulation","कारखाने का सिमुलेशन","தொழிற்சாலை உருவகப்படுத்தல்"],
    h1:["Where did the electricity go?","बिजली कहाँ खर्च हुई?","மின்சாரம் எங்கே செலவானது?"],
    p1:["A monthly bill hides short periods of waste. Follow one motor that keeps drawing 6 kW through a 15-minute break.","महीने के बिल में छोटी-छोटी बर्बादियाँ छिप जाती हैं। इस मोटर को देखें जो 15 मिनट के विराम में भी 6 kW लेती है।","மாதக் கட்டணத்தில் சிறு விரயங்கள் தெரிவதில்லை. 15 நிமிட இடைவேளையிலும் 6 kW மின்திறன் எடுக்கும் ஒரு மோட்டாரைப் பார்ப்போம்."],
    note1:["At ₹8 per kWh, that is ₹12 in a single break. KAAN measures individual loads locally, even without internet.","₹8 प्रति kWh की दर से एक विराम में ₹12 खर्च होते हैं। KAAN बिना इंटरनेट भी हर मोटर की खपत अलग से मापता है।","ஒரு kWhக்கு ₹8 என்றால் ஓர் இடைவேளையில் ₹12 செலவாகிறது. இணையம் இல்லாமலும் ஒவ்வொரு சுமையையும் KAAN உள்ளூரில் அளவிடுகிறது."],
    load:["Motor demand","मोटर की पावर","மோட்டார் மின்திறன்"], duration:["Break length","विराम की अवधि","இடைவேளை நேரம்"], cost:["Cost if left on","चालू छोड़ने की लागत","தொடர்ந்து ஓடினால் செலவு"],
    h2:["Catch the missed stop","चालू छूटी मोटर पहचानें","நிறுத்தத் தவறிய மோட்டாரைக் கண்டறிதல்"],
    p2:["The gateway compares power readings with the shift schedule. Three consecutive idle readings trigger a break alert.","गेटवे पावर रीडिंग की तुलना शिफ़्ट के समय से करता है। लगातार तीन बार बिना काम के खपत दिखने पर अलर्ट आता है।","பணி நேரத்துடன் மின்திறன் அளவுகளை நுழைவகம் ஒப்பிடுகிறது. வேலை இல்லாமல் மூன்று முறை தொடர்ந்து இயங்கினால் எச்சரிக்கை வரும்."],
    note2:["The technician checks whether the motor can stop safely. KAAN only advises. The operator controls the equipment.","तकनीशियन जाँचता है कि मोटर सुरक्षित रूप से रोकी जा सकती है या नहीं। KAAN सिर्फ़ सलाह देता है। उपकरण का नियंत्रण ऑपरेटर के पास है।","பாதுகாப்பாக நிறுத்த முடியுமா எனத் தொழில்நுட்பர் சரிபார்க்கிறார். KAAN ஆலோசனை மட்டுமே அளிக்கிறது. இயக்குநரே கருவியைக் கட்டுப்படுத்துகிறார்."],
    break:["Break begins","विराम शुरू","இடைவேளை தொடக்கம்"], hit:["Idle reading","बिना काम की खपत","வேலையின்றி இயக்கம்"], alert:["Alert raised","अलर्ट जारी","எச்சரிக்கை"],
    h3:["What earns a credit?","बचत कब दर्ज होती है?","சேமிப்பு எப்போது பதிவாகும்?"],
    p3:["Try both switches. A named confirmation and a metered stop must occur within 15 minutes of each other. Move the slider to model an early restart.","दोनों विकल्प आज़माएँ। नाम सहित पुष्टि और मीटर पर रुकने की रीडिंग में अधिकतम 15 मिनट का अंतर होना चाहिए। जल्दी दोबारा चालू करने का असर स्लाइडर से देखें।","இரண்டு தேர்வுகளையும் முயலுங்கள். பெயருடன் உறுதிப்படுத்துவதற்கும் மீட்டரில் நிறுத்தம் பதிவாவதற்கும் இடையே 15 நிமிடங்களுக்குள் இருக்க வேண்டும். முன்பே மீண்டும் இயக்கினால் என்ன ஆகும் எனப் பாருங்கள்."],
    ack:["Operator confirmed Done","ऑपरेटर ने पुष्टि की","இயக்குநர் உறுதிசெய்தார்"], stop:["Meter confirmed the stop","मीटर ने रुकने की पुष्टि की","நிறுத்தத்தை மீட்டர் உறுதிசெய்தது"],
    time:["Off time after 08:06","08:06 के बाद बंद अवधि","08:06க்குப் பின் நின்ற நேரம்"], min:["min","मिनट","நிமி"],
    credited:["Estimated credit","अनुमानित बचत","மதிப்பிட்ட சேமிப்பு"],
    note3:["The break ends at 08:15. One minute off earns 0.10 kWh with both checks. This exercise never writes to the ledger.","विराम 08:15 पर समाप्त होता है। दोनों पुष्टियों के साथ एक मिनट बंद रहने पर 0.10 kWh बचत दर्ज होगी। इस अभ्यास से लेजर नहीं बदलता।","இடைவேளை 08:15க்கு முடிகிறது. இரு சரிபார்ப்புகளும் இருந்தால் ஒரு நிமிட நிறுத்தத்திற்கு 0.10 kWh பதிவாகும். இந்தப் பயிற்சி பேரேட்டை மாற்றாது."],
    h4:["Two stops. One credit.","दो बार रुका। बचत एक बार दर्ज हुई।","இரு நிறுத்தங்கள். ஒரே சேமிப்புப் பதிவு."],
    p4:["Compare the three recorded 12 V fan runs. Both stops cut energy use. Only the run with an operator-authorized software acknowledgement earned credit.","12 V पंखे की तीन रिकॉर्डिंग की तुलना करें। दोनों बार रुकने से खपत घटी। बचत केवल ऑपरेटर की अनुमति से सॉफ़्टवेयर द्वारा पुष्टि वाले परीक्षण में दर्ज हुई।","12 V விசிறியின் மூன்று பதிவுகளை ஒப்பிடுங்கள். இரு நிறுத்தங்களிலும் மின்நுகர்வு குறைந்தது. இயக்குநரின் அனுமதியுடன் மென்பொருள் உறுதிசெய்த சோதனையில் மட்டுமே சேமிப்பு பதிவானது."],
    note4:["The fan tests the credit rule. One uncalibrated DC load cannot establish factory savings or meter accuracy.","पंखे से बचत दर्ज करने का नियम जाँचा गया। एक बिना अंशांकन वाले DC लोड से कारखाने की बचत या मीटर की सटीकता साबित नहीं होती।","விசிறி சோதனை சேமிப்புப் பதிவு விதியைச் சரிபார்க்கிறது. அளவுத்திருத்தம் செய்யாத ஒரு DC சுமையால் தொழிற்சாலைச் சேமிப்பையோ மீட்டர் துல்லியத்தையோ நிரூபிக்க முடியாது."],
    left:["Left running","चालू छोड़ा","தொடர்ந்து இயங்கியது"], both:["Done + stop","पुष्टि और बंद","உறுதி + நிறுத்தம்"], stopOnly:["Stop only","सिर्फ़ बंद","நிறுத்தம் மட்டும்"],
    energy:["Break energy","विराम में खपत","இடைவேளை நுகர்வு"], difference:["Less than control","नियंत्रण से कम खपत","ஒப்பீட்டை விடக் குறைவு"],
    h5:["How well does it scale?","बड़े पैमाने पर नतीजे कैसे रहे?","பல ஆலைகளில் முடிவு என்ன?"],
    p5:["The plant twin pairs each intervention with the same factory taking no action. This gives a known saving against which to test the ledger.","सिमुलेशन में हर कार्रवाई की तुलना उसी कारखाने में बिना कार्रवाई से की गई। इससे वास्तविक सिमुलेटेड बचत और लेजर की तुलना हो पाती है।","ஒவ்வொரு மாற்றத்தையும் அதே ஆலையில் நடவடிக்கை எடுக்காத நிலையுடன் மாதிரி ஒப்பிடுகிறது. இதனால் கணக்கிட்ட சேமிப்புடன் பேரேட்டைப் பரிசோதிக்கலாம்."],
    note5:["The next test is a metered factory pilot with production counts. The simulation holds output constant and cannot predict a specific site's return.","अगला चरण उत्पादन गिनती और मीटर सहित कारखाने में परीक्षण है। सिमुलेशन में उत्पादन स्थिर है। इससे किसी खास कारखाने का मुनाफ़ा तय नहीं होता।","அடுத்த படி உற்பத்தி எண்ணிக்கையுடன் ஆலையில் மீட்டர் சோதனை. மாதிரியில் உற்பத்தி மாறாது. குறிப்பிட்ட ஆலையின் பலனை இதனால் கணிக்க முடியாது."],
    cases:["Intervention runs","कार्रवाई वाले परीक्षण","நடவடிக்கைச் சோதனைகள்"], err:["90th percentile absolute error","निरपेक्ष त्रुटि का 90वाँ प्रतिशतक","முழுப் பிழையின் 90ஆம் சதமானம்"],
    controls:["Controls with zero credit","बिना कार्रवाई के शून्य बचत","பூஜ்ஜியப் பதிவுள்ள கட்டுப்பாடுகள்"], over:["Overestimates above 1%","1% से अधिक अतिरिक्त बचत दर्ज","1%க்கு மேல் மிகை மதிப்பீடுகள்"],
    missing:["Evidence unavailable. Open Evidence to retry.","प्रमाण उपलब्ध नहीं है। फिर से प्रयास के लिए प्रमाण खोलें।","சான்றுகள் கிடைக்கவில்லை. மீண்டும் முயல சான்றுகளைத் திறக்கவும்."],
    resume:["Resume tour","डेमो जारी रखें","தொடரவும்"],
  };
  const text = key => words[key][{hi:1,ta:2}[S.lang] || 0];
  const keys = ["one","two","three","four","five"];
  const links = ["motors","alerts","savings","fan1","evidence"];
  const statLine = (key, value) => `<div class="tour-stat"><span>${text(key)}</span><b>${value}</b></div>`;
  const route = n => "#/tour/" + n;
  const motor = `<svg class="tour-motor" aria-hidden="true" viewBox="0 0 330 150" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linejoin="round">
    <defs><pattern id="mesh" width="15" height="15" patternUnits="userSpaceOnUse"><path d="M0 0H15V15" opacity=".16"/></pattern></defs>
    <rect width="330" height="150" stroke="none" fill="url(#mesh)"/>
    <path d="M68 133H238M99 119L90 133H210L202 119M59 69H89V87H59Z"/>
    <rect x="85" y="37" width="146" height="82" rx="15"/><path d="M108 37V119M215 37V119M137 37V18H186V37M145 26H177"/>
    <path d="M231 50H240Q251 50 251 64V92Q251 106 240 106H231"/>
    <path d="M120 50H203M120 62H203M120 74H203M120 86H203M120 98H203M120 110H203" opacity=".7"/>
    <path d="M10 78H32L39 57L47 99L54 78H66M251 78H270L277 57L286 99L293 78H320" stroke="#51de84" stroke-width="3"/>
  </svg>`;
  function panel(n) {
    if (n === 1) return motor + statLine("load","6 kW") + statLine("duration","15 " + text("min")) + statLine("cost","1.50 kWh · ₹12");
    if (n === 2) return ["break","hit","hit","alert"].map((key,i) =>
      `<div class="tour-event"><time>08:0${i}</time><i></i><strong>${text(key)}</strong><span>6 kW</span></div>`).join("");
    if (n === 3) return `<form id="credit-lab">
      ${["ack","stop"].map(k=>`<label><input type="checkbox" name="${k}" checked>${text(k)}</label>`).join("")}
      <label for="off-time">${text("time")}<b id="tour-min"></b></label>
      <input type="range" min="1" max="9" value="1" id="off-time" name="minutes">
      <div class="tour-stat"><span>${text("credited")}</span><output aria-live="polite"></output></div></form>`;
    if (n === 4 && window.FAN1_TRIALS) {
      const data = window.FAN1_TRIALS;
      return `<h2>${text("energy")}</h2>` + ["left","both","stop"].map(k => {
        const v = data[k].measured_Wh;
        return `<div class="tour-trial"><div><span>${text(k === "stop" ? "stopOnly" : k)}</span><b>${v.toFixed(5)} Wh</b></div>
          <div class="bar"><i style="width:${100*v/data.left.measured_Wh}%"></i></div>
          <small>${text("credited")} · ${data[k].estimated_Wh.toFixed(5)} Wh</small></div>`;
      }).join("") + statLine("difference", (data.left.measured_Wh-data.both.measured_Wh).toFixed(5)+" Wh");
    }
    return n === 5 ? '<div id="tour-results" aria-live="polite">…</div>' : text("missing");
  }
  let excursion = 0;
  window.tourReturn = current => {
    const bar = $("#tour-return");
    if (current === "tour") excursion = 0;
    bar.hidden = !excursion;
    if (excursion) bar.innerHTML = `<a href="${route(excursion)}">${icon("left")}${text("resume")} · ${excursion}/5</a><button data-exit-tour>${text("exit")}</button>`;
  };
  document.addEventListener("click", e => {
    if (e.target.closest("[data-view-step]")) excursion = Number(e.target.closest("[data-view-step]").dataset.viewStep);
    if (e.target.closest("[data-exit-tour]")) { excursion = 0; window.tourReturn(""); }
  });
  function credit() {
    const form = $("#credit-lab");
    const {ack, stop, minutes} = form.elements;
    const duration = stop.checked ? Number(minutes.value) : 0;
    minutes.disabled = !stop.checked;
    $("#tour-min").textContent = duration + " " + text("min");
    form.querySelector("output").textContent = (ack.checked ? 6 * duration / 60 : 0).toFixed(2) + " kWh";
  }
  Object.keys(LANGS).forEach((lang,i) => { T[lang].tour = words.title[i]; });
  page("tour", {
    group:"operate", ico:"play", every:30,
    mount(arg) {
      const n = /^[1-5]$/.test(arg) ? Number(arg) : 1;
      const ref = links[n-1];
      return `<section class="tour" data-step="${n}" aria-labelledby="tour-title">
        <div class="tour-heading"><b>${icon("play")}${text("title")} · ${n}/5</b>
        <a href="#/overview">${text("exit")}</a></div>
        <nav class="tour-track" aria-label="${text("steps")}">${keys.map((key,i) =>
          `<a href="${route(i+1)}" ${i+1===n?'aria-current="step"':""}><span>0${i+1}</span> ${text(key)}</a>`).join("")}</nav>
        <div class="tour-body">
          <div class="tour-story">
            <div class="tour-type">${text(n === 5 ? "simulation" : n === 4 ? "source" : "example")}</div>
            <h1 id="tour-title" tabindex="-1">${text("h"+n)}</h1>
            <p>${text("p"+n)}</p>
            <a class="tour-ref" data-view-step="${n}" href="#/${ref}">${icon(PAGES[ref].ico)}${esc(t(ref))} ${icon("chev")}</a>
          </div>
          <div class="tour-visual">${panel(n)}</div>
          <div class="tour-note">${icon("info")}<span>${text("note"+n)}</span></div>
        </div>
        <div class="tour-nav">
          ${n>1?`<a class="btn secondary" href="${route(n-1)}">${icon("left")}${text("back")}</a>`:""}
          ${n===5?`<a class="tour-reset" href="#/tour/1">${text("restart")}</a>`:""}
          <a class="btn primary" href="${n===5?"#/overview":route(n+1)}">${text(n===5?"finish":"next")}${icon("chev")}</a>
        </div></section>`;
    },
    async update() {
      const lab = $("#credit-lab");
      if (lab) { lab.oninput = credit; lab.onsubmit = e=>e.preventDefault(); credit(); }
      const results = $("#tour-results");
      if (!results) return;
      if (!S.ui.sims) S.ui.sims = await get("/api/sims").catch(()=>null);
      const p = S.ui.sims?.pooled;
      results.innerHTML = p ? statLine("cases",p.runs) + statLine("err",p.p90+"%") +
        statLine("over",p.above_one) + statLine("controls",p.zero_credit+" / "+p.controls) : text("missing");
    }
  });
})();

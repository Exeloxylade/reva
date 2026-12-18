// Embed in the existing preview so feedback uses the player's exact clock.
window.reviewDesk = function ({ state, seekTo, setPlaying, now, ready, audio }) {
  const style = document.createElement("style");
  style.textContent = `
    :root { --bg:#101216; --panel:#181b21; --border:#343943; --accent:#83e0bf; --gold:#9ce7cf; }
    .brand .tag { color:#a1e7d5; background:#1e3733; }
    .hud-strip { gap:12px; }
    .brand a { font-size:13px; color:#a1e7d5; text-decoration:none; }
    #btn-play { color:#102a25; background:#9ce7cf; }
    @media (min-width:1000px) { body:has(#notes:not([hidden])) { padding-right:370px; } }
    #notes { position:fixed; top:0; bottom:0; right:0; z-index:20; width:min(370px,100vw);
      background:var(--panel); padding:22px; overflow:auto; border-left:1px solid var(--border);
      box-shadow:-18px 0 46px #0005; user-select:text; font-size:14px; }
    #notes details {border-top:1px solid #38414c;padding:12px 0;color:#bbcfdd}
    #notes summary {cursor:pointer;color:#a1e7d5}
    #notes .jump {white-space:normal;text-align:left;display:block;width:100%;line-height:1.5;margin-top:6px}
    #notes select,#notes input {width:100%;margin:7px 0}
    #notes [hidden] {display:none!important}
    #notes h2 { font-size:21px; margin:6px 0 18px; }
    #notes textarea { width:100%; color:#f1f5fa; background:#101216; border:1px solid #48515e;
      border-radius:8px; font:inherit; padding:12px; margin:8px 0; resize:vertical; }
    #notes p { line-height:1.5; white-space:pre-wrap; overflow-wrap:anywhere; margin:9px 0; }
    #notes article { padding:12px 0; border-top:1px solid #363c45; }
    #notes small, #notes label { color:#b8c7d7; font-size:12px; }
    #notes article button { font-variant-numeric:tabular-nums; color:#a1e7d5; margin-right:8px; }
    #notes .mint, #open-notes { background:#9ce7cf; color:#102a25; font-weight:700; }
    #notes .actions { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:12px; }
    #notes #notice {color:#f3cf87;}
    #close-notes {float:right;}
    #notes button:disabled {opacity:.55; cursor:default;}
    .scrub-track .flag { position:absolute; top:-5px; width:3px; height:16px; background:#ffc75a; pointer-events:none; }
  `;
  document.head.append(style);
  document.querySelector(".brand .tag").textContent = "REVA 2.0";
  if (state.library) {
    const link = document.createElement("a");
    link.href = "/";
    link.textContent = "‹ Episodes";
    document.querySelector(".brand").prepend(link);
  }
  const button = document.createElement("button");
  button.id = "open-notes";
  document.querySelector(".top-actions").prepend(button);
  const panel = document.createElement("aside");
  panel.id = "notes";
  panel.hidden = true;
  panel.innerHTML = `
    <button id="close-notes">Close</button><h2>Review cut</h2>
    <small id="cut"></small><p id="notice" role="status"></p>
    <label for="feedback" id="location"></label>
    <textarea id="feedback" maxlength="4000" rows="3" placeholder="What should change here?"></textarea>
    <div class="actions">
      <button class="mint" data-action="note">Save note</button>
      <button data-action="revise">Request changes</button>
      <button data-action="approve">Approve this cut</button>
      <button data-action="lesson">Remember for style</button>
    </div>
    <div class="actions"><button id="annotate">Mark frame</button><button id="unmark">Clear mark</button>
    <button data-action="scene">Review scene</button></div>
    <details><summary>Storyboard</summary><div id="shots"></div></details>
    <details><summary>Versions</summary><p><button data-action="checkpoint">Save checkpoint</button></p>
      <select id="compare" aria-label="Compare versions"><option value="">Current cut</option></select>
      <input id="wipe" type="range" aria-label="Earlier cut visibility" value="50" hidden>
      <small>Save before editing. Reload after edits to compare.</small></details>
    <details><summary>Lessons from other episodes</summary><div id="memory"></div></details>
    <div id="history"></div>`;
  document.body.append(panel);
  const select = id => panel.querySelector("#" + id);
  const field = select("feedback");
  const notice = select("notice");
  const approve = panel.querySelector('[data-action="approve"]');
  function format(t) {
    const ticks = Math.round(t * 100);
    return Math.floor(ticks / 6000) + ":" + ((ticks % 6000) / 100).toFixed(2).padStart(5, "0");
  }
  let position = 0;
  const shell = document.querySelector(".stage-shell");
  const surface = document.createElement("div");
  surface.style.cssText = "position:absolute;inset:0;pointer-events:none;z-index:4;touch-action:none";
  const selection = document.createElement("div");
  selection.style.cssText = "position:absolute;border:2px solid #ffbe45;background:#ffbe451a;min-width:10px;min-height:10px";
  selection.hidden = true;
  surface.append(selection);
  shell.append(surface);
  let mark = null, anchor = null, previous = null;
  const point = e => {
    const box = surface.getBoundingClientRect();
    const clamp = x => Math.min(1,Math.max(0,x));
    return [clamp((e.clientX-box.left)/box.width),clamp((e.clientY-box.top)/box.height)];
  };
  function draw(value) {
    mark = value;
    selection.hidden = !mark;
    if (mark) {
      const [x,y,x2,y2] = mark.rect;
      Object.assign(selection.style,{left:100*x+"%",top:100*y+"%",width:100*(x2-x)+"%",height:100*(y2-y)+"%"});
    }
  }
  function stopMark() {
    surface.style.pointerEvents = "none";
    anchor = null;
  }
  select("annotate").onclick = () => {
    clearComparison();
    setPlaying(false);
    position = now();
    refresh();
    surface.style.pointerEvents = "auto";
    surface.style.cursor = "crosshair";
    notice.textContent = "Click an object or drag a box over the frame.";
  };
  surface.onpointerdown = e => {
    anchor = point(e);
    surface.setPointerCapture(e.pointerId);
  };
  surface.onpointermove = e => {
    if (!anchor) return;
    const [a,b] = anchor, [x,y] = point(e);
    draw({rect:[Math.min(a,x),Math.min(b,y),Math.max(a,x),Math.max(b,y)]});
  };
  surface.onpointerup = e => {
    if (!anchor) return;
    surface.onpointermove(e);
    const frame = document.querySelector(".ch-frame.active");
    const node = frame?.contentDocument?.elementFromPoint(anchor[0]*frame.clientWidth,anchor[1]*frame.clientHeight);
    mark.target = node?.closest("[data-reva-id]")?.dataset.revaId || node?.id || node?.tagName || "region";
    notice.textContent = "Selected " + mark.target + " · Add a note below.";
    stopMark();
    field.focus();
  };
  surface.onpointercancel = stopMark;
  select("unmark").onclick = () => {stopMark();draw(null);notice.textContent="";};
  const currentScene = () => state.chapters.find(c => position < c.end) || state.chapters.at(-1);
  function jumpTo(seconds, region) {
    clearComparison();
    setPlaying(false); seekTo(seconds); position=seconds; stopMark(); draw(region || null); refresh();
  }
  for(const shot of state.shots || []) {
    const link = document.createElement("button");
    link.className = "jump";
    link.textContent = format(shot.start) + "  " + shot.narration;
    link.title = shot.objective;
    link.onclick = () => jumpTo(shot.start);
    select("shots").append(link);
  }
  for(const lesson of state.style_lessons || []) {
    const line = document.createElement("p");
    line.textContent = lesson.text;
    select("memory").append(line);
  }
  const compare = select("compare");
  for(const [revision,take] of Object.entries(state.comparisons || {})){
    compare.add(new Option(take.time.slice(0,16).replace("T"," ")+" · "+revision.slice(0,8),revision));
  }
  function clearComparison(){
    previous?.remove(); previous=null;
    compare.value="";
    select("wipe").hidden=true;
  }
  compare.onchange = () => {
    const rev=compare.value;
    clearComparison();
    if(!rev) return;
    compare.value=rev;
    const scene=state.comparisons[rev].chapters.find(c=>position>=c.start && position<c.end);
    if(!scene){notice.textContent="No matching time in this version.";return;}
    stopMark();draw(null);
    const f=document.createElement("iframe");
    const [w,h]=state.size.split("x");
    f.style.cssText="position:absolute;inset:0;border:0;pointer-events:none;width:"+w+"px;height:"+h+"px;z-index:3";
    f.onload=()=>{
      let count=0;
      function paint(){
        if(previous!==f) return;
        const win=f.contentWindow;
        if(typeof win.render==="function" && win.READY!==false) win.render(position-scene.start);
        else if(++count<150) setTimeout(paint,60);
        else {clearComparison();notice.textContent="Checkpoint did not load.";}
      }
      paint();
    };
    f.src="__take__/"+rev+"/"+scene.file+"?w="+w+"&h="+h;
    previous=f;
    document.getElementById("stage-scaler").append(f);
    const wipe=select("wipe");
    wipe.hidden=false;
    wipe.oninput=()=>f.style.clipPath="inset(0 "+(100-wipe.value)+"% 0 0)";
    wipe.oninput();
    notice.textContent="Earlier cut on the left. Drag to compare.";
  };
  setInterval(()=>{
    if(!panel.hidden && Math.abs(now()-position)>.001) { stopMark();draw(null);clearComparison();position=now();refresh(); }
  },180);
  function refresh() {
    const sceneButton = panel.querySelector('[data-action="scene"]');
    sceneButton.hidden=state.status!=="active";
    sceneButton.textContent=currentScene()?.reviewed ? "Scene approved" : "Approve scene";
    button.textContent = "Review (" + state.events.length + ")";
    select("cut").textContent = state.style + " · " + state.revision.slice(0, 10) +
      (state.status === "finished" ? " · Finished" : state.approved ? " · Approved" : " · In review");
    panel.querySelector('[data-action="revise"]').hidden = state.status === "finished";
    approve.hidden = state.status !== "active" || state.approved || state.warnings.length > 0;
    select("location").textContent = "Feedback at " + format(position);
  }
  function close() {
    stopMark();draw(null);clearComparison();
    panel.hidden = true;
    window.dispatchEvent(new Event("resize"));
    button.focus();
  }
  function addEvent(event) {
    const row = document.createElement("article");
    if (event.seconds != null) {
      const jump = document.createElement("button");
      jump.textContent = format(event.seconds);
      jump.onclick = () => jumpTo(event.seconds, event.mark);
      row.append(jump);
      const mark = document.createElement("i");
      mark.className = "flag";
      mark.style.left = (100 * event.seconds / state.duration) + "%";
      document.getElementById("scrub-track").append(mark);
    }
    const meta = document.createElement("small");
    meta.textContent = event.kind + " · " + event.time.slice(0, 10) +
      (event.revision === state.revision ? "" : " · earlier cut");
    const message = document.createElement("p");
    message.textContent = event.text + (event.mark ? " ["+event.mark.target+"]" : "");
    row.append(meta, message);
    if(event.kind==="render" && event.inspection){
      const report=document.createElement("a");
      report.href="./"+event.inspection+"/frames.jpg";
      report.target="_blank";report.rel="noopener";
      report.style.color="#a1e7d5";
      report.textContent="Inspection sheet";
      row.append(report);
      for(const w of event.warnings||[]){
        const flag=document.createElement("button");
        flag.className="jump";
        flag.textContent=format(w.at)+" · "+w.check;
        flag.onclick=()=>jumpTo(w.at);
        row.append(flag);
      }
    }
    select("history").prepend(row);
  }
  button.onclick = () => {
    setPlaying(false);
    position = now();
    refresh();
    notice.textContent = state.warnings.join("\n");
    panel.hidden = false;
    window.dispatchEvent(new Event("resize"));
    field.focus();
  };
  select("close-notes").onclick = close;
  panel.onkeydown = e => {
    e.stopPropagation();
    if (e.key === "Escape") close();
  };
  const actions = panel.querySelectorAll("[data-action]");
  for (const control of actions) {
    control.onclick = async () => {
      const kind = control.dataset.action;
      if (previous) {notice.textContent="Select Current cut before saving.";return;}
      if (kind === "scene") {
        const player = document.querySelector(".ch-frame.active")?.contentWindow;
        if (!player?.render || player.READY === false) {notice.textContent="Wait for the scene to load.";return;}
      }
      if (kind === "lesson" && !confirm("Use this guidance on future episodes with the same style?")) return;
      if (kind === "approve") {
        if (!ready() || audio.readyState < 2 || !audio.src.includes("/audio/master_mix.wav")) {
          notice.textContent = "Load each chapter and select the lossless master mix first.";
          return;
        }
        if (field.value.trim()) {
          notice.textContent = "Save or clear your draft note first.";
          return;
        }
        if (!confirm("Approve this revision for a full render?")) return;
      }
      actions.forEach(b => b.disabled = true);
      try {
        const response = await fetch("review", {
          method: "POST", headers: {"Content-Type":"application/json"},
          body: JSON.stringify({kind, text: field.value, revision: state.revision,
                                seconds: kind === "approve" ? null : position,
                                mark: ["note","lesson","revise"].includes(kind) ? mark : null})
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error);
        state.events.push(result);
        if (["revise","approve"].includes(kind)) state.approved = kind === "approve";
        if (kind === "scene") currentScene().reviewed = true;
        if (kind === "revise") state.chapters.forEach(c=>c.reviewed=false);
        addEvent(result);
        refresh();
        if (["note","lesson","revise"].includes(kind)) {field.value = "";draw(null);stopMark();}
        notice.textContent = "Saved to project history.";
      } catch (error) {
        notice.textContent = error.message;
      } finally {
        actions.forEach(b => b.disabled = false);
      }
    };
  }
  state.events.forEach(addEvent);
  refresh();
};

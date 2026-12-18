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
    </div><div id="history"></div>`;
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
  function refresh() {
    button.textContent = "Review (" + state.events.length + ")";
    select("cut").textContent = state.style + " · " + state.revision.slice(0, 10) +
      (state.status === "finished" ? " · Finished" : state.approved ? " · Approved" : " · In review");
    panel.querySelector('[data-action="revise"]').hidden = state.status === "finished";
    approve.hidden = state.status !== "active" || state.approved || state.warnings.length > 0;
    select("location").textContent = "Feedback at " + format(position);
  }
  function close() {
    panel.hidden = true;
    window.dispatchEvent(new Event("resize"));
    button.focus();
  }
  function addEvent(event) {
    const row = document.createElement("article");
    if (event.seconds != null) {
      const jump = document.createElement("button");
      jump.textContent = format(event.seconds);
      jump.onclick = () => { setPlaying(false); seekTo(event.seconds); close(); };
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
    message.textContent = event.text;
    row.append(meta, message);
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
                                seconds: kind === "approve" ? null : position})
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error);
        state.events.push(result);
        if (kind !== "note") state.approved = kind === "approve";
        addEvent(result);
        refresh();
        if (kind !== "approve") field.value = "";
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

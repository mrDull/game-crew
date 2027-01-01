"use strict";
// Every page in the side menu. Each one is a function that fills an empty box.

const docView = {};
/** One AI: is it here, is it signed in, and is it the one in charge. */
function aiCard(id) {
  const here = state.setup.engines[id], bad = state.refused?.includes(id), found = bad ? { ok: false, text: "Your sign-in stopped working" } : checked?.engines[id], lead = state.settings.engine === id;
  const says = !here ? "Not on this computer yet" : found ? found.text : "Checking";
  const plan = { claude: "Claude Pro or Max", chatgpt: "Any ChatGPT plan", gemini: "Google AI Pro, Ultra or free" }[id];
  return el("div", { class: "ai" + (lead ? " on" : "") }, el("h3", {}, AI[id]), el("p", { class: "soft" }, plan), el("p", { class: found?.ok ? "up" : bad ? "down" : "" }, says),
    el("div", { class: "row" }, !here ? setUp("install", id, "Install") : found?.ok !== true ? setUp("login", id, "Sign in") : null,
      here && !lead ? button("Put in charge", () => act("/api/settings", { engine: id }), found?.ok ? "main" : "") : null, lead && here ? el("strong", {}, "In charge") : null));
}

let checked = null;   // what the last connection check found
const tab = { review: "new", library: "free", create: "model", ideas: "new", market: "rising", who: "", pack: "", chart: "" };
const PAGES = {};
const ROBUX = 0.0038;

const head = (text, about, ...keys) => el("div", { class: "head" }, el("div", { class: "title" }, el("h1", {}, text), about ? el("p", { class: "soft" }, about) : null), keys.length ? el("div", { class: "row" }, ...keys) : null);
const turn = (group) => (id) => { tab[group] = id; draw(); };
const empty = (who, text, ...keys) => el("div", { class: "empty" }, face(who, "big"), el("div", {}, el("p", {}, text), keys.length ? el("div", { class: "row" }, ...keys) : null));
const act = (path, body) => api(path, body).then(refresh).catch(cheer);

async function docs(page, key, paths) {
  if (!paths.length) return;
  const current = paths.includes(docView[key]) ? docView[key] : paths[0];
  const { text } = await api("/api/doc?path=" + encodeURIComponent(current));
  if (paths.length > 1) page.append(el("div", { class: "pills small" }, ...paths.map((p) =>
    el("button", { "aria-pressed": String(p === current), onclick: () => { docView[key] = p; draw(); } },
      title(p.split("/").pop().replace(".md", ""))))));
  page.append(markdown(text));
}

function jobRow(j) {
  const act = (what) => () => api("/api/job", { id: j.id, do: what }).catch(cheer);
  const key = (label, what, cls = "") => el("button", { class: cls, onclick: act(what) }, label);
  const spy = key("Peek", ""); spy.onclick = () => peekAt(j.id);
  const keys = { "needs you": [key("Yes", "allow", "main"), key("No", "refuse")], working: [spy, key("Stop", "stop")],
    next: [key("Start now", "run"), key("Remove", "remove", "plainer")], idea: [key("Add it", "accept", "main"), key("No thanks", "remove", "plainer")],
    failed: [key("Try again", "run"), spy, key("Remove", "remove", "plainer")], done: [spy, key("Clear", "remove", "plainer")] }[j.status];
  const body = el("div", { class: "what" }, el("strong", {}, j.label.length > 200 ? j.label.slice(0, 200) + "..." : j.label));
  const notes = [];
  if (j.mode === "build") notes.push("Changes your game");
  if (j.every) notes.push(j.every === 24 ? "Every day" : "Every week");
  if (j.status === "next" && j.due * 1000 > Date.now()) notes.push("Next one " + new Date(j.due * 1000).toLocaleString([], { weekday: "short", hour: "numeric" }));
  if (j.status === "done") notes.push("Finished " + clock(j.ended));
  if (notes.length) body.append(el("p", { class: "soft" }, notes.join(". ")));
  if (j.status === "working") { const s = el("div", { class: "doing" }); s.dataset.run = j.id; body.append(s); }
  for (const a of j.asks) body.append(el("h3", {}, plain(a.tool, a.input, a.title)), el("details", {}, el("summary", {}, "Show me exactly"), el("pre", {}, JSON.stringify(a.input, null, 2))));
  if (j.files?.length && j.status !== "working") {
    const pics = j.files.filter((f) => /\.(png|jpe?g|webp)$/i.test(f)), rest = j.files.filter((f) => !pics.includes(f));
    if (pics.length) body.append(album(pics.slice(0, 6), Math.max(pics.length - 6, 0)));
    if (rest.length) body.append(fileKeys(rest.slice(0, 6)));
  }
  if (j.result && j.status === "failed") body.append(el("p", { class: "error" }, j.result));
  else if (j.result === "Paused." && j.status === "next") body.append(el("p", { class: "soft" }, "Paused. It picks up where it stopped."));
  else if (j.result && j.status === "next") body.append(el("p", { class: "soft" }, "That plan ran out for now. This starts again by itself."));
  else if (j.result && j.status !== "working") body.append(el("details", {}, el("summary", {}, "Read what they did"), markdown(j.result)));
  return el("div", { class: "jobrow " + j.status.replace(" ", "-") }, body, el("div", { class: "keys" }, ...keys));
}

function away() {
  const a = state.auto;
  if (a.on) {
    const bar = el("progress", { max: a.budget, value: a.spent });
    return el("div", { class: "away on" }, face("lead", "big"), el("div", {}, el("h2", {}, `The crew is working until ${clock(a.until)}`),
      el("p", {}, a.note || "You can leave. Keep the computer on and this app open."), el("label", { class: "field" }, "Used so far", bar)),
      el("button", { class: "stop", onclick: () => api("/api/auto", { on: false }).catch(cheer) }, "Stop"));
  }
  const hours = draft("away:hours", pick([[1, "1 hour"], [4, "4 hours"], [8, "All night (8 hours)"]], a.hours));
  const much = draft("away:much", pick([[5, "A little"], [20, "A normal amount"], [60, "A lot"]], [5, 20, 60].includes(a.budget) ? a.budget : 20));
  const place = draft("away:place", el("input", { type: "text", value: a.place, placeholder: "Empty means it won't touch any game" }));
  const own = draft("away:own", el("input", { type: "checkbox", checked: a.self_queue }));
  const lanes = draft("away:lanes", pick([[1, "1"], [2, "2"], [3, "3"]], a.lanes));
  const go = el("button", { class: "main", type: "submit" }, "Start working");
  const ready = state.jobs.some((j) => j.status === "next");
  return el("form", { class: "away", onsubmit: (ev) => { ev.preventDefault();
    if (!ready) return toast("Add a job first, so the crew has something to do.");
    go.focus();
    busy(go, "Starting", () => api("/api/auto", { on: true, hours: hours.value, budget: much.value, per_job: Math.max(2, much.value / 4), lanes: lanes.value, place: place.value, self_queue: own.checked })); } },
    face("lead", "big"), el("div", {}, el("h2", {}, "Work while I'm away"), el("p", {}, a.note || "The crew does the jobs below, one after another. They never publish, post or buy anything."),
      el("div", { class: "cols" }, field("For how long?", hours), field("How much of your plan?", much)),
      el("details", {}, el("summary", {}, "More options"), el("div", { class: "cols" }, field("Which game can they change?", place), field("Jobs at the same time", lanes)),
        el("label", { class: "check" }, own, "Let the crew add its own follow-up jobs"))), go);
}


// home -------------------------------------------------------------------------

const STARTS = [
  { who: "trend-scout", name: "Find a game worth making", about: "They check what's growing and pitch you the best few.", go: () => show("ideas") },
  { who: "builder", name: "Build a game", about: "Say yes to an idea, or bring your own. They start from a working game.", go: () => show("games") },
  { who: "modeler", name: "Make something", about: "Models, effects, thumbnails and clips from a sentence or a picture.", go: () => show("create") },
];

const setUp = (tool, engine, label) => button(label, (ev) => busy(ev.target, "Opening", async () => { toast((await api("/api/run", { tool, engine })).output); }));
/** Which AIs could take a job right now, as far as we know. */
const ready = () => Object.keys(AI).filter((id) => state.setup?.engines[id] && checked?.engines[id].ok !== false && !state.refused?.includes(id));
/** What still has to be set up: [who, name, why, button]. */
function toSetUp() {
  const s = state.setup;
  if (!s) return [];
  const need = [];
  if (!ready().length) need.push(["lead", "Connect an AI", "The crew runs on your own Claude, ChatGPT or Gemini plan. One is enough.", button("Connect one", () => show("settings"), "main")]);
  if (!s.blender) need.push(["modeler", "Install Blender", "It makes the 3D models. It's free at blender.org. Get version 5.2 or newer."]);
  if (state.studio === false) need.push(["builder", "Connect Roblox Studio", "Open a game in Studio, go to Assistant Settings, then MCP Servers, and turn on Studio as an MCP server. Only needed to work on a game.", button("Check now", (ev) => busy(ev.target, "Checking", async () => { checked = await api("/api/check", {}); toast(checked.studio.text); await refresh(); }))]);
  if (!s.skills) need.push(["trend-scout", "Get the expert shelf", "384 skills and 4,400 notes from people who do this for a living, plus breakdowns of hit games. Free, about 200 MB from GitHub, each one read first and locked to that version. Without it the crew only has the basics.",
    button("Download", (ev) => busy(ev.target, "Downloading", async () => { toast((await api("/api/run", { tool: "skills" })).output.split("\n").pop()); await refresh(); }), "main")]);
  return need;
}

const waitingOn = () => ({ jobs: state.jobs.filter((j) => j.status === "needs you"), ideas: state.ideas.filter((i) => i.status === "new"), work: state.review.filter((r) => r.status === "new") });

const skipped = new Set();
PAGES.home = (page) => {
  const hour = new Date().getHours(), w = waitingOn();
  const hello = `Good ${hour < 5 ? "night" : hour < 12 ? "morning" : hour < 18 ? "afternoon" : "evening"}${state.settings.name ? ", " + state.settings.name : ""}`;
  const editing = draft("edit", el("input", { type: "checkbox" }));
  page.append(el("section", { class: "hello" }, el("p", { class: "over" }, new Date().toLocaleDateString([], { weekday: "long", month: "long", day: "numeric" })), el("h1", {}, hello), el("p", { id: "mood" })));
  page.append(el("div", { class: "talk" }, state.running ? el("div", { class: "row spread" }, el("p", {}, "The lead is on the last thing you said."), el("div", { class: "row" }, button("Open the chat", () => show("chat")), button("Give them something else", () => newTask(), "plainer")))
    : askBox("home", "Ask the lead anything, or say what you want made", "Go", (text, pics) => send(text || "Look at this.", "", editing.checked ? "build" : "make", pics), el("label", { class: "check" }, editing, "They can change the game I have open in Studio"))));

  const needs = [...[...asks.values()].map(askCard), ...w.jobs.map(jobRow)];
  if (w.ideas.length) needs.push(el("button", { type: "button", class: "line", onclick: () => { tab.ideas = "new"; show("ideas"); } }, face("designer"), el("span", {}, el("strong", {}, `${count(w.ideas.length, "game idea")} to decide on`), w.ideas.slice(0, 3).map((i) => i.name).join(", "))));
  if (w.work.length) needs.push(el("button", { type: "button", class: "line", onclick: () => { tab.review = "new"; show("review"); } }, face(w.work[0].who), el("span", {}, el("strong", {}, `${count(w.work.length, "new thing")} to look at`), w.work.slice(0, 3).map((r) => spaced(r.path.split("/").pop())).join(", ")),
    ...w.work.filter((r) => r.kind !== "clip").slice(0, 3).map((r) => el("img", { src: file(r.path, r.changed), alt: "" }))));
  // One next step at a time. The rest waits its turn.
  const set = toSetUp().filter(([, what]) => !skipped.has(what)), first = set[0];
  if (first) page.append(el("section", { class: "nextup" }, face(first[0]), el("h2", {}, el("small", {}, set.length > 1 ? `Next step, ${set.length} left` : "Last step"), first[1]), el("p", {}, first[2]), el("div", { class: "keys" }, first[3], button("Skip", () => { skipped.add(first[1]); draw(); }, "plainer"))));
  page.append(el("div", { class: "cards" }, ...STARTS.map((s) => el("button", { type: "button", class: "card", onclick: s.go }, face(s.who, "big"), el("strong", {}, s.name), el("span", {}, s.about)))));
  page.append(el("div", { class: "split" },
    el("div", {}, el("section", {}, el("h2", {}, "Needs you", el("span", { class: "n" }, needs.length)), ...(needs.length ? needs : [el("p", { class: "clear" }, icon("check", 16), "All clear")])),
      el("section", { id: "lately", hidden: !feed.length }, el("h2", { class: "over" }, "What's happening"), el("div", { class: "feed", id: "feed" }))),
    el("aside", { class: "panel side", id: "working" }, el("h2", {}, el("span", { class: "dot" }), "Live now"), el("div", { id: "live" }),
      el("div", { class: "floor", id: "floor" }, ...Object.entries(CREW).map(([id, [label]]) => el("button", { type: "button", class: "worker", "data-who": id, "aria-label": label, onclick: () => { const at = crewNow().get(id); at ? peekAt(at.run || "chat", id) : id === "lead" ? show("chat") : newTask({ who: id }); } }, face(id), el("i", {}, label)))),
      el("p", { class: "soft" }, "Click anyone to give them something."))));
};
/** Who's busy and with what. */
const crewNow = () => new Map([...working.values()].map((x) => [x.agent, x]));

/** The parts of Home that change every second. Redrawn without touching the rest. */
function drawLive() {
  if (!$("feed")) return;
  $("lately").hidden = !feed.length;
  $("feed").replaceChildren(...feed.slice(0, 6).map((f) => el("p", {}, face(f.who), el("b", {}, name(f.who)), el("time", {}, ago(f.t)), el("span", {}, f.text))));
  const jobs = state.jobs.filter((j) => j.status === "working"), busy = crewNow();
  const rows = [state.running ? ["chat", "What you asked in the chat", () => peekAt("chat")] : null, ...jobs.map((j) => [j.id, j.label, () => peekAt(j.id)])].filter(Boolean);
  const next = state.jobs.filter((j) => j.status === "next").length;
  if (rows.length && !busy.size) busy.set("lead", {});
  // Only flips what changed, so nobody's hop starts over.
  for (const w of document.querySelectorAll("#floor .worker")) w.classList.toggle("on", busy.has(w.dataset.who));
  $("mood").textContent = rows.length ? `${count(busy.size, "of the crew is", "of the crew are")} on it.${next ? ` ${count(next, "job")} waiting.` : ""}` : "Nobody's working right now. The crew's ready when you are.";
  $("working").classList.toggle("on", Boolean(rows.length));
  $("live").replaceChildren(...rows.map(([run, what, go]) => { const who = crewOn(run); return el("button", { type: "button", class: "line", onclick: go }, ...(who.length ? who.slice(0, 3) : ["lead"]).map((id) => face(id)), el("span", {}, el("strong", {}, what.slice(0, 90)), steps.get(run) || "Getting started"), el("span", { class: "spin" })); }));
}

// jobs -------------------------------------------------------------------------

function newTask(fill = {}) {
  const who = pick([["", "Let the lead pick"], ...Object.entries(CREW).filter(([id]) => id !== "lead").map(([id, [n, does]]) => [id, `${n}: ${does.toLowerCase()}`])], fill.who || "");
  const kind = pick([["make", "Doesn't touch my game"], ["build", "Changes the game I have open"]], "make");
  const every = pick([[0, "Just once"], [24, "Every day"], [168, "Every week"]], 0);
  const ai = pick([["", `${AI[state.settings.engine]} (in charge)`], ...ready().filter((id) => id !== state.settings.engine).map((id) => [id, AI[id]])], "");
  let later = false;
  const form = askBox("task", "What should they do?", "Start now", async (text, pics) => {
    const words = (who.value ? `Give this to ${who.value}: ` : "") + (text || "Look at the attached pictures and do what they show.");
    await api("/api/job", { do: "add", text: aboutGame(words), label: text || "The pictures you sent", mode: kind.value, every: Number(every.value), who: who.value, engine: ai.value, shots: pics, now: !later });
    box.close();
    toast(later ? "Saved. It runs when you press Start working on Jobs." : "They're on it.");
  }, el("div", { class: "cols" }, field("Who?", who), field("Kind", kind), field("Which AI?", ai), field("How often?", every)));
  const box = dialog("start", el("h2", {}, "New task"), form, el("div", { class: "row" }, button("Save for later", () => { later = true; form.requestSubmit(); later = false; }), button("Cancel", () => box.close(), "plainer")));
  box.querySelector("textarea").focus();
}

PAGES.jobs = (page) => {
  page.append(head("Jobs", "Everything they're doing and what's waiting."), away());
  for (const [heading, status] of [["Needs your OK", "needs you"], ["Working on it", "working"], ["The crew wants to do these", "idea"], ["Waiting", "next"]]) {
    const jobs = state.jobs.filter((j) => j.status === status);
    if (jobs.length) page.append(el("section", {}, el("h2", {}, heading), ...jobs.map(jobRow)));
  }
  const past = state.jobs.filter((j) => ["done", "failed"].includes(j.status)).reverse();
  if (past.length) page.append(el("section", {}, el("h2", {}, "Finished"), ...past.map(jobRow)));
  if (!state.jobs.length) page.append(empty("lead", "No jobs yet. Add a few, press Start working, and go do something else.", button("New task", () => newTask(), "main")));
};

// review -----------------------------------------------------------------------

const KINDS = { model: "Models", surface: "Surfaces", effect: "Effects", thumbnail: "Thumbnails", clip: "Clips", map: "Maps", menu: "Menus", writing: "Writing" };
const VERDICT = { new: "To review", changes: "Being changed", approved: "Approved", rejected: "Rejected" };

const picture = (r) => r.kind === "clip" ? el("video", { src: file(r.path, r.changed), preload: "metadata", muted: true }) : el("img", { src: file(r.path, r.changed), alt: "", loading: "lazy" });
function workCard(r) {
  const judge = (status) => () => act("/api/review", { paths: [r.path], status });
  return el("figure", { class: "work " + r.status }, el("button", { type: "button", class: "see", "aria-label": `Open ${spaced(r.path.split("/").pop())}`, onclick: () => openWork(r.path) }, picture(r)),
    el("figcaption", {}, el("strong", {}, spaced(r.path.split("/").pop())), el("span", { class: "soft" }, `${name(r.who)}, ${ago(r.changed)}`),
      r.score != null ? el("p", { class: "mark " + (r.score >= 8.5 ? "ok" : "low"), title: r.why }, el("b", {}, r.score.toFixed(1)), r.score >= 8.5 ? " from the critic" : " from the critic, " + (r.why || "needs work")) : null,
      r.note && r.status !== "approved" ? el("p", { class: "note" }, r.note) : null,
      r.status === "new" ? el("div", { class: "row" }, button("Yes", judge("approved"), "main"), button("Change", () => openWork(r.path, true)), button("No", judge("rejected"))) : el("p", { class: "tag " + r.status }, VERDICT[r.status])));
}

/** One finished thing, big, with room to say what's wrong with it. */
function openWork(path, change = false) {
  const r = state.review.find((x) => x.path === path);
  if (!r) return zoom(file(path), spaced(path.split("/").pop()));
  const line = state.review.filter((x) => x.status === r.status && x.kind === r.kind), at = line.indexOf(r);
  const pics = pictureBox("work:" + path);
  const note = draft("work:" + path, el("textarea", { rows: 2, maxLength: 600, placeholder: "Make the handle thicker and the red brighter", "aria-label": "What should change?" }));
  const view = el("div", { class: "stage" }, r.kind === "clip" ? el("video", { src: file(path, r.changed), controls: true }) : el("img", { src: file(path, r.changed), alt: spaced(path.split("/").pop()) }));
  let pen = null;
  const go = (to) => { box.close(); openWork(to.path); };
  const judge = async (status, body = {}) => {
    try { await api("/api/review", { paths: [path], status, ...body }); forget("work:" + path); pics.clear(); box.close(); if (status !== "changes" && line[at + 1] && r.status === "new") openWork(line[at + 1].path); else if (status === "changes") toast(`${name(r.who)} is on it. The new version comes back here.`); } catch (err) { cheer(err); }
  };
  const mark = r.kind === "clip" ? null : button("Draw on it", () => { pen = markUp(view, file(path, r.changed)); mark.replaceWith(button("Start the drawing over", () => pen.clear())); });
  const box = dialog("big", el("div", { class: "row spread" }, el("div", {}, el("h2", {}, spaced(path.split("/").pop())), el("p", { class: "soft" }, `${name(r.who)}, ${ago(r.changed)}. ${VERDICT[r.status]}.`)),
      el("div", { class: "row" }, at > 0 ? button("Back", () => go(line[at - 1])) : null, line[at + 1] ? button("Next", () => go(line[at + 1])) : null, button("Close", () => box.close(), "plainer"))),
    view, r.old.length ? el("details", {}, el("summary", {}, count(r.old.length, "older version")), el("div", { class: "album" }, ...r.old.map((o) => el("button", { type: "button", class: "photo", "aria-label": "See the older version", onclick: () => zoom("/api/old?id=" + o, "Older version") }, el("img", { src: "/api/old?id=" + o, alt: "" }))))) : null,
    field("What should change?", note), pics.strip, el("div", { class: "row" }, button("Looks good", () => judge("approved"), "main"),
      button("Send it back", async (ev) => busy(ev.target, "Sending", async () => { const shots = [...pics.list]; if (pen?.used()) shots.unshift(await pen.save()); await judge("changes", { note: note.value, shots: shots.slice(0, 6) }); })),
      button("Don't use it", () => judge("rejected", { note: note.value })), mark, pics.open, pics.input));
  if (change) note.focus();
}

/** Lets you draw in red on a picture. What you drew goes to the crew with your note. */
function markUp(stage, src) {
  const img = stage.querySelector("img"), board = el("canvas", { width: img.naturalWidth || 800, height: img.naturalHeight || 800, "aria-label": "Draw on the picture" });
  const pen = board.getContext("2d"), clean = () => { pen.drawImage(img, 0, 0, board.width, board.height); used = false; };
  let used = false, last = null;
  clean();
  const at = (ev) => { const b = board.getBoundingClientRect(); return [(ev.clientX - b.left) * board.width / b.width, (ev.clientY - b.top) * board.height / b.height]; };
  board.addEventListener("pointerdown", (ev) => { board.setPointerCapture(ev.pointerId); last = at(ev); });
  board.addEventListener("pointermove", (ev) => { if (!last) return; const to = at(ev); Object.assign(pen, { strokeStyle: "#ff2d2d", lineWidth: Math.max(board.width / 90, 4), lineCap: "round" });
    pen.beginPath(); pen.moveTo(...last); pen.lineTo(...to); pen.stroke(); last = to; used = true; });
  for (const kind of ["pointerup", "pointercancel"]) board.addEventListener(kind, () => { last = null; });
  img.replaceWith(board);
  return { clear: clean, used: () => used, save: () => new Promise((ok, no) => board.toBlob((b) => keepPicture(b).then(ok, no), "image/png")) };
}

PAGES.review = (page) => {
  const all = state.review, n = (s) => all.filter((r) => r.status === s).length;
  const people = [...new Set(all.map((r) => r.who))];
  if (tab.who && !people.includes(tab.who)) tab.who = "";
  const shown = all.filter((r) => (tab.review === "all" || r.status === tab.review) && (!tab.who || r.who === tab.who));
  page.append(head("Review", "Look at what they made. What you say here shapes what they make next."),
    pills([...Object.entries(VERDICT).map(([id, label]) => [id, label, n(id)]), ["all", "Everything"]], tab.review, turn("review")));
  if (people.length > 1) page.append(pills([["", "Everyone"], ...people.map((id) => [id, name(id)])], tab.who, turn("who"), "small"));
  if (!shown.length) return page.append(empty("critic", tab.review === "new" ? "You're all caught up." : "Nothing here.", button("Make something", () => show("create"))));
  const many = (status, words) => () => { if (confirm(words)) act("/api/review", { paths: shown.map((r) => r.path), status }); };
  if (tab.review === "new" && shown.length > 1) page.append(el("div", { class: "row" }, button(`Yes to all ${shown.length}`, many("approved", `Approve all ${shown.length}?`)), button("No to all", many("rejected", `Reject all ${shown.length}? The files stay on your PC.`), "plainer")));
  page.append(el("div", { class: "shelf" }, ...shown.slice(0, 120).map(workCard)));
};

// ideas ------------------------------------------------------------------------

const SCORES = { fun: "Fun", fresh: "Fresh", back: "Come back", money: "Earns", build: "Easy to build" };
const LOOKS = [["Chunky studs", "Bricks, bold colors, classic Roblox"], ["Cute and rounded", "Soft shapes, bright, a bit silly"], ["Realistic", "Real materials and moody light"], ["Low poly", "Big flat shapes, calm colors"], ["Painted fantasy", "Hand-painted stone, wood and magic"], ["Anime", "Clean shapes, huge sky, strong colors"], ["Voxel", "Everything from little cubes"], ["Cozy pastel", "Soft, warm and calm"], ["Old Roblox", "Classic bricks and studs"]];
// What the crew is told, what you see, and what it means.
const GENRES = [["Simulator", "Simulator", "Collect, upgrade, repeat. Numbers keep going up"], ["Tycoon", "Tycoon", "Build a business and earn cash"], ["Horror", "Horror", "Scary. Hide, run, escape"], ["Roleplay", "Roleplay", "Pretend to be someone: a cop, a parent, a student"],
  ["Party", "Party", "Short, silly rounds with a big group"], ["Obby", "Obby", "Jump through an obstacle course"], ["Survival", "Survival", "Stay alive as it gets harder"], ["Fighting", "Fighting", "Beat other players or monsters up close"],
  ["Racing", "Racing", "Cars, bikes, or getting there first"], ["Puzzle", "Puzzle", "Figure things out to move on"], ["Co-op", "Team up", "Friends work together to win"], ["Shooter", "Shooter", "Guns and aiming"]];
const MUST = [["like games that already earn well", "Proven to make money", "Similar games are earning Robux right now"], ["quick to build", "Fast to make", "Small enough to finish soon"], ["better with friends", "More fun with friends", "Gives people a reason to invite others"],
  ["great on phones", "Easy to play on a phone", "Big buttons, simple controls"], ["something that hasn't been done to death", "Something new", "Not a copy of what everyone's already playing"], ["funny to watch in short clips", "Good for TikTok", "Has funny moments people want to record"]];

const meters = (p) => el("dl", { class: "meters" }, ...Object.entries(SCORES).filter(([k]) => p.scores[k] != null).map(([k, label]) => el("div", {}, el("dt", {}, label), el("dd", {}, el("meter", { min: 0, max: 10, value: p.scores[k], "aria-label": label }), ` ${p.scores[k]}`))));
const IDEA = { approved: "You said yes", building: "Being built", declined: "You passed", scratched: "You scratched it", changes: "Being reworked", mine: "Your idea" };

function ideaCard(p) {
  const now = state.ideas.find((i) => i.id === p.id) || { status: "new", ...p };
  return el("article", { class: "idea" + (p.best ? " best" : "") }, p.best ? el("p", { class: "flag" }, "The crew's pick") : null, el("h3", {}, p.name), p.genre ? el("p", { class: "soft" }, p.genre) : null, el("p", { class: "hook" }, p.hook),
    meters(p), IDEA[now.status] ? el("p", { class: "tag " + now.status }, IDEA[now.status]) : null, button(now.status === "new" ? "Read it and decide" : "Open", () => openIdea(now), p.best && now.status === "new" ? "main" : ""));
}

function openIdea(p) {
  const says = (label, text) => text ? el("section", {}, el("h3", {}, label), el("p", {}, text)) : null;
  let look = p.look || "";
  const own = el("input", { type: "text", maxLength: 200, value: LOOKS.some(([l]) => l === look) ? "" : look, placeholder: "Or describe your own look", "aria-label": "Your own look" });
  const looks = el("div", { class: "looks", role: "group" }, ...LOOKS.map(([l, about]) => el("button", { type: "button", "aria-pressed": String(l === look), onclick: (ev) => {
    look = l; own.value = ""; for (const b of looks.children) b.setAttribute("aria-pressed", String(b === ev.currentTarget)); } }, el("strong", {}, l), el("span", {}, about))));
  own.addEventListener("input", () => { look = own.value; for (const b of looks.children) b.setAttribute("aria-pressed", "false"); });
  const edits = Object.fromEntries([["name", "Name", 60], ["hook", "In one line", 160], ["play", "What you do", 320]].map(([k, l, most]) => [k, [l, el(k === "play" ? "textarea" : "input", { maxLength: most, value: p[k] })]]));
  const note = draft("idea:" + p.id, el("textarea", { rows: 2, maxLength: 600, placeholder: "Keep the train, but make it 2 teams racing", "aria-label": "Anything to add or change?" }));
  const decide = (what, extra = {}) => async (ev) => busy(ev.target, "Saving", async () => {
    await api("/api/idea", { do: what, id: p.id, look, note: note.value, ...(what === "approved" ? Object.fromEntries(Object.entries(edits).map(([k, [, i]]) => [k, i.value])) : {}), ...extra });
    forget("idea:" + p.id); box.close();
    if (extra.build) show("chat"); else if (what === "changes") toast("They're reworking it. The new version shows up under Ideas."); else if (what === "approved") { tab.ideas = "approved"; show("ideas"); }
  });
  const box = dialog("big idea-page", el("div", { class: "row spread" }, el("div", {}, p.best ? el("p", { class: "flag" }, "The crew's pick") : null, el("h2", {}, p.name), p.genre ? el("p", { class: "soft" }, p.genre) : null), button("Close", () => box.close(), "plainer")),
    el("p", { class: "hook" }, p.hook), meters(p),
    el("div", { class: "facts" }, says("What you do", p.play), says("The first minute", p.minute), says("After 10 to 15 minutes", p.goal), says("Why it's different", p.different), says("How it earns", p.earns), says("The moment people record", p.clip), says("The icon", p.icon), says("Why now", p.proof), says("What's hard about it", p.building), says("What could go wrong", p.risk)),
    p.systems?.length ? el("section", {}, el("h3", {}, "What has to be built"), el("p", {}, p.systems.join(", "))) : null,
    p.rivals?.length ? el("section", {}, el("h3", {}, "Games like it"), el("ul", {}, ...p.rivals.map((r) => el("li", {}, el("strong", {}, r.name), r.note ? ": " + r.note : "")))) : null,
    el("section", {}, el("h3", {}, "Pick the look"), looks, own),
    el("details", {}, el("summary", {}, "Change the words first"), el("div", { class: "edits" }, ...Object.values(edits).map(([l, i]) => field(l, i)))),
    field("Anything to add or change?", note),
    el("div", { class: "row" }, button("Yes, build it now", decide("approved", { build: true }), "main"), button("Yes, save it for later", decide("approved")), button("Rework it", decide("changes")), ["approved", "building"].includes(p.status) ? button("Scratch it", () => { box.close(); scratchIt(p.name); }, "plainer") : p.status === "scratched" ? null : button("No thanks", decide("declined"), "plainer")),
    el("p", { class: "soft" }, "To build now, open base/BaseGame.rbxlx in Roblox Studio first. They turn a copy of it into this game."));
}

/** Done with an idea or a game. Asking why is what makes the next ideas better. */
function scratchIt(name) {
  const why = el("textarea", { rows: 2, maxLength: 600, placeholder: "It's the same as every other tycoon" });
  const go = button("Scratch it", () => busy(go, "Saving", async () => { await api("/api/idea", { do: "scratch", name, note: why.value }); box.close(); await refresh(); toast("Scratched. They won't pitch it again."); }), "main");
  const box = dialog("start", el("h2", {}, `Scratch ${name}?`), el("p", { class: "soft" }, "It leaves your games and nobody brings it up again. The files stay in the games folder."), field("What was wrong with it? (you can skip this)", why), el("div", { class: "row" }, go, button("Keep it", () => box.close(), "plainer")));
}

function compare(list) {
  const row = (label, get) => list.some(get) ? el("tr", {}, el("th", {}, label), ...list.map((p) => el("td", {}, get(p) || "-"))) : null;
  const box = dialog("big wide", el("div", { class: "row spread" }, el("h2", {}, "Side by side"), button("Close", () => box.close(), "plainer")), el("div", { class: "scroll" }, el("table", { class: "compare" }, el("thead", {}, el("tr", {}, el("td", {}), ...list.map((p) => el("th", {}, p.name)))),
    el("tbody", {}, ...[row("In one line", (p) => p.hook), ...Object.entries(SCORES).map(([k, l]) => row(l, (p) => p.scores[k] != null ? `${p.scores[k]} out of 10` : "")), row("The first minute", (p) => p.minute), row("Why it's different", (p) => p.different), row("How it earns", (p) => p.earns), row("What could go wrong", (p) => p.risk),
      el("tr", {}, el("td", {}), ...list.map((p) => el("td", {}, button("Open", () => { box.close(); openIdea(p); }))))].filter(Boolean)))));
}

function ownIdea(fill = "") {
  const name = el("input", { type: "text", maxLength: 60, required: true }), hook = el("input", { type: "text", maxLength: 160, required: true, value: fill, placeholder: "You are the furniture, and the new owners can't find out" }), play = el("textarea", { rows: 3, maxLength: 320 });
  const keep = async (score) => { if (!name.value.trim() || !hook.value.trim()) return toast("Give it a name and one line about it.");
    try { await api("/api/idea", { do: "own", name: name.value, hook: hook.value, play: play.value });
      if (score) await startJob(`/ideas Score this idea of the owner's: ${name.value}. ${hook.value}. ${play.value}`, `Score my idea: ${name.value}`, "critic");
      box.close(); tab.ideas = score ? "new" : "mine"; show("ideas"); toast(score ? "The critic is on it. The full page shows up here when it's done." : "Saved."); } catch (err) { cheer(err); } };
  const box = dialog("start", el("h2", {}, "Your own idea"), field("Name", name), field("In one line", hook), field("What do you do in it? (you can skip this)", play), el("div", { class: "row" }, button("Score it", () => keep(true), "main"), button("Just save it", () => keep(false)), button("Cancel", () => box.close(), "plainer")));
}

// Things you can turn on and off: [what the crew is told, what you see, what it means].
const chips = (key, items, most = 99) => { const on = drafts[key] ??= []; return el("div", { class: "choices" }, ...items.map(([value, label, means]) =>
  el("button", { type: "button", "aria-pressed": String(on.includes(value)), onclick: (ev) => {
    if (on.includes(value)) on.splice(on.indexOf(value), 1); else if (on.length < most) on.push(value); else return toast(`You can pick ${most}. Turn one off first.`);
    ev.currentTarget.setAttribute("aria-pressed", String(on.includes(value))); } }, el("strong", {}, label), el("small", {}, means)))); };
const choose = (title, hint, body) => el("div", { class: "choose", role: "group", "aria-label": title }, el("h3", {}, title), el("p", { class: "soft" }, hint), body);

PAGES.ideas = (page) => {
  const by = (...s) => state.ideas.filter((i) => s.includes(i.status));
  const sets = { new: by("new"), changes: by("changes"), approved: by("approved", "building"), mine: by("mine"), old: by("declined", "scratched") };
  page.append(head("Ideas", "They come up with a lot of ideas, throw out the weak ones and the repeats, and show you the best. You pick.", button("I have an idea", () => ownIdea())));
  const looking = state.jobs.some((j) => ["working", "next"].includes(j.status) && j.text.startsWith("/ideas"));
  const like = draft("like", el("input", { type: "text", maxLength: 200, placeholder: "Up to five games, any ones" }));
  const more = draft("more", el("input", { type: "text", maxLength: 300, placeholder: "2 to 4 players, nothing scary" }));
  const find = button(looking ? "They're looking now" : "Find my next game", () => busy(find, "Starting", async () => {
    const parts = [drafts.genres.length ? "Genres: " + drafts.genres.join(", ") : "", drafts.must.length ? "Every idea must be: " + drafts.must.join("; ") : "", like.value ? "The owner likes these games: " + like.value : "", more.value].filter(Boolean);
    await startJob("/ideas " + parts.join(". "), "Find my next game" + (parts.length ? ": " + parts.join(". ") : ""), "trend-scout");
    drafts.finding = false; toast("They're on it. Ideas show up here when the critic is done with them."); }), "main");
  find.disabled = looking;
  page.append(el("details", { class: "panel find", open: drafts.finding ??= !state.ideas.length }, el("summary", { onclick: (ev) => { drafts.finding = !ev.currentTarget.parentElement.open; } }, "Get new ideas"), el("p", { class: "soft" }, "All of this is optional. Leave it empty and they'll surprise you."),
    choose("What type of game?", "Pick up to 4, or none.", chips("genres", GENRES, 4)), choose("What matters most to you?", "Every idea they pitch will fit all the ones you pick.", chips("must", MUST)),
    el("div", { class: "cols" }, field("Games you already like", like), field("Anything else they should know?", more)), find));
  page.append(pills([["new", "Needs you", sets.new.length], ["changes", "Being reworked", sets.changes.length], ["approved", "You said yes", sets.approved.length], ["mine", "Your ideas", sets.mine.length], ["old", "You passed"]], tab.ideas, turn("ideas")));
  const list = sets[tab.ideas];
  if (!list.length) return page.append(empty("designer", tab.ideas === "new" ? (looking ? "They're checking the charts and arguing about ideas." : "No ideas waiting. Ask for some above.") : "Nothing here yet."));
  if (list.length > 1) page.append(el("div", { class: "row" }, button("Compare side by side", () => compare(list.slice(0, 5)))));
  page.append(el("div", { class: "ideas" }, ...list.map(ideaCard)));
};

// create -----------------------------------------------------------------------

const MAKE = {
  model: { name: "Models", who: "modeler", hint: "A chunky milkshake machine with a big red lever", say: "They build it in Blender and send back pictures. One sentence is enough.",
    text: (v, look, game) => `Make this for the owner: ${v}\n\nLook: ${look}. Have modeler build it with \`playbook/blender.md\`, check it with \`blender/inspect_model.py\`, and save the FBX with a check picture named the same plus _check.png in \`${game ? `games/${game}/models` : "library/made"}/\`. If it's several things, use one palette and up to three modelers at once. Have critic look at the pictures before you stop, and redo anything that looks plain or doesn't match.` },
  effect: { name: "Effects", who: "vfx-artist", hint: "A gold burst when you open a rare crate", say: "Bursts, trails, smoke and magic, as particle settings with a picture of each step.",
    text: (v, look, game) => `Make this effect: ${v}\n\nLook: ${look}. Have vfx-artist design it. Render the flipbook with \`blender/rbx.py\` and save it, a preview picture and a ready to use Luau module with the particle settings in \`${game ? `games/${game}/effects` : "library/effects"}/\`. Don't change any open game.` },
  thumbnail: { name: "Thumbnails", who: "thumbnail-artist", hint: "The moment the tower falls, seen from below", say: "Three different takes, 1920 by 1080, so you can pick the one people would click.",
    text: (v, look, game) => `Make game thumbnails: ${v}\n\nLook: ${look}. Have thumbnail-artist follow its rules and save the best three in \`${game ? `games/${game}/thumbnails` : "library/thumbnails"}/\`.` },
  icon: { name: "Icons", who: "thumbnail-artist", hint: "The milkshake with a scared face", say: "A square icon that still reads when it's tiny.",
    text: (v, look, game) => `Make a game icon: ${v}\n\nLook: ${look}. Have thumbnail-artist make three different square icons at 1024x1024, look at each at 60 pixels wide, and save them in \`${game ? `games/${game}/icons` : "library/icons"}/\`.` },
  clip: { name: "Clips", who: "marketer" },
};

function clipMaker(page) {
  if (!state.setup?.ffmpeg) return page.append(empty("marketer", "Clips need a free program called ffmpeg. Open Terminal and run: " + (state.setup?.os === "mac" ? "brew install ffmpeg" : "winget install Gyan.FFmpeg") + ". Then start this app again."));
  if (!state.clips.in.length) return page.append(empty("marketer", "Turns gameplay into clips for TikTok, Shorts and Reels. Put a recording in the kit's clips/in folder and it shows up here."));
  const from = draft("clip:in", pick(state.clips.in.map((p) => [p, p.split("/").pop()])));
  const style = draft("clip:style", pick([["blur", "Blurred sides"], ["full", "Fills the screen"], ["split", "Whole view on top, close-up below"], ["caption", "Words at the bottom"], ["count", "Bar that fills up"]], "blur"));
  const hook = draft("clip:hook", el("input", { type: "text", maxLength: 54, placeholder: "he had ONE job" }));
  const start = draft("clip:start", el("input", { type: "number", min: 0, step: 0.5, value: 0 }));
  const length = draft("clip:length", el("input", { type: "number", min: 1, max: 60, value: 15 }));
  const go = el("button", { class: "main", type: "submit" }, "Make clip");
  page.append(el("form", { class: "panel", onsubmit: (ev) => { ev.preventDefault(); go.focus(); busy(go, "Making it", async () => {
    await api("/api/run", { tool: "clip", path: from.value, hook: hook.value, start: start.value, length: length.value, style: style.value }); go.blur(); await refresh(); }); } },
    el("div", { class: "cols" }, field("Recording", from), field("Style", style)), field("Words on screen", hook), el("div", { class: "cols" }, field("Start at (seconds)", start), field("How long (seconds)", length)), el("div", { class: "row" }, go,
      button("Come up with hooks for me", () => startJob("Have marketer watch what this game is about from its files and write 12 short clip hooks, each with the moment to record for it. Save them to `reports/hooks.md`.", "Write clip hooks", "marketer").then(() => toast("They're on it. The list lands in Reports.")).catch(cheer)))));
}

function packToSell() {
  const what = el("input", { type: "text", maxLength: 200, placeholder: "Diner, medieval village, space station" });
  const box = dialog("start", el("h2", {}, "Make a pack to sell"), field("What kind of stuff? Leave it empty and they'll pick something people want.", what),
    el("div", { class: "row" }, button("Start", () => startJob("/pack " + what.value, "Make a pack to sell" + (what.value ? ": " + what.value : ""), "modeler").then(() => { box.close(); toast("They're on it. Follow along under Jobs."); }).catch(cheer), "main"), button("Cancel", () => box.close(), "plainer")));
  what.focus();
}

PAGES.create = (page) => {
  const m = MAKE[tab.create];
  page.append(head("Create", "Say what you want or show them a picture."), pills(Object.entries(MAKE).map(([id, x]) => [id, x.name]), tab.create, turn("create")));
  if (tab.create === "clip") clipMaker(page);
  else {
    const look = draft("look", pick([...LOOKS.map(([l]) => [l, l]), ["Match the game's style.md", "Same as my game"], ["Copy the look of the attached picture, without copying any brand or character in it", "Like my picture"]], LOOKS[1][0]));
    const game = draft("into", pick([["", "My library"], ...state.games.map((g) => [g.name, title(g.name)])], state.settings.game));
    page.append(askBox("make:" + tab.create, m.hint, "Make it", async (text, pics) => { await startJob(m.text(text || "What the attached picture shows.", look.value, game.value), `${m.name}: ${text || "from your picture"}`, m.who, pics); toast("They're on it. It shows up below and in Review."); },
      el("div", { class: "cols" }, field("Look", look), field("Save it to", game))), el("p", { class: "soft" }, m.say));
    if (tab.create === "model") page.append(el("div", { class: "row" }, button("Make a whole pack to sell", packToSell), button("Use free ones instead", () => { tab.library = "free"; show("library"); })));
  }
  const going = state.jobs.filter((j) => j.status === "working" && j.who === m.who);
  if (going.length) page.append(el("section", {}, el("h2", {}, "Being made"), ...going.map(jobRow)));
  const mine = state.review.filter((r) => r.kind === (tab.create === "icon" ? "thumbnail" : tab.create) && r.status !== "rejected" && (tab.create !== "icon" || /icon/i.test(r.path)) && (tab.create !== "thumbnail" || !/icons\//i.test(r.path)));
  if (mine.length) page.append(el("section", {}, el("h2", {}, "Made so far"), el("div", { class: "shelf" }, ...mine.slice(0, 60).map(workCard))));
};

// library ----------------------------------------------------------------------

let freeList = null;
let shownFree = 96;
const inGame = (path, label, size) => button("Put in my game", () => { if (confirm(`Put ${label} in the game that's open in Roblox Studio?\n\nThey'll ask you before uploading it.`))
  send(`Put \`${path}\` in the game that's open in Studio. Upload it with tools/upload_model.py if it isn't on Roblox yet, insert it near where the owner is looking, anchor it, ${size ? `make it ${size[0]} by ${size[1]} studs and ${size[2]} tall` : "check its size next to a character"} and take a screenshot.`, `Put ${label} in my game`, "build").catch(cheer); });

/** A search box over one of the big free lists. Shows what comes back as you type. */
function shelfSearch(page, key, kinds, hint, tries, draw) {
  tab[key] = kinds.some(([id]) => id === tab[key]) ? tab[key] : kinds[0][0];
  const box = draft("shelf:" + tab[key], el("input", { type: "search", placeholder: hint, "aria-label": "Search", maxLength: 100 })), out = el("div"), under = el("p", { class: "soft", role: "status" });
  let turnNow = 0, wait;
  const go = async () => {
    const mine = ++turnNow, words = box.value.trim(), kind = tab[key];
    if (!words && !tries[kind].open) return out.replaceChildren(el("div", { class: "row" }, ...tries[kind].map((w) => button(w, () => { box.value = drafts["shelf:" + kind] = w; go(); })))), under.textContent = "";
    under.textContent = "Looking";
    try {
      const found = await draw.get(kind, words);
      if (mine !== turnNow) return;
      out.replaceChildren(draw.show(kind, found));
      under.textContent = found.length ? "" : "Nothing like that. Try one plain word.";
    } catch (err) { if (mine === turnNow) under.textContent = err.message; }
  };
  box.addEventListener("input", () => { clearTimeout(wait); wait = setTimeout(go, 250); });
  page.append(...(kinds.length > 1 ? [pills(kinds, tab[key], turn(key), "small")] : []), box, out, under);
  go();
}

const sprite = (sheet, row, col) => { const pic = el("span", { class: "sprite" }), img = new Image();
  img.onload = () => { const rows = Math.round(img.naturalHeight / (img.naturalWidth / 10)); Object.assign(pic.style, { backgroundImage: `url("/free/${sheet}")`, backgroundSize: `1000% ${rows * 100}%`, backgroundPosition: `${(col - 1) / 9 * 100}% ${rows > 1 ? (row - 1) / (rows - 1) * 100 : 0}%` }); };
  img.src = `/free/${sheet}`; return pic; };
const keepStock = (id, label) => { const b = button("Add", () => busy(b, "Adding", async () => { await api("/api/run", { tool: "stock", want: id }); toast(`${label} is in your library folder.`); b.replaceWith(el("span", { class: "soft" }, "Added")); })); return b; };
const player = new Audio();
let playing = null;
function playButton(a) {
  const b = button("Play", () => {
    if (playing === b && !player.paused) { player.pause(); b.textContent = "Play"; playing = null; return; }
    if (playing) playing.textContent = "Play";
    playing = b; b.textContent = "Loading";
    player.src = `/api/listen?id=${encodeURIComponent(a.id)}`; player.volume = .6;
    player.onplaying = () => { if (playing === b) b.textContent = "Stop"; };
    player.onended = () => { b.textContent = "Play"; };
    player.play().catch(() => { if (playing === b) { b.textContent = "Play"; toast("That one wouldn't play."); } });
  });
  return b;
}

function stockShelf(page, which) {
  const get = (kind, words) => api(`/api/stock?kind=${kind}&q=${encodeURIComponent(words)}`);
  if (which === "surface") {
    shelfSearch(page, "surfaceKind", [["surface", "Surfaces"], ["effect", "Effect pictures"]], "Dark red brick, old wood floor, mossy stone", { surface: ["red brick", "old wood floor", "mossy stone", "white tiles", "rusty metal", "asphalt", "grass", "fabric", "marble", "snow"], effect: ["smoke", "spark", "star", "magic", "slash", "flare", "light"] },
      { get, show: (kind, found) => el("div", { class: kind === "surface" ? "tiles" : "sounds" }, ...found.map((a) => kind === "surface"
        ? el("div", { class: "tile" }, sprite(a.sheet, a.row, a.col), el("strong", {}, spaced(a.name)), keepStock(a.id, spaced(a.name)))
        : el("div", { class: "sound" }, el("div", {}, el("strong", {}, a.name), el("small", {}, a.about)), keepStock(a.id, a.name)))) });
    return page.append(el("p", { class: "soft" }, "Photo-real materials from Poly Haven and ambientCG, with bumps and shine. Free for any use. They're what the realistic and painted styles are made of."));
  }
  shelfSearch(page, "soundKind", [["sound", "Sounds"], ["music", "Music"]], "Coin, door creak, zombie, shop music", { sound: ["coin", "button press", "purchase", "level up", "door", "footstep", "explosion", "sword", "zombie", "rain", "whoosh", "error"], music: ["calm loop", "happy shop", "boss fight", "scary ambient", "town", "menu", "lofi"] },
    { get, show: (kind, found) => el("div", { class: "sounds" }, ...found.map((a) => el("div", { class: "sound" }, el("div", {}, el("strong", {}, a.name), el("small", {}, `${a.about}${a.by ? " by " + a.by : ""}, ${a.kb > 1000 ? (a.kb / 1024).toFixed(1) + " MB" : a.kb + " KB"}`)), playButton(a), keepStock(a.id, a.name)))) });
  page.append(el("p", { class: "soft" }, "The people who uploaded these gave them away for any use. Nobody can check thousands of songs, so skip one if it sounds like a song you know."));
}

function refShelf(page) {
  const many = (n) => n >= 1e9 ? (n / 1e9).toFixed(1) + "B" : n >= 1e6 ? (n / 1e6).toFixed(1) + "M" : n >= 1e3 ? (n / 1e3).toFixed(1) + "K" : String(n || 0);
  const look = (a, n = 0) => `/api/ref?id=${encodeURIComponent(a.id)}&n=${n}`;
  const open = Object.assign([], { open: true });
  shelfSearch(page, "refKind", [["game", "Games"], ["menu", "Menus"], ["icon", "Icons"], ["thumbnail", "Thumbnails"], ["post", "Posts by creators"]], "Tycoon, pet shop, horror, rewards", { game: open, menu: open, icon: open, thumbnail: open, post: open },
    { get: (kind, words) => api(`/api/stock?kind=${kind}&q=${encodeURIComponent(words)}`), show: (kind, found) => el("div", { class: kind === "post" ? "sounds" : "shelf" }, ...found.map((a) => kind === "post"
      ? el("div", { class: "sound" }, el("div", {}, el("strong", {}, a.name), el("small", {}, `@${a.by}, ${a.about}`)), el("a", { href: a.url, target: "_blank", rel: "noreferrer" }, "Watch"))
      : el("figure", {}, el("button", { type: "button", class: "see", "aria-label": `See ${a.name} bigger`, onclick: () => zoom(look(a, kind === "game" ? 1 : 0), a.name) }, el("img", { src: look(a, kind === "game" ? 1 : 0), alt: "", loading: "lazy" })),
        el("figcaption", {}, el("strong", {}, a.name), kind === "game" ? el("small", {}, `${a.genre}. ${many(a.visits)} visits`) : null, kind === "game" && a.note ? el("p", { class: "soft" }, a.note) : null)))) });
  page.append(el("p", { class: "soft" }, "Your crew looks at these before they design anything. They belong to the games and people who made them, so they're for learning from, not for using. Collected by isaiahagi/roblox-ai, numbers from December 5."));
}

PAGES.library = async (page) => {
  freeList ??= await api("/api/free");
  const total = freeList.reduce((n, p) => n + p.models.length, 0), have = new Set(state.free);
  page.append(head("Library", "Every model you can use."), pills([["free", "Models", total], ["surface", "Surfaces", 2937], ["sound", "Sounds"], ["refs", "Real games"], ["mine", "Made by your crew", state.library.length], ["packs", "Your packs"], ["store", "Creator Store"]], tab.library, turn("library")));
  if (tab.library === "mine") {
    if (!state.library.length) return page.append(empty("modeler", "Models the crew makes show up here.", button("Make one", () => { tab.create = "model"; show("create"); }, "main")));
    return page.append(el("div", { class: "shelf" }, ...state.library.map((m) => {
      const up = button("Upload to Roblox", () => busy(up, "Checking", async () => {
        await api("/api/run", { tool: "upload", path: m.path, name: m.name });
        if (!confirm(`Upload ${m.name} to your Roblox account?\n\nYou can't undo an upload, and Roblox checks it first.`)) return;
        toast((await api("/api/run", { tool: "upload", path: m.path, name: m.name, confirmed: true })).output.split("\n").pop()); }));
      return el("figure", {}, m.image ? el("button", { type: "button", class: "see", "aria-label": `See ${spaced(m.name)} bigger`, onclick: () => openWork(m.image) }, el("img", { src: file(m.image, m.changed), alt: "", loading: "lazy" })) : el("div", { class: "none" }, "No picture"),
        el("figcaption", {}, el("strong", {}, spaced(m.name)), el("div", { class: "row" }, inGame(m.path, spaced(m.name)), state.keys.upload ? up : null)));
    })), el("p", { class: "soft" }, "The files are in the kit's library and games folders. You can also drag them in yourself: in Roblox Studio, use File, then Import."));
  }
  if (tab.library === "surface" || tab.library === "sound") return stockShelf(page, tab.library);
  if (tab.library === "refs") return refShelf(page);
  if (tab.library === "packs") {
    const mine = await api("/api/packs");
    const zip = el("input", { type: "file", accept: ".zip", "aria-label": "Pick a .zip" }), called = el("input", { type: "text", maxLength: 50, placeholder: "Kitchen pack" }), tall = el("input", { type: "number", min: .5, max: 500, step: .5, placeholder: "Leave empty to guess" });
    zip.addEventListener("change", () => { if (zip.files[0] && !called.value) called.value = spaced(zip.files[0].name.replace(/\.zip$/i, "")); });
    const go = button("Add this pack", () => busy(go, "Reading every model", async () => {
      if (!zip.files[0]) throw new Error("Pick a .zip first.");
      const sent = await fetch("/api/pack", { method: "POST", headers: { "X-Studio": "1", "Content-Type": "application/zip" }, body: zip.files[0] });
      if (!sent.ok) throw new Error((await sent.json().catch(() => ({}))).error || "That didn't work.");
      const said = (await api("/api/run", { tool: "pack", name: called.value, tall: tall.value })).output;
      toast(said.split("\n").find((l) => l.startsWith("INDEXED"))?.replace("INDEXED", "Added") || "Added."); show("library");
    }), "main");
    page.append(el("section", { class: "panel" }, el("h2", {}, "Add a pack you downloaded"), el("p", { class: "soft" }, "Any .zip with models in it: fbx, glb, gltf or obj. Your crew can search it and build with it right after. It stays on this computer."),
      el("div", { class: "cols" }, field("The .zip", zip), field("Call it", called), field("Tallest model, in studs", tall)), go));
    if (!mine.length) return page.append(empty("builder", "Packs from places like kenney.nl, quaternius.com or one you bought show up here."));
    return page.append(...mine.map((p) => { const rows = Math.ceil(p.models.length / 10);
      const drop = button("Remove", () => { if (confirm(`Remove ${p.name}? Games that already use it keep their models.`)) busy(drop, "Removing", async () => { await api("/api/run", { tool: "unpack", id: p.id }); show("library"); }); }, "plainer");
      return el("section", {}, el("div", { class: "row spread" }, el("h2", {}, p.name), el("div", { class: "row" }, el("span", { class: "soft" }, `${p.models.length} models. License: ${p.license}`), drop)),
        el("div", { class: "tiles" }, ...p.models.slice(0, 60).map((m, i) => { const pic = el("span", { class: "sprite" });
          Object.assign(pic.style, { backgroundImage: `url("${file(`library/packs/${p.id}/sheet.png`)}")`, backgroundSize: `1000% ${rows * 100}%`, backgroundPosition: `${i % 10 / 9 * 100}% ${rows > 1 ? Math.floor(i / 10) / (rows - 1) * 100 : 0}%` });
          return el("div", { class: "tile" }, pic, el("strong", {}, spaced(m.n)), inGame(m.path, spaced(m.n), m.s)); })),
        p.models.length > 60 ? el("p", { class: "soft" }, `And ${p.models.length - 60} more. Your crew sees all of them.`) : ""); }));
  }
  if (tab.library === "store") {
    return page.append(askBox("store", "Low poly palm trees that match each other", "Look", (text) => send(`Search the Creator Store for: ${text}. Use search_asset. Show the best five with a picture if you can, who made each, and anything risky like scripts inside. Don't insert anything until the owner picks one.`, "Look in the Creator Store for " + text, "build")),
      el("p", { class: "soft" }, "They search through Roblox Studio, so have it open. They check for hidden scripts and ask you before adding anything."));
  }
  const find = draft("free", el("input", { type: "search", placeholder: "Burger, chair, tree, castle", "aria-label": "Search free models", oninput: () => { shownFree = 96; drawFree(); } }));
  const grid = el("div", { class: "tiles" }), under = el("div", { class: "row" });
  const drawFree = () => {
    const words = find.value.toLowerCase().split(/\s+/).filter(Boolean), found = [];
    for (const p of freeList) if (tab.pack ? p.id === tab.pack : !tab.group || p.group === tab.group) p.models.forEach((m, i) => { const said = `${m} ${p.name} ${p.group}`.toLowerCase().replace(/_/g, " "); if (words.every((w) => said.includes(w))) found.push([p, m, i]); });
    grid.replaceChildren(...found.slice(0, shownFree).map(([p, m, i]) => {
      const key = `${p.id}/${m}`, label = spaced(m), rows = Math.ceil(p.models.length / 10), pic = el("span", { class: "sprite" });
      Object.assign(pic.style, { backgroundImage: `url("/free/${p.id}.webp")`, backgroundSize: `1000% ${rows * 100}%`, backgroundPosition: `${i % 10 / 9 * 100}% ${rows > 1 ? Math.floor(i / 10) / (rows - 1) * 100 : 0}%` });
      const tile = el("div", { class: "tile" }, pic, el("strong", {}, label));
      const add = button("Add", () => busy(add, "Adding", async () => { await api("/api/run", { tool: "free", want: key }); have.add(key); state.free.push(key); add.replaceWith(inGame(`library/free/${p.id}/${m}${p.ext[i]}`, label, p.sizes[i])); }));
      tile.append(have.has(key) ? inGame(`library/free/${p.id}/${m}${p.ext[i]}`, label, p.sizes[i]) : add);
      return tile;
    }));
    under.replaceChildren(found.length > shownFree ? button(`Show more of the ${found.length}`, () => { shownFree += 240; drawFree(); }) : found.length ? "" : el("p", { class: "soft" }, "Nothing by that name. Try a simpler word, or have the crew make it."));
  };
  const pack = freeList.find((p) => p.id === tab.pack), left = pack && pack.models.filter((m) => !have.has(`${pack.id}/${m}`)).length;
  const all = pack && left ? button(`Get all ${pack.models.length}`, () => busy(all, "Downloading", async () => { toast((await api("/api/run", { tool: "free", want: pack.id })).output.split("\n").pop()); await refresh(); })) : null;
  const groups = [...new Set(freeList.map((p) => p.group))].sort(), group = pack?.group || tab.group || "";
  const jump = (to) => { shownFree = 96; Object.assign(tab, to); show("library"); };
  page.append(find, pills([["", "Everything"], ...groups.map((g) => [g, g])], group, (id) => jump({ group: id, pack: "" }), "small"),
    group ? pills([["", "All of it"], ...freeList.filter((p) => p.group === group).map((p) => [p.id, p.name, p.models.length])], tab.pack, (id) => jump({ group, pack: id }), "small") : "", pack?.about ? el("p", { class: "soft" }, `${pack.about}. By ${pack.by}.`) : "", all ? el("div", { class: "row" }, all) : "", grid, under,
    el("p", { class: "soft" }, "Made by Kay Lousberg (KayKit), Kenney and Quaternius, and given away for any use, no credit needed. Add downloads one to library/free on your PC."));
  drawFree();
};

// market -----------------------------------------------------------------------

const gameIcon = (g) => g.icon ? el("img", { class: "gicon", src: "/api/icon?id=" + g.id, alt: "", loading: "lazy" }) : el("span", { class: "gicon none", "aria-hidden": "true" }, g.name.replace(/[^\p{L}\p{N}]/gu, "").slice(0, 1) || "?");
const trend = (n) => el("span", { class: "move " + (n > 0 ? "up" : n < 0 ? "down" : "") }, signed(n));

function openGame(g, charts) {
  const box = dialog("big", el("div", { class: "row spread" }, el("div", { class: "row" }, gameIcon(g), el("div", {}, el("h2", {}, g.name), el("p", { class: "soft" }, `${g.sub}, by ${g.by}`))), button("Close", () => box.close(), "plainer")),
    el("div", { class: "tilerow" }, ...[["Playing", short(g.playing)], ["Since yesterday", signed(g.change)], ["Visits a day", short(g.daily)], ["Likes", percent(g.likes)], ["Age", count(g.age, "day")]].map(([l, v]) => el("div", { class: "stat" }, el("strong", {}, v), el("span", {}, l)))),
    g.line.length > 1 ? el("div", { class: "wide-line" }, spark(g.line, 840, 130), el("p", { class: "soft" }, `Players over the last week, from ${short(Math.min(...g.line))} to ${short(Math.max(...g.line))}.`)) : null,
    el("ul", {}, ...Object.entries(g.ranks).map(([c, r]) => el("li", {}, `Number ${r} on ${charts.find((x) => x.id === c)?.name || c}`))),
    el("div", { class: "row" }, button("Pitch me something like it", async () => { try { await startJob(`/ideas Games that would pull in the people playing ${g.name} (${g.sub}) without copying it. Find what players complain about there and build on that.`, `Ideas from ${g.name}`, "trend-scout"); box.close(); show("ideas"); } catch (err) { cheer(err); } }, "main"),
      el("a", { href: `https://www.roblox.com/games/${Number(g.place)}`, target: "_blank", rel: "noreferrer" }, "See it on Roblox")));
}

PAGES.market = async (page) => {
  const m = await api("/api/market");
  const check = button(m.taken ? "Check again" : "Check the charts", () => busy(check, "Checking Roblox", async () => { await api("/api/run", { tool: "trends" }); await refresh(); }), m.taken ? "" : "main");
  page.append(head("Market", m.taken ? `What people are playing on Roblox. Checked ${ago(m.taken)}.` : "What people are playing on Roblox right now.", m.taken ? check : null, button("Score my idea", () => ownIdea())));
  if (!m.games.length) return page.append(empty("trend-scout", "See which games are growing, which just showed up and which charts they're on.", check));
  if (!m.day) page.append(el("p", { class: "note" }, `Growth needs a check from around this time yesterday. ${m.shots === 1 ? "This is your first one." : `You have ${m.shots} so far.`} While Work while I'm away is on, it checks every 6 hours by itself.`));
  const up = m.games.filter((g) => g.change != null && g.change > 0 && g.playing >= 100).sort((a, b) => b.change - a.change);
  const fresh = m.games.filter((g) => g.fresh), young = m.games.filter((g) => g.age <= 90);
  page.append(el("div", { class: "tilerow" }, ...[["Games on the charts", m.games.length], ["Growing since yesterday", m.day ? up.length : "-"], ["Biggest jump", up[0] ? signed(up[0].change) : "-"], ["New on the charts", m.day ? fresh.length : "-"], ["Under 90 days old", young.length]].map(([l, v]) => el("div", { class: "stat" }, el("strong", {}, String(v)), el("span", {}, l)))));
  const open = (g) => () => openGame(g, m.charts);
  const cards = (list, none) => list.length ? el("div", { class: "gcards" }, ...list.slice(0, 24).map((g) => el("button", { type: "button", class: "gcard", onclick: open(g) }, gameIcon(g), el("span", { class: "gname" }, el("strong", {}, g.name), el("span", {}, `${short(g.playing)} playing`)), g.change != null ? trend(g.change) : null, spark(g.line, 300, 42), el("span", { class: "why" }, ...g.why.slice(0, 3).map((w) => el("span", {}, w)))))) : el("p", { class: "soft" }, none);
  const tabs = [["rising", "Rising fastest", up.length], ["young", "Young and winning", young.length], ["fresh", "New on the charts", fresh.length], ["genres", "Genres"], ["charts", "Full charts"]];
  page.append(pills(tabs, tab.market, turn("market")));
  if (tab.market === "rising") page.append(cards(up, "Nothing to compare with yet. Check again tomorrow around this time."));
  if (tab.market === "young") page.append(cards(young, "No young games on the charts in this check."));
  if (tab.market === "fresh") page.append(cards(fresh, "Nothing new since yesterday, or there's no check from yesterday yet."));
  if (tab.market === "genres") {
    const sets = new Map();
    for (const g of m.games) (sets.get(g.sub) || sets.set(g.sub, []).get(g.sub)).push(g);
    const rows = [...sets].map(([n, l]) => { const all = l.reduce((s, g) => s + g.playing, 0), top = Math.max(...l.map((g) => g.playing)), young = l.filter((g) => g.age <= 90); return { n, l, all, top: all ? top / all : 0, young, share: all ? young.reduce((s, g) => s + g.playing, 0) / all : 0 }; }).filter((r) => r.l.length > 1).sort((a, b) => b.share * (1 - b.top) - a.share * (1 - a.top));
    page.append(el("p", { class: "soft" }, "At the top are genres where new games are getting players and nobody owns it all."), el("div", { class: "scroll" }, el("table", {}, el("thead", {}, el("tr", {}, ...["Genre", "Games", "Playing", "Biggest game has", "New games have", ""].map((h, i) => el("th", { class: i && i < 5 ? "num" : "" }, h)))),
      el("tbody", {}, ...rows.map((r) => el("tr", {}, el("td", {}, el("strong", {}, r.n)), ...[r.l.length, short(r.all), percent(r.top), percent(r.share)].map((v) => el("td", { class: "num" }, String(v))), el("td", {}, button("Pitch me one", () => startJob(`/ideas ${r.n} games. New games hold ${percent(r.share)} of the players there and the biggest one has ${percent(r.top)}.`, `Ideas: ${r.n}`, "trend-scout").then(() => show("ideas")).catch(cheer)))))))));
  }
  if (tab.market === "charts") {
    const have = m.charts.filter((c) => m.games.some((g) => g.ranks[c.id]));
    if (!have.length) return page.append(el("p", { class: "soft" }, "Your older checks didn't save chart spots. Check again to see them."));
    const now = have.some((c) => c.id === tab.chart) ? tab.chart : have[0].id;
    const list = m.games.filter((g) => g.ranks[now]).sort((a, b) => a.ranks[now] - b.ranks[now]);
    page.append(pills(have.map((c) => [c.id, c.name]), now, turn("chart"), "small"), el("div", { class: "scroll" }, el("table", { class: "chart" }, el("thead", {}, el("tr", {}, ...["", "Game", "Playing", "Since yesterday", "Likes", "Age", "Last 7 days"].map((h, i) => el("th", { class: i > 1 && i < 6 ? "num" : "" }, h)))),
      el("tbody", {}, ...list.map((g) => { const moved = g.moved[now]; return el("tr", {}, el("td", { class: "spot" }, String(g.ranks[now]), moved ? el("small", { class: moved > 0 ? "up" : "down" }, (moved > 0 ? "+" : "") + moved) : null), el("td", {}, el("button", { type: "button", class: "gline", onclick: open(g) }, gameIcon(g), el("span", {}, el("strong", {}, g.name), el("span", {}, g.sub)))),
        el("td", { class: "num" }, short(g.playing)), el("td", { class: "num" }, trend(g.change)), el("td", { class: "num" }, percent(g.likes)), el("td", { class: "num" }, g.age + "d"), el("td", {}, spark(g.line))); })))));
  }
};

// live numbers -----------------------------------------------------------------

const METRIC = {
  DailyActiveUsers: ["Players a day", "n"], ForwardD1Retention: ["Come back the next day", "%", "Nobody has a reason to come back tomorrow"], ForwardD7Retention: ["Come back after a week", "%", "People run out of things to want"],
  AverageSessionLengthMinutes: ["Minutes each visit", "n", "People leave early"], AveragePlayTimeMinutesPerDAU: ["Minutes each day", "n", "People don't stay long"], UniqueUsersWithImpressions: ["People who see it", "n"],
  ClickCVR: ["Click after seeing it", "%", "The icon or thumbnail isn't getting clicks"], EndToEndCVR: ["See it, then really play", "%", "People click but don't stick"], DailyRevenue: ["Robux a day", "n"], PayingUsersCVR: ["Players who buy something", "%", "Few people find anything worth buying"],
  AverageRevenuePerPayingUser: ["Robux per buyer", "n", "Buyers don't spend much"] };
const show1 = (v, unit) => v == null ? "-" : unit === "%" ? (v * (Math.abs(v) <= 1 ? 100 : 1)).toFixed(1) + "%" : Math.abs(v) >= 1000 ? short(v) : v.toFixed(v % 1 ? 1 : 0);

PAGES.live = async (page) => {
  const id = draft("universe", el("input", { type: "text", inputMode: "numeric", placeholder: "Universe ID from the Creator Dashboard" }));
  const get = (what) => async () => { await api("/api/run", { tool: "live", universe: what }); docView.live = what; await refresh(); };
  const games = state.live, now = games.find((g) => g.id === docView.live) || games[0];
  const again = now ? button("Refresh", () => busy(again, "Asking Roblox", get(now.id))) : null;
  page.append(head("Live numbers", now ? `Real numbers from Roblox. Checked ${ago(now.t)}.` : "How your published games are doing.", again));
  if (!state.keys.live) return page.append(empty("live-ops", "See if people come back to your game, next to other games like it. It needs a read-only key from Roblox. Help shows how to get one.", button("Show me how", () => show("help"))));
  const go = el("button", { type: "submit", class: now ? "" : "main" }, now ? "Add game" : "Get my numbers");
  const form = el("form", { class: "panel adder", onsubmit: (ev) => { ev.preventDefault(); go.focus(); busy(go, "Asking Roblox", async () => { const v = id.value.trim(); await get(v)(); forget("universe"); go.blur(); await refresh(); }); } }, field("Which game?", id), go);
  if (!now) return page.append(form);
  if (games.length > 1) page.append(pills(games.map((g) => [g.id, g.name]), now.id, (x) => { docView.live = x; draw(); }));
  else page.append(el("h2", {}, now.name));
  const notes = now.metrics.filter((x) => METRIC[x.id]?.[2]).map((x) => { const drop = x.prev ? x.now / x.prev - 1 : 0, low = x.median != null && x.now < x.median;
    return low || drop <= -.1 ? { x, low, bad: (low ? 1 - x.now / (x.median || 1) : 0) + Math.max(-drop, 0) } : null; }).filter(Boolean).sort((a, b) => b.bad - a.bad).slice(0, 4);
  page.append(el("section", {}, el("h2", {}, "Worth fixing"), ...(notes.length ? notes.map(({ x, low }) => { const [label, unit, why] = METRIC[x.id];
    return el("div", { class: "jobrow" }, el("div", { class: "what" }, el("strong", {}, why), el("p", { class: "soft" }, `${label}: ${show1(x.now, unit)}${low ? `. Most games like yours get ${show1(x.median, unit)}` : ""}${x.prev ? `. Last week it was ${show1(x.prev, unit)}` : ""}.`)),
      el("div", { class: "keys" }, button("Find out why", () => send(`/polish Players: "${why}". ${label} is ${show1(x.now, unit)}${low ? `, below the genre's ${show1(x.median, unit)}` : ", down from last week"}. Numbers are in reports/liveops-${now.id}.md. Find the cause in the open game and show the fixes before changing anything.`, `${now.name}: ${why.toLowerCase()}`, "build").catch(cheer)))); }) : [el("p", { class: "soft" }, "Nothing stands out. Everything is holding steady or beating games like it.")])),
    el("section", {}, el("h2", {}, "Last 7 days"), el("div", { class: "metrics" }, ...now.metrics.filter((x) => METRIC[x.id]).map((x) => { const [label, unit] = METRIC[x.id]; return el("div", { class: "metric" }, el("span", {}, label), el("strong", {}, show1(x.now, unit), " ", x.prev ? trend(x.now / x.prev - 1) : ""), spark(x.days.map((d) => d[1]), 240, 60),
      x.median != null ? el("p", { class: "soft" }, `Games like it: ${show1(x.median, unit)}${x.top != null ? `. The best: ${show1(x.top, unit)}` : ""}`) : null); }))),
    el("div", { class: "row" }, button("What should I fix first?", () => send("/liveops " + now.id, "What should I fix first in " + now.name + "?", "make").catch(cheer), "main")), form);
};

// games ------------------------------------------------------------------------

PAGES.games = async (page) => {
  const ready = state.ideas.filter((i) => i.status === "approved");
  page.append(head("Games", "Each game's plan, what's done and what's next."));
  if (ready.length) page.append(el("section", {}, el("h2", {}, "Ready to build"), ...ready.map((i) => el("div", { class: "jobrow" }, el("div", { class: "what" }, el("strong", {}, i.name), el("p", { class: "soft" }, i.hook)), el("div", { class: "keys" }, button("Open it", () => openIdea(i)))))));
  if (!state.games.length) return page.append(empty("builder", "Your games show up here once you say yes to an idea.", button("Find a game to make", () => show("ideas"), "main"), button("I have an idea", () => ownIdea())));
  const game = state.games.find((g) => g.name === docView.game) || state.games.find((g) => g.name === state.settings.game) || state.games[0];
  if (state.games.length > 1) page.append(pills(state.games.map((g) => [g.name, title(g.name)]), game.name, (n) => { docView.game = n; draw(); }));
  const go = button("Keep building", () => busy(go, "Starting", () => send("/build " + game.name, "Keep building " + title(game.name), "build")), "main");
  page.append(el("div", { class: "row spread" }, el("h2", {}, title(game.name)), el("div", { class: "row" }, go, button("Play test it", () => send(`Have playtester play the game in games/${game.name}/ that's open in Studio, on a phone sized screen too. List what's broken, confusing or boring, worst first. Don't fix anything yet.`, "Play test " + title(game.name), "build").catch(cheer)),
    button("Make it better", () => send(`/polish Find why players would quit ${game.name}, what would bring them back and what they'd gladly pay for. Rank fixes by keeping players first.`, "Make " + title(game.name) + " better", "build").catch(cheer)), button("Scratch it", () => scratchIt(title(game.name)), "plainer"))));
  const pics = state.review.filter((r) => r.path.startsWith(`games/${game.name}/`) && r.kind !== "clip" && r.status !== "rejected");
  if (pics.length) page.append(album(pics.slice(0, 8).map((r) => r.path), Math.max(pics.length - 8, 0)));
  await docs(page, "game:" + game.name, game.docs);
};

PAGES.reports = async (page) => {
  const found = state.reports.filter((r) => !/liveops-|trends\.md/.test(r));
  page.append(head("Reports", "Research, plans and lists they wrote."));
  if (!found.length) return page.append(empty("designer", "Plans and research land here."));
  await docs(page, "reports", found);
};

// crew, settings, help -----------------------------------------------------------

let gptModels = [], askedModels = 0;
/** Codex takes a few seconds to list its models, so the page shows up first. */
function learnModels() {
  if (askedModels || !state.setup.engines.chatgpt) return;
  askedModels = 1;
  api("/api/models").then((found) => { gptModels = found; if (!found.length) askedModels = 0; if (found.length && ["crew", "settings"].includes(view)) refresh(); }).catch(() => { askedModels = 0; });
}

PAGES.crew = async (page) => {
  learnModels();
  const on = new Map([...working.values()].map((w) => [w.agent, w]));
  if (state.running && !on.size) on.set("lead", { job: "Reading what you said" });
  const runsOn = (id) => {
    const now = id === "lead" ? state.settings.engine : state.settings.crew[id] || "";
    const list = [["claude", "Claude"], ["claude:opus", "Claude Opus"], ["claude:sonnet", "Claude Sonnet"], ["claude:haiku", "Claude Haiku"], ["chatgpt", "ChatGPT"], ...gptModels.map((m) => ["chatgpt:" + m.id, "ChatGPT " + m.name]), ["gemini", "Gemini"]]
      .filter(([v]) => state.setup.engines[v.split(":")[0]] && (id !== "lead" || !v.includes(":")) || v === now);
    if (now && !list.some(([v]) => v === now)) list.push([now, now.replace(":", " ")]);
    const box = pick([...(id === "lead" ? [] : [["", `Same as the lead`]]), ...list], now);
    box.setAttribute("aria-label", `Which AI runs ${name(id)}?`);
    box.addEventListener("change", () => act("/api/settings", id === "lead" ? { engine: box.value } : { crew: { [id]: box.value } }).then(() => box.blur()));
    return box;
  };
  page.append(head("Crew", "Click one to give them something, or a green one to see what they're up to. The menu under each one picks the AI they run on."), el("div", { class: "mates" }, ...Object.entries(CREW).map(([id, [label, does]]) => el("div", { class: "mate" + (on.has(id) ? " on" : "") }, el("button", { type: "button", onclick: () => on.has(id) ? peekAt(on.get(id).run || "chat", id) : id === "lead" ? show("chat") : newTask({ who: id }) },
    face(id, "big"), el("strong", {}, label), el("span", {}, on.get(id)?.job || does)), runsOn(id)))));
  const now = state.playbook.includes(docView.rules) ? docView.rules : state.playbook[0];
  const box = el("section", {}, el("h2", {}, "What they go by"), el("p", { class: "soft" }, "They read these before working. Change them in the kit's playbook folder and they'll do it your way."), el("div", { class: "pills small" }, ...state.playbook.map((p) => { const id = p.split("/").pop().replace(".md", ""), last = read.get(id);
    return el("button", { type: "button", class: last && Date.now() / 1000 - last.t < 600 ? "lit" : "", title: last ? `${name(last.who)} read it ${ago(last.t)}` : "", "aria-pressed": String(p === now), onclick: () => { docView.rules = p; draw(); } }, title(id)); })));
  page.append(box);
  if (now) box.append(markdown((await api("/api/doc?path=" + encodeURIComponent(now))).text));
};

// Brain: everything they can look up, and what they wrote down themselves.
const glow = new Map();
let mapDraw = null;
/** Lights up a part of the map when somebody reads it. */
function lit(text, t) {
  const m = text.match(/data[\\/]shelf[\\/]([\w-]+)/) || text.match(/(playbook|brain|games|reports)[\\/.]/);
  const all = !m && /skill\.py ask|brain\.py recall/.test(text);
  if (!m && !all || Date.now() / 1000 - t > 20) return;
  glow.set(m ? m[1] : "*", Date.now());
  mapDraw?.();
}
async function openNote(path, name, part = "") {
  let text;
  try { ({ text } = await api("/api/note?path=" + encodeURIComponent(path))); } catch (err) { return toast(err.message); }
  const mine = path.startsWith("data/brain/");
  const plain = text.replace(/^---[\s\S]*?\n---\n/, "").replace(/!\[\[[^\]]*\]\]/g, "").replace(/\[\[(?:[^\]|]*\|)?([^\]]+)\]\]/g, "$1");
  const box = dialog("big note", el("div", { class: "row spread" }, el("small", {}, path.replace(/^data\/(shelf|brain)\//, "").replace(/\/[^/]*$/, "").split("/").join(" / ")), button("Close", () => box.close())), /^\s*# /.test(plain) ? null : el("h2", {}, name), markdown(plain.slice(0, 60000)),
    mine ? el("div", { class: "row" }, button("Wrong? Delete it", () => api("/api/brain", { remove: path }).then(() => { toast("Gone. They won't use it again."); box.close(); }).catch((err) => toast(err.message)), "danger")) : null);
  const spot = part && [...box.querySelectorAll(".md :is(h1, h2, h3)")].find((h) => h.textContent.trim() === part.replace(/[*`]/g, "").trim());
  if (spot) spot.scrollIntoView({ block: "start" }); else box.scrollTop = 0;
}
/** Every note as a dot, grouped by where it came from. Sits still until something happens. */
function knowMap(data) {
  const canvas = el("canvas", { "aria-label": "Everything they know, as a map" }), tip = el("span", { class: "tip", hidden: true });
  const box = el("div", { class: "know-map" }, canvas, tip);
  const spread = Math.PI * (3 - Math.sqrt(5)), spots = [];
  let wide = 0, high = 0;
  const place = () => {
    wide = box.clientWidth; high = box.clientHeight;
    if (!wide) return false;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    canvas.width = wide * dpr; canvas.height = high * dpr;
    canvas.getContext("2d").setTransform(dpr, 0, 0, dpr, 0, 0);
    const total = data.packs.reduce((n, p) => n + p.notes, 0), gap = Math.sqrt(wide * high / (total + 60) * .2);
    spots.length = 0;
    spots.push({ id: "brain", name: "What the crew learned", notes: data.count, x: wide / 2, y: high / 2, r: 26, hue: "#fff" });
    data.packs.forEach((p, i) => {
      const r = Math.max(9, Math.sqrt(p.notes) * gap);
      let x = wide / 2, y = high / 2;  // walk outward along a spiral until there's room
      for (let k = 1; k < 900; k++) {
        const a = k * .22 + i, far = 2.1 * k ** .78;
        x = wide / 2 + Math.cos(a) * far * Math.min(wide / high, 2.6); y = high / 2 + Math.sin(a) * far;
        if (x - r > 8 && x + r < wide - 8 && y - r > 8 && y + r < high - 8 && spots.every((s) => Math.hypot(s.x - x, s.y - y) > s.r + r + 7)) break;
      }
      spots.push({ ...p, x, y, r, hue: `hsl(${(205 + i * 47) % 360} 62% 68%)` });
    });
    return true;
  };
  const paint = () => {
    const c = canvas.getContext("2d"), now = Date.now();
    let live = false;
    c.clearRect(0, 0, wide, high);
    for (const s of spots) {
      const age = (now - Math.max(glow.get(s.id) || 0, glow.get("*") || 0)) / 2600, on = age < 1 ? 1 - age : 0;
      live ||= on > 0;
      if (s.id !== "brain") { c.strokeStyle = s.hue; c.globalAlpha = .05 + on * .5; c.beginPath(); c.moveTo(wide / 2, high / 2); c.lineTo(s.x, s.y); c.stroke(); }
      c.fillStyle = s.hue;
      const n = Math.min(s.notes, 1400), step = s.r / Math.sqrt(n || 1), dot = Math.max(.8, Math.min(1.9, step * .42));
      for (let i = 0; i < n; i++) {
        const far = step * Math.sqrt(i + .5), a = i * spread;
        c.globalAlpha = Math.min(1, (s === over ? .95 : .5) + on * .5 - (i % 5) * .06);
        c.beginPath(); c.arc(s.x + Math.cos(a) * far, s.y + Math.sin(a) * far, dot + on * .7, 0, 7); c.fill();
      }
    }
    c.globalAlpha = 1;
    if (live && box.isConnected) setTimeout(() => requestAnimationFrame(paint), 40);
  };
  let over = null;
  const at = (ev) => { const b = canvas.getBoundingClientRect(), x = ev.clientX - b.left, y = ev.clientY - b.top; return spots.find((s) => Math.hypot(s.x - x, s.y - y) < s.r + 5); };
  canvas.addEventListener("pointermove", (ev) => {
    const s = at(ev);
    if (s === over) return;
    over = s; tip.hidden = !s; canvas.style.cursor = s ? "help" : "";
    if (s) { tip.textContent = `${s.name}, ${count(s.notes, "note")}`; tip.style.left = Math.min(Math.max(s.x, 90), wide - 90) + "px"; tip.style.top = Math.max(s.y - s.r - 34, 4) + "px"; }
    paint();
  });
  canvas.addEventListener("pointerleave", () => { over = null; tip.hidden = true; paint(); });
  mapDraw = () => { if (box.isConnected) paint(); };
  new ResizeObserver(() => { if (Math.abs(box.clientWidth - wide) > 1 && place()) paint(); }).observe(box);
  return box;
}
let known = null;
PAGES.brain = async (page) => {
  const get = () => { glow.set("*", Date.now()); drafts.know = box.value; tab.know = box.value.trim(); draw(); };
  const box = draft("know", el("input", { type: "search", maxLength: 200, placeholder: "Why does my spawn feel empty?", "aria-label": "Search everything they know" }));
  box.addEventListener("keydown", (ev) => { if (ev.key === "Enter") get(); });
  box.addEventListener("input", () => { if (!box.value && tab.know) { tab.know = ""; draw(); } });
  page.append(head("Brain", "Everything the crew can look up while they work. They search this before they guess.",
    button("Open in Obsidian", (ev) => busy(ev.target, "Opening", async () => { toast((await api("/api/run", { tool: "vault" })).output); }))));
  page.append(el("div", { class: "know-ask" }, icon("search"), box, button("Search", get, "main")));
  known = await api("/api/brain");
  const total = known.packs.reduce((n, p) => n + p.notes, 0) + known.count;
  if (tab.know) {
    const { hits } = await api("/api/brain?q=" + encodeURIComponent(tab.know)), from = Object.fromEntries(known.packs.map((p) => [p.id, p.name]));
    page.append(el("p", { class: "soft" }, hits.length ? `The best of ${total.toLocaleString()} notes. The crew sees the same ones.` : "Nothing on that yet. Try other words."));
    return page.append(el("div", { class: "know-hits" }, ...hits.map((h) => el("button", { type: "button", class: "know-hit", onclick: () => openNote(h.path, h.title, h.head) },
      el("small", {}, h.source === "brain" ? "The crew wrote this" : from[h.source] || h.source), el("strong", {}, h.title + (h.head && h.head !== h.title ? ": " + h.head : "")), el("p", {}, h.text.replace(/[#*`|>]|\[\[|\]\]/g, " ").replace(/\s+/g, " ").slice(0, 260))))));
  }
  page.append(el("section", { class: "panel know" }, knowMap(known), el("div", { class: "row spread" }, el("p", {}, el("b", {}, total.toLocaleString()), " notes from ", el("b", {}, String(known.packs.length)), " places"), el("p", { class: "soft" }, state.setup.skills ? "A group lights up when somebody reads it." : "Get the expert shelf on Home and this fills up."))));
  const tell = draft("tell", el("input", { type: "text", maxLength: 1500, placeholder: "Never use neon on big walls, I hate it", "aria-label": "Something everyone should remember" }));
  const teach = button("Teach them", () => busy(teach, "Saving", async () => { await api("/api/brain", { text: tell.value }); forget("tell"); tell.value = ""; toast("Everyone reads that from now on."); await refresh(); }));
  tell.addEventListener("keydown", (ev) => { if (ev.key === "Enter") teach.click(); });
  page.append(el("section", {}, el("h2", {}, "What they learned"), el("div", { class: "row teach" }, tell, teach)));
  if (!known.notes.length) return page.append(el("p", { class: "soft" }, "Nothing yet. After each job they write down what worked, what didn't and why, and everyone reads it before the next one."));
  const kinds = [...new Set(known.notes.map((n) => n.kind))];
  if (tab.kind && !kinds.includes(tab.kind)) tab.kind = "";
  if (kinds.length > 1) page.append(pills([["", "All"], ...kinds.map((k) => [k, { lesson: "Lessons", decision: "Decisions", bug: "Bugs", research: "Research", recipe: "Recipes" }[k] || k])], tab.kind || "", turn("kind")));
  page.append(el("div", { class: "know-notes" }, ...known.notes.filter((n) => !tab.kind || n.kind === tab.kind).slice(0, 60).map((n) => el("button", { type: "button", class: "know-hit", onclick: () => openNote(n.file, n.title) },
    el("small", {}, el("i", { "data-kind": n.kind }), [n.kind.replace(/^./, (c) => c.toUpperCase()), n.who === "owner" ? "from you" : n.who && name(n.who), n.game, n.date].filter(Boolean).join(", ")), el("strong", {}, n.title), el("p", {}, n.text.replace(/\s+/g, " ").slice(0, 220))))));
};

/** One press each. [command, name, what you get, what to type (or nothing), who, does it change the open game] */
const JOBS = { game: ["My open game", [
  ["bare", "It looks bare", "Measures what's empty and plain, finishes one corner to a high bar, then does the rest.", "What bothers you", "builder", 1],
  ["menus", "Better menus", "Every screen rebuilt with thick outlines, chunky buttons and real icons. Works on phones.", "The look you want", "ui-artist", 1],
  ["match", "Match a picture", "Send the picture in Chat first, then press this. They measure it and build ours just as good.", "What to match", "ui-artist", 1],
  ["restyle", "Change the whole look", "Realistic, cartoon, low poly, anime and more. One corner first, then the rest.", "Realistic", "builder", 1],
  ["comeback", "Make them come back", "Finds where players quit, fixes the first bad spot, and gives them a reason to open it tomorrow.", "Where they leave, if you know", "live-ops", 1],
  ["lighting", "Better lighting", "Same map, better light. Before and after from the same spots.", "A mood, like sunny or spooky", "builder", 1],
  ["lag", "Run on old phones", "Finds what's slow and fixes it. Nothing looks different.", "Where it lags", "scripter", 1],
  ["breakit", "Try to break it", "Six fake players: a hacker, a speedrunner, a kid mashing buttons. Then it gets fixed.", "What to focus on", "playtester", 1],
  ["uisounds", "Button sounds", "You know what every button did with your eyes closed.", "", "sound-designer", 1],
  ["soundmix", "Balance the sounds", "Measures every sound and fixes the ones that stick out.", "What bothers you", "sound-designer", 1],
  ["faraway", "Lighter server", "Far enemies update less. Players can't tell.", "", "scripter", 1],
  ["intro", "Playable intro", "A short scene with your own avatar that hands you control.", "What happens in it", "animator", 1],
  ["polish", "Find what to fix", "They play it and bring you the five changes that matter most.", "What to look at", "playtester", 1]]],
make: ["Make something great", [
  ["creature", "A pet or boss", "With a rig, moves and rarer forms.", "A sleepy lava turtle", "modeler"],
  ["animals", "A set of animals", "All one style, no recolors.", "24 seaside animals", "modeler"],
  ["effect", "An effect", "Hits, auras and big reveals. You see it before it goes in.", "A heavy glass sword hit", "vfx-artist"],
  ["surfaces", "Walls and floors", "Brick, wood, tile, rust, grass and more, real or painted, with bumps and shine.", "An old hospital", "modeler"],
  ["icons", "An icon set", "One draws, a different one judges, until it stops getting better.", "Coin, gem, egg, sword", "ui-artist"],
  ["pack", "A pack to sell", "15 to 30 models with a showcase picture and a listing.", "Pirate harbor", "modeler"]]],
plan: ["Get smarter", [
  ["watch", "Watch a video", "Paste a link and say which part you mean. They go frame by frame and tell you why it works, so they can make something as good.", "A YouTube or TikTok link, and the moment you like", "vfx-artist"],
  ["hit", "Break down a hit", "Why it works, second by second, then three games that aren't copies.", "Steal an Anime Pack", "designer"],
  ["teardown", "Take a game apart", "How the map, menus, effects and money really work, with sizes and colors. The crew remembers it.", "Any game name or link", "trend-scout"],
  ["launch", "Plan my launch", "Name, store page, clips, posts and the first three updates, day by day. You post it.", "Your game, and when", "marketer"],
  ["scan", "Compare pages", "Paste links. You get one table and the one thing to do first.", "Links, and what you care about", "trend-scout"],
  ["notes", "Remember my game", "Notes everyone reads first, so you never explain it twice. Opens in Obsidian or Orrery.", "The game's name", "designer"],
  ["learn", "Learn from mistakes", "Reads what went wrong lately and writes rules so it doesn't happen again.", "", "critic"]]] };
PAGES.improve = (page) => {
  tab.improve ||= "game";
  page.append(head("Level up", "Pick one. They know how to do the rest."), pills(Object.entries(JOBS).map(([id, [label]]) => [id, label]), tab.improve, turn("improve")));
  if (tab.improve === "game") page.append(el("p", { class: "soft" }, "Open your game in Roblox Studio first. They change it one thing at a time and never publish."));
  page.append(el("div", { class: "jobs-grid" }, ...JOBS[tab.improve][1].map(([cmd, label, about, hint, who, live]) => {
    const words = hint ? draft("job:" + cmd, el("input", { type: "text", maxLength: 300, placeholder: hint, "aria-label": `${label}: ${hint}` })) : null;
    const go = button("Go", () => busy(go, "Starting", async () => {
      const more = words?.value.trim() || "", text = `/${cmd} ${more}`.trim(), title = label + (more ? ": " + more : "");
      if (live) return send(text, title, "build");
      await startJob(text, title, who);
      toast("They're on it. Follow along under Jobs.");
    }), "main");
    words?.addEventListener("keydown", (ev) => { if (ev.key === "Enter") go.click(); });
    return el("article", { class: "panel job-card" }, face(who), el("div", {}, el("h3", {}, label), el("p", {}, about)), el("div", { class: "row" }, words, go));
  })));
};

const TRUST = [["ask", "Ask every time", "They can look around and search. Every file, command and change to your game waits for your yes."],
  ["normal", "Normal", "They make models and build in Studio on their own. Uploads, store models, credits and new commands ask."],
  ["auto", "Automatic", "Also store models, credits, files in its own folder and the scripts that come with the expert shelf. Uploads, new commands and files anywhere else still ask."],
  ["danger", "Dangerous", "Never asks. They can run any command, change or delete any file on this computer, upload and spend credits."]];
function setTrust(id) {
  const go = () => act("/api/settings", { trust: id });
  if (id !== "danger") return go();
  let yes = false;
  const box = dialog("start", el("h2", {}, "Turn off every question?"), el("p", {}, "They'll run any command and change or delete any file on this computer without asking, even while you're away. A bad web page or a wrong guess could cost you work, and there's no undo."),
    el("p", {}, "Back up your games first."), el("div", { class: "row" }, button("Yes, never ask", () => { yes = true; box.close(); go(); }, "danger"), button("Cancel", () => box.close(), "plainer")));
  box.addEventListener("close", () => { if (!yes) document.querySelector(`.trust input[value=${state.settings.trust}]`).checked = true; });
}

PAGES.settings = (page) => {
  learnModels();
  const s = state.settings, set = (key) => (ev) => api("/api/settings", { [key]: ev.target.type === "checkbox" ? ev.target.checked : ev.target.value }).then(refresh).then(() => ev.target.blur()).catch(cheer);
  const choose = (key, label, options) => { const box = pick(options, s[key]); box.addEventListener("change", set(key)); return field(label, box); };
  const flip = (key, label) => el("label", { class: "check" }, el("input", { type: "checkbox", checked: s[key], onchange: set(key) }), label);
  const has = (ok, label, how) => el("p", { class: "has " + (ok ? "ok" : "") }, el("strong", {}, label), ok ? "Ready" : how);
  const who = el("input", { type: "text", maxLength: 40, value: s.name, onchange: set("name") });
  const ping = "Notification" in window ? button(Notification.permission === "granted" ? "Notifications are on" : "Turn on notifications", async () => { toast(await Notification.requestPermission() === "granted" ? "You'll get one when they finish or need you." : "Your browser blocked notifications for this page."); draw(); }) : null;
  if (ping && Notification.permission === "granted") ping.disabled = true;
  const look = button("Check now", () => busy(look, "Checking", async () => { checked = await api("/api/check", {}); if (checked.studio.ok) toast(checked.studio.text); await refresh(); }));
  page.append(head("Settings"),
    el("section", { class: "panel" }, el("div", { class: "row spread" }, el("h2", {}, "Your AIs"), button("Check again", (ev) => busy(ev.target, "Checking", async () => { checked = await api("/api/check", {}); await refresh(); }))),
      el("p", { class: "soft" }, "Each one signs in to your own plan through its own company's program. This app never sees your password."), el("div", { class: "ais" }, ...Object.keys(AI).map(aiCard)), flip("relay", "When one plan runs out, let another one take over"), flip("second", "Have a different AI judge the work, so nobody grades their own"), flip("gate", "Nothing big gets built before I say yes to the pictures, and the critic has to pass everything")),
    el("section", { class: "panel" }, el("h2", {}, "How they work"), el("div", { class: "cols" }, choose("model", "Which Claude?", [["", "Whatever Claude Code uses"], ["opus", "Opus"], ["sonnet", "Sonnet"], ["haiku", "Haiku"]]), state.setup.engines.chatgpt ? choose("gpt", "Which ChatGPT?", [["", "Whatever Codex uses"], ...gptModels.map((m) => [m.id, m.name]), ...(s.gpt && !gptModels.some((m) => m.id === s.gpt) ? [[s.gpt, s.gpt]] : [])]) : null, choose("effort", "How hard should they think?", [["", "Normal"], ["low", "Quick"], ["medium", "Medium"], ["high", "Hard"], ["xhigh", "Harder"], ["max", "As hard as they can"]])),
      el("p", { class: "soft" }, "Harder thinking is slower and uses more of your plan. It starts with the next thing you ask. Gemini picks its own.")),
    el("section", { class: "panel" }, el("h2", {}, "What they can do without asking"), el("div", { class: "trust", role: "radiogroup", "aria-label": "What they can do without asking" }, ...TRUST.map(([id, label, about]) =>
      el("label", { class: "t-" + id + (s.trust === id ? " on" : "") }, el("input", { type: "radio", name: "trust", value: id, checked: s.trust === id, onchange: () => setTrust(id) }), el("strong", {}, label), el("span", {}, about)))),
      el("p", { class: "soft" }, "Loosening it counts right away. Asking more starts with the next thing you send. While you're away, jobs save anything that needs a yes for later.")),
    el("section", { class: "panel" }, el("h2", {}, "Updates"), el("p", {}, state.news.build ? `You have version ${state.news.build}.` : "This copy doesn't know its version."), state.news.text ? el("details", {}, el("summary", {}, "What's new"), markdown(state.news.text)) : null,
      flip("updates", "Get the newest version when I open the app")),
    el("section", { class: "panel" }, el("h2", {}, "How it looks"), el("div", { class: "cols" }, field("Your name", who), choose("theme", "Colors", [["sea", "Dark"], ["night", "Pure black"], ["day", "Light"]]), choose("text", "Text size", [["small", "Small"], ["normal", "Normal"], ["big", "Big"]]), choose("motion", "Movement", [["full", "Lively"], ["calm", "Calm"]])), flip("sounds", "Play a sound when they finish or need me"), ping),
    el("section", { class: "panel" }, el("div", { class: "row spread" }, el("h2", {}, "What's connected"), look), has(state.setup.blender, "Blender", "Get it from blender.org"), has(checked?.studio.ok ?? state.studio, "Roblox Studio", checked?.studio.text || "Press Check now"), has(state.setup.skills, "Expert shelf", "Download them from Home"), has(state.setup.ffmpeg, "ffmpeg, for clips", state.setup.os === "mac" ? "Run: brew install ffmpeg" : "Run: winget install Gyan.FFmpeg"),
      has(state.keys.live, "Key for live numbers", "Help shows how"), has(state.keys.upload, "Key for uploading models", "Help shows how"), el("p", { class: "soft" }, "Keys stay on your computer as environment variables. This app never shows or saves them."), el("div", { class: "row" }, button("Close Afterdark", async () => { if (!confirm("Close Afterdark? Anything they're doing is paused.")) return; await api("/api/quit", {}); document.body.replaceChildren(el("p", { class: "bye" }, "Afterdark is closed. You can close this window.")); if (/Electron/.test(navigator.userAgent)) location.href = "gamecrew:close"; }, "plainer"))));
};

const keyHow = (name) => state.setup.os === "mac" ? `Open Terminal and add this line to the file \`~/.zprofile\`, with your key in it: \`export ${name}="your key"\`` : `In Windows, search for environment variables and add one named \`${name}\` with the key in it.`;
PAGES.help = (page) => {
  const part = (h, ...lines) => el("details", { class: "panel" }, el("summary", {}, h), ...lines.map((l) => typeof l === "string" ? markdown(l) : l));
  page.append(head("Help"),
    part("How do I make a game from start to finish?", "1. On **Ideas**, press Find my next game. Read what comes back and say yes to one.\n2. Open `base/BaseGame.rbxlx` in Roblox Studio and press Yes, build it now.\n3. They stop three times to show you something: the look, the first playable version, and before you publish. Play it yourself each time.\n4. Publish it from Roblox Studio. The crew never publishes.\n5. Add it on **Live numbers** and fix what's worst."),
    part("How do I let them work while I'm gone?", "Add jobs, then press Start working on **Jobs**. Keep the computer on and the app open. They stop when the time or the amount you picked runs out. Anything that needs your OK waits for you."),
    part("Can I see what they're thinking?", "Yes, on **Peek**. It shows the exact prompt each one got, their thinking, every command with what came back, and what they told each other. Thinking is a summary written by the AI's own company, because none of them hand out the raw version. Easy steps often have none.\n\nIt's saved in the `data/peek` folder on your computer. The last 60 are kept."),
    part("How do I use it from my phone?", "In this folder, run `claude remote-control`, then scan the code with the Claude app. Your computer does the work and you can say yes or no from your phone. It's a separate chat from this one, and it needs a paid Claude plan."),
    part("Why won't they build yet?", "For a new game, a new look or new menus, they show you pictures first: the room and the main screen. Say yes in Chat, or press Yes on the pictures in **Review**, and they start. Small fixes don't need pictures. You can turn this off in **Settings** under Your AIs."),
    part("Can I use models I bought or downloaded?", "Yes. Go to **Library**, Your packs, and pick the .zip. They measure every model and make a picture of all of them, so the crew can search it. It stays on this computer. Check the pack's license before you use it in a public game."),
    part("What does the expert shelf do?", "It's 384 skills and 4,400 notes from people who build Roblox games for a living, plus breakdowns of the hits. All of it is searchable under Crew, Brain. Each crew member reads the one that fits before they start. Then a different one scores the work, and anything under 8.5 out of 10 goes back.\n\nReading is always free. Running a script that came with a skill asks you first, unless you picked Automatic or Dangerous."),
    part("Which AI should I use?", "Any of them can run everything. Pick who's in charge in **Settings**, or pick one for a single job in New task. If you switch in the middle of a chat, the new one reads what was said and carries on.\n\nYou can also mix them. On **Crew**, the menu under each member picks the AI they run on, like the modeler on ChatGPT and the scripter on Claude. The lead hands them their part, waits for the report and checks it. That works inside one job.\n\nWhoever leads, every crew member is a separate worker with their own guide, up to four at once. That uses more of your plan than one AI doing it all, and it comes out better.\n\nChatGPT can also paint. If it's signed in, anyone on the crew can ask it for concept art, even when Claude is in charge."),
    part("How do I get the key for live numbers?", "1. On the Creator Dashboard, make an API key for one game.\n2. Give it only `universe-analytics`, then `universe.analytics:read`.\n3. " + keyHow("ROBLOX_ANALYTICS_KEY") + "\n4. Close this app and open it again."),
    part("How do I let them upload models?", "Make an Open Cloud key with Assets read and write. Add `ROBLOX_ASSET_KEY` with the key and `ROBLOX_CREATOR` with `user:` and your user ID, or `group:` and the group's ID. Unless you picked Dangerous, they ask before each upload."),
    part("What will they never do?", "Publish a game, post anything, message anyone or spend money. What else they ask about is up to you, in **Settings** under What they can do without asking. On Dangerous nothing stops them, so there it's only their instructions."),
    part("Keyboard", "Ctrl+K jumps anywhere. Enter sends, Shift+Enter starts a new line."));
};

// money ------------------------------------------------------------------------

PAGES.money = (page) => {
  page.append(head("Money", "What each project made and cost you. You type it in."));
  const totals = new Map();
  for (const e of state.ledger) {
    const row = totals.get(e.project) || { in: 0, out: 0 };
    row[e.usd > 0 ? "in" : "out"] += Math.abs(e.usd);
    totals.set(e.project, row);
  }
  const sum = [...totals.values()].reduce((s, r) => s + r.in - r.out, 0);
  const go = el("button", { class: "main", onclick: () => busy(go, "Starting", () => send("/money", "What should I work on to make money?", "make")) }, "What should I work on?");
  page.append(el("div", { class: "row spread" }, el("p", { class: "huge" }, money(sum), el("small", {}, "kept so far")), go));
  if (totals.size) page.append(el("div", { class: "scroll" }, el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, "Project"), ...["Made", "Spent", "Kept"].map((h) => el("th", { class: "num" }, h)))),
    el("tbody", {}, ...[...totals].sort((a, b) => (b[1].in - b[1].out) - (a[1].in - a[1].out)).map(([n, r]) =>
      el("tr", {}, el("td", {}, n), ...[r.in, r.out, r.in - r.out].map((x) => el("td", { class: "num" }, money(x)))))))));
  const project = draft("cash:what", el("input", { type: "text", required: true, maxLength: 60, placeholder: "Name of the game" }));
  const amount = draft("cash:much", el("input", { type: "number", min: 0.01, step: 0.01, required: true }));
  const unit = el("select", {}, el("option", { value: "usd" }, "Dollars"), el("option", { value: "robux" }, "Robux"));
  const way = el("select", {}, el("option", { value: 1 }, "I made this"), el("option", { value: -1 }, "I spent this"));
  const save = el("button", { type: "submit" }, "Save");
  page.append(el("section", {}, el("h2", {}, "Write down money in or out"), el("form", { class: "panel", onsubmit: (ev) => { ev.preventDefault(); save.focus(); busy(save, "Saving", async () => {
    await api("/api/money", { project: project.value, usd: amount.value * way.value * (unit.value === "robux" ? ROBUX : 1) }); forget("cash:what", "cash:much"); save.blur(); await refresh(); }); } },
    el("div", { class: "cols" }, field("What for?", project), field("How much?", amount), field("In", unit), field("Which way?", way)), save,
    state.ledger.length ? el("details", {}, el("summary", {}, "See every entry"), el("div", { class: "scroll" }, el("table", {}, el("tbody", {}, ...[...state.ledger].reverse().map((e) =>
      el("tr", {}, el("td", {}, e.day), el("td", {}, e.project), el("td", { class: "num" }, money(e.usd)), el("td", {}, el("button", { type: "button", class: "plainer",
        onclick: () => api("/api/money", { remove: e.id }).then(refresh).catch(cheer) }, "Remove")))))))) : null)));
  const goal = el("input", { type: "number", min: 0, value: docView.goal || 500 });
  const per = el("input", { type: "number", min: 0, step: 0.1, value: docView.per || "", placeholder: "Your guess, or from Live numbers" });
  const out = el("p", { class: "answer" });
  const work = () => { Object.assign(docView, { goal: goal.value, per: per.value });
    const robux = Math.ceil(goal.value / ROBUX), whole = (n) => Math.ceil(n).toLocaleString();
    out.textContent = `Your game has to earn ${whole(robux)} Robux a month, or ${whole(robux / 30)} a day.` + (per.value > 0 ? ` If each daily player brings in ${per.value} Robux, that's about ${whole(robux / 30 / per.value)} players a day.` : ""); };
  for (const i of [goal, per]) i.addEventListener("input", work);
  work();
  page.append(el("section", {}, el("h2", {}, "What would it take?"), el("div", { class: "panel" }, el("div", { class: "cols" }, field("I want to make, each month ($)", goal), field("Robux each daily player brings in", per)), out)));
};

// peek -------------------------------------------------------------------------

const spying = { id: "", at: 0, rows: [], runs: [], show: "all", who: "", timer: 0 };
const PEEKS = { all: "Everything", think: "Thoughts", prompt: "Prompts", do: "What they do", say: "What they say" };
const GROUP = { think: "think", told: "prompt", prompt: "prompt", do: "do", got: "do", say: "say", ask: "say", answer: "say", end: "say", run: "" };

/** Opens Peek on the newest run of a job or of the chat. */
async function peekAt(key, who = "") {
  try { spying.runs = await api("/api/peeks"); } catch (err) { return cheer(err); }
  const found = spying.runs.find((r) => r.key === key);
  if (!found) return toast("There's nothing saved for that one yet.");
  spyOn(found.id, who);
  show("peek");
}
function spyOn(id, who = "") { Object.assign(spying, { id, who, at: 0, rows: [] }); }

const oneLine = (text) => text.replace(/\s+/g, " ").trim().slice(0, 130);
function peekRow(r) {
  const who = r.who === "you" ? "You" : name(r.who || "lead");
  const from = r.by === "you" ? "you" : name(r.by || "lead");
  const [label, inside] = {
    told: ["The house rules they always get", "raw"], prompt: [`Prompt from ${from} to ${who}${r.ai && r.by !== "you" ? ` on ${AI[r.ai]}` : ""}`, "raw"], think: [`${who} is thinking`, "text"], say: [`${who} says`, "text"],
    do: [`${who}: ${r.what}`, "raw"], got: [r.bad ? "That didn't work" : "What came back", "raw"], ask: [`Asked you: ${r.what}`, "raw"], answer: ["You answered", "text"], end: [r.bad ? "It stopped" : "Done", "text"],
  }[r.kind] || [r.kind, "raw"];
  const body = inside === "text" ? markdown(r.text) : el("details", { open: r.kind === "prompt" && r.text.length < 1200 }, el("summary", {}, r.kind === "do" || r.kind === "got" ? oneLine(r.text) || "Nothing" : `Read it (${r.text.length.toLocaleString()} letters)`), el("pre", {}, r.text));
  return el("article", { class: "peek k-" + r.kind + (r.bad ? " bad" : "") }, r.kind === "got" || r.who === "you" ? el("span", { class: "gap" }) : face(r.who || "lead"), el("div", {}, el("p", { class: "cap" }, el("b", {}, label), el("time", {}, new Date(r.t * 1000).toLocaleTimeString())), body));
}
const peekFits = (r) => GROUP[r.kind] && (spying.show === "all" || GROUP[r.kind] === spying.show) && (!spying.who || r.who === spying.who);

function peekPaint() {
  const log = $("spylog");
  if (!log) return;
  const rows = spying.rows.filter(peekFits);
  log.replaceChildren(...rows.map(peekRow));
  if (!rows.length) log.append(el("p", { class: "soft" }, spying.show === "think" ? "No thoughts shared so far. They skip it on easy steps." : "Nothing here yet."));
  log.scrollTop = log.scrollHeight;
  peekTabs();
}
function peekTabs() {
  const people = [...new Set(spying.rows.filter((r) => r.who && r.who !== "you").map((r) => r.who))];
  $("spytabs")?.replaceChildren(pills(Object.entries(PEEKS).map(([id, l]) => [id, l, id === "all" ? 0 : spying.rows.filter((r) => GROUP[r.kind] === id).length]), spying.show, (id) => { spying.show = id; peekPaint(); }),
    people.length > 1 ? pills([["", "Everyone"], ...people.map((id) => [id, name(id)])], spying.who, (id) => { spying.who = id; peekPaint(); }, "small") : "");
}
const peekLive = () => { const run = spying.runs.find((r) => r.id === spying.id); return Boolean(run && state.active.includes(run.key) && spying.runs.find((r) => r.key === run.key) === run); };

async function peekMore() {
  clearTimeout(spying.timer);
  if (view !== "peek" || !spying.id) return;
  const id = spying.id;
  try {
    const got = await api(`/api/peek?id=${id}&after=${spying.at}`);
    if (id !== spying.id) return;
    const first = !spying.at, log = $("spylog");
    spying.at = got.next;
    spying.rows.push(...got.rows);
    if (first) peekPaint();
    else if (got.rows.length && log) {
      const low = log.scrollHeight - log.scrollTop - log.clientHeight < 120;
      log.querySelector(":scope > .soft")?.remove();
      log.append(...got.rows.filter(peekFits).map(peekRow));
      if (low) log.scrollTop = log.scrollHeight;
      peekTabs();
    }
    const note = $("spynote");
    if (note) note.textContent = peekLive() ? "Live. New lines show up by themselves." : "This one's finished.";
  } catch (err) { if (view === "peek") cheer(err); return; }
  spying.timer = setTimeout(peekMore, peekLive() ? 1200 : 5000);
}

async function peekRuns() {
  const had = spying.runs[0]?.id;
  spying.runs = await api("/api/peeks").catch(() => spying.runs);
  if (spying.runs[0]?.id !== had && $("spyrun")) $("spyrun").replaceChildren(...peekOptions());
}
const peekOptions = () => spying.runs.map((r) => el("option", { value: r.id, selected: r.id === spying.id }, `${clock(r.t)}  ${r.key === "chat" ? "Chat: " : ""}${r.label.slice(0, 70)} (${AI[r.engine]})`));

PAGES.peek = async (page) => {
  spying.runs = await api("/api/peeks");
  if (!spying.runs.some((r) => r.id === spying.id)) spyOn((spying.runs.find((r) => state.active.includes(r.key)) || spying.runs[0])?.id || "");
  page.append(head("Peek", "Read over their shoulder: their prompts, their thinking and everything they try."));
  if (!spying.id) return page.append(empty("lead", "Nothing to see yet. Ask them for something first.", button("Open the chat", () => show("chat"), "main")));
  const which = el("select", { id: "spyrun", onchange: () => { spyOn(which.value); peekPaint(); peekMore(); } }, ...peekOptions());
  page.append(el("div", { class: "row spread" }, field("Which one?", which, "wide-field"), el("p", { class: "soft", id: "spynote" })), el("div", { id: "spytabs" }), el("div", { id: "spylog", tabIndex: 0 }));
  setTimeout(() => { peekPaint(); peekMore(); });
};

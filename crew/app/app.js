"use strict";
// The frame around the pages: the menu, the top bar and staying up to date with the crew.

const MENU = [["", ["home", "Home"], ["chat", "Chat"], ["jobs", "Jobs"], ["peek", "Peek"], ["review", "Review"]], ["Make", ["ideas", "Ideas"], ["create", "Create"], ["library", "Library"], ["games", "Games"], ["improve", "Level up"], ["reports", "Reports"]],
  ["Numbers", ["market", "Market"], ["live", "Live numbers"], ["money", "Money"]], ["", ["crew", "Crew"], ["settings", "Settings"], ["help", "Help"]]];
let view = "home";
let chatPictures = null;

function show(to) {
  view = to;
  document.body.classList.remove("menu-open");
  $("shade").hidden = true;
  $("menu").setAttribute("aria-expanded", "false");
  for (const b of document.querySelectorAll("#nav button")) if (b.dataset.view === to) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
  $("chat").hidden = to !== "chat";
  $("page").hidden = to === "chat";
  if (to === "chat") { pasteInto = chatPictures; drawChat(); $("log").scrollTop = $("log").scrollHeight; $("composer").querySelector("textarea")?.focus(); paint(); }
  else { $("page").replaceChildren(); $("page").scrollTop = 0; refresh(); }
}

let drawing = 0, stale = false;
async function draw() {
  const mine = ++drawing, page = view;
  if (page === "chat") return;
  const next = el("div");
  try { await PAGES[page](next); } catch (err) { next.append(el("p", { class: "error" }, err.message)); }
  if (mine !== drawing) return;
  const open = new Set([...$("page").querySelectorAll("details[open] > summary")].map((s) => s.textContent)), shut = new Set([...$("page").querySelectorAll("details:not([open]) > summary")].map((s) => s.textContent));
  for (const s of next.querySelectorAll("details > summary")) if (open.has(s.textContent)) s.parentNode.open = true; else if (shut.has(s.textContent)) s.parentNode.open = false;
  $("page").replaceChildren(...next.childNodes);
  $("page").dataset.shown = page;
  stale = false;
  paint();
}

let before = new Map();
async function refresh() {
  let fresh;
  try { fresh = await api("/api/state"); } catch { return; }
  state = { ...state, ...fresh, studio: fresh.studio ?? state.studio };
  document.body.dataset.theme = state.settings.theme;
  document.body.dataset.text = state.settings.text;
  for (const w of [...working.values()]) if (!state.active.includes(w.run)) clearRun(w.run);
  for (const j of state.jobs) if (before.get(j.id) === "working" && ["done", "needs you", "failed"].includes(j.status)) {
    const what = j.label.slice(0, 90);
    alertOwner(j.status === "done" ? "Done" : j.status === "failed" ? "A job failed" : "The crew needs you", what);
    if (!document.hidden && !document.querySelector("dialog[open]")) toast(j.status === "failed" ? `Didn't work: ${what}. ${j.result.slice(0, 220)}` : `${j.status === "done" ? "Done" : "Needs your OK"}: ${what}`);
  }
  before = new Map(state.jobs.map((j) => [j.id, j.status]));
  // Don't wipe a form someone is typing in. It redraws once they leave it.
  const typing = $("page").contains(document.activeElement) && document.activeElement.matches("input:not([type=checkbox]), textarea, select");
  if (typing && $("page").children.length) { stale = true; paint(); } else if (view === "chat") paint(); else if (view === "peek" && $("page").dataset.shown === "peek") { paint(); peekRuns(); } else await draw();
}
$("page").addEventListener("focusout", () => setTimeout(() => { if (stale && !$("page").contains(document.activeElement)) draw(); }, 700));

function drawChat() {
  const box = $("composer"), busyNow = Boolean(state.running);
  const able = ready(), mark = [busyNow, able, state.settings.engine].join();
  if (box.dataset.mark === mark && box.children.length) return;
  box.dataset.mark = mark;
  const who = pick((able.includes(state.settings.engine) ? able : [state.settings.engine, ...able]).map((id) => [id, AI[id]]), state.settings.engine);
  who.setAttribute("aria-label", "Which AI?");
  who.addEventListener("change", () => act("/api/settings", { engine: who.value }));
  const edit = draft("edit", el("input", { type: "checkbox", id: "edit" }));
  const form = askBox("chat", "Tell the lead what you want", "Send", (text, pics) => send(text || "Look at this.", "", edit.checked ? "build" : "make", pics),
    el("div", { class: "under" }, el("label", { class: "check" }, edit, "They can change the game I have open"), able.length > 1 ? who : null, busyNow ? null : button("Start over", () => { if (confirm("Start a new chat? The old one is saved in the data folder.")) api("/api/new", {}).catch(cheer); }, "plainer")));
  chatPictures = pasteInto;
  if (busyNow) form.querySelector(".go").replaceWith(button("Stop", () => api("/api/stop", {}).catch(cheer), "stop"));
  box.replaceChildren(el("div", { class: "stepline" }, el("p", { class: "step", id: "step" }), button("Peek", () => peekAt("chat"), "plainer")), form);
}

function paint() {
  const w = waitingOn(), due = { jobs: w.jobs.length, chat: asks.size, review: w.work.length, ideas: w.ideas.length };
  for (const [id, n] of Object.entries(due)) { const spot = document.querySelector(`#nav [data-view=${id}] .due`); spot.textContent = n > 99 ? "99+" : n; spot.hidden = !n; }
  const busyNow = state.active.length, needs = asks.size + w.jobs.length;
  $("now").textContent = needs ? `${count(needs, "thing")} waiting for your OK` : busyNow ? `${count(Math.max(new Set([...working.values()].map((x) => x.agent)).size, busyNow), "of them", "of them")} working` : "Nobody's working";
  $("now").className = needs ? "needs" : busyNow ? "going" : "";
  $("loose").hidden = state.settings.trust !== "danger";
  $("pause").hidden = !busyNow && !state.auto.on;
  const games = state.games.map((g) => g.name).join();
  if ($("which").dataset.games !== games + state.settings.game) {
    $("which").dataset.games = games + state.settings.game;
    const box = pick([["", "Anything"], ...state.games.map((g) => [g.name, title(g.name)])], state.settings.game);
    box.addEventListener("change", () => api("/api/settings", { game: (state.settings.game = box.value) }).then(() => box.blur()).catch(cheer));
    $("which").replaceChildren(el("span", {}, "Working on"), box);
  }
  $("which").hidden = !state.games.length;
  const now = Date.now() / 1000, plans = Object.entries(state.plans || {}).filter(([, p]) => now - p.t < 6 * 3600 && !(p.resets && p.resets < now));
  $("plan").hidden = !plans.length;
  $("plan").replaceChildren(...plans.map(([id, p]) => el("div", {}, p.status === "rejected" ? `${AI[id]} plan is used up` : p.used != null ? `${AI[id]} plan: ${p.used}% used` : p.status.includes("warning") ? `${AI[id]} plan is running low` : `${AI[id]} plan has room`, p.used != null ? el("progress", { max: 100, value: p.used }) : null, p.resets ? el("small", {}, "Fills back up " + new Date(p.resets * 1000).toLocaleString([], { weekday: "short", hour: "numeric", minute: "2-digit" })) : null)));
  drawChat();
  $("step").parentNode.hidden = !state.running;
  $("step").textContent = steps.get("chat") || "The lead is getting started";
  for (const node of document.querySelectorAll("[data-run]")) {
    const on = crewOn(node.dataset.run);
    node.replaceChildren(...(on.length ? on : ["lead"]).map((id) => face(id)), el("span", {}, steps.get(node.dataset.run) || "The lead is getting started"));
  }
  if (!$("log").children.length) $("log").append(el("div", { class: "empty hint" }, face("lead", "big"), el("p", {}, "I run the crew. Tell me what you want in your own words, or paste a picture of it.")));
  else if ($("log").children.length > 1) $("log").querySelector(".hint")?.remove();
  drawLive();
}

/** Jump anywhere: pages, games, ideas, models. */
function jump() {
  if (document.querySelector(".jump")) return;
  const places = [...MENU.flatMap(([, ...rows]) => rows).map(([id, label]) => [label, "Page", () => show(id)]), ["New task", "Do", () => newTask()], ["I have an idea", "Do", () => ownIdea()],
    ...state.games.map((g) => [title(g.name), "Game", () => { docView.game = g.name; show("games"); }]), ...state.ideas.map((i) => [i.name, "Idea", () => openIdea(i)]),
    ...state.review.map((r) => [spaced(r.path.split("/").pop()), name(r.who), () => openWork(r.path)]), ...state.playbook.map((p) => [title(p.split("/").pop().replace(".md", "")), "What they go by", () => { docView.rules = p; show("crew"); }])];
  const list = el("div", { class: "found" }), input = el("input", { type: "text", placeholder: "Where to?", "aria-label": "Search for a page, game, idea or model" });
  const box = dialog("start jump", input, list);
  const find = () => { const v = input.value.toLowerCase(); list.replaceChildren(...places.filter(([l]) => l.toLowerCase().includes(v)).slice(0, 12).map(([l, kind, go]) => el("button", { type: "button", onclick: () => { box.close(); go(); } }, l, el("span", {}, kind)))); };
  input.addEventListener("input", find);
  input.addEventListener("keydown", (ev) => { if (ev.key === "Enter") { ev.preventDefault(); list.firstChild?.click(); } if (ev.key === "ArrowDown") { ev.preventDefault(); list.firstChild?.focus(); } });
  list.addEventListener("keydown", (ev) => { const to = ev.key === "ArrowDown" ? document.activeElement.nextSibling : ev.key === "ArrowUp" ? document.activeElement.previousSibling || input : null; if (to) { ev.preventDefault(); to.focus(); } });
  find();
  input.focus();
}

async function listen() {
  for (;;) {
    try {
      const events = await api("/api/events?after=" + seen);
      let changed = false;
      for (const e of events) { changed = handle(e) || changed; seen = e.n + 1; }
      $("offline").hidden = true;
      if (changed || !caughtUp) { await refresh(); caughtUp = true; } else if (events.length) { if (view === "home" && events.some((e) => e.kind === "ask")) await refresh(); paint(); }
    } catch {
      $("offline").hidden = false;
      await new Promise((r) => setTimeout(r, 3000));
    }
  }
}

$("nav").append(...MENU.flatMap(([group, ...rows]) => [group ? el("h2", {}, group) : el("hr"), ...rows.map(([id, label]) => el("button", { type: "button", "data-view": id, onclick: () => { spying.who = ""; show(id); } }, icon(id), label, el("span", { class: "due", hidden: true })))]));
$("nav").querySelector("hr").remove();
$("jump").append(icon("search", 18), "Jump to", el("kbd", {}, "Ctrl K"));
$("menu").append(icon("menu", 26));
$("jump").addEventListener("click", jump);
$("now").addEventListener("click", () => show("home"));
$("loose").addEventListener("click", () => show("settings"));
$("task").addEventListener("click", () => newTask());
$("pause").addEventListener("click", () => busy($("pause"), "Pausing", () => api("/api/pause", {}).then(() => toast("Paused. Jobs pick up where they stopped when you press Start working."))));
const menu = (open) => { document.body.classList.toggle("menu-open", open); $("shade").hidden = !open; $("menu").setAttribute("aria-expanded", String(open)); };
$("menu").addEventListener("click", () => menu(!document.body.classList.contains("menu-open")));
$("shade").addEventListener("click", () => menu(false));
document.addEventListener("keydown", (ev) => { if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "k") { ev.preventDefault(); jump(); } });
document.addEventListener("visibilitychange", () => { if (!document.hidden) document.title = "Game Crew"; });
setInterval(() => { if (!document.hidden) drawLive(); }, 20000);

show("home");
listen();
// Look at the connections once, so Home can say what still needs setting up.
api("/api/check", {}).then((found) => { checked = found; return refresh(); }).catch(() => {});

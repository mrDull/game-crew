"use strict";
// The crew, the chat and everything that shows up in it.

const CREW = {
  lead: ["Lead", "Runs the crew and talks to you"], "trend-scout": ["Scout", "Finds what's blowing up"], designer: ["Designer", "Comes up with games"], "art-director": ["Art director", "Makes it all match"],
  critic: ["Critic", "Kills bad ideas early"], builder: ["Builder", "Builds the map"], modeler: ["Modeler", "Makes 3D models"],
  animator: ["Animator", "Makes things move"], "vfx-artist": ["Effects", "Explosions, sparks and magic"], scripter: ["Scripter", "Writes the code"],
  "ui-artist": ["Menus", "Makes buttons and screens"], "sound-designer": ["Sound", "Picks music and sounds"], playtester: ["Tester", "Plays it and finds bugs"],
  reviewer: ["Safety", "Checks for hacks and lost data"], "thumbnail-artist": ["Thumbnails", "Makes people click"],
  marketer: ["Marketing", "Writes clips and store pages"], "live-ops": ["Stats", "Reads your game's numbers"],
};
const name = (id) => CREW[id]?.[0] || title(id);
const face = (id, cls = "") => el("span", { class: "face " + cls, "data-is": CREW[id] ? id : "lead", "aria-hidden": "true" }, icon(CREW[id] ? id : "lead", 16));
const AI = { claude: "Claude", chatgpt: "ChatGPT", gemini: "Gemini" };
const machine = () => state.setup?.os === "mac" ? "Mac" : "PC";
const cheer = (err) => toast(err.message);

/** Says what a request does in normal words. The exact request is always one click away. */
function plain(tool, input = {}, fallback = "") {
  const short = tool.split("__").pop();
  const command = String(input.command || "");
  if (/upload_model\.py/.test(command)) return `Upload ${command.match(/--name[= ]"?([^"]+?)"?(?= --|$)/)?.[1] || "a model"} to your Roblox account?`;
  if (short === "upload_image") return "Upload a picture to your Roblox account?";
  if (short === "insert_asset") return "Add something from the Creator Store to your game?";
  if (tool.startsWith("mcp__meshy")) return "Spend Meshy credits on a 3D model?";
  if (command) return "Run a command on your computer?";
  if (tool === "Write" || tool === "Edit") return `Change the file ${String(input.file_path || input.paths?.[0] || "").split(/[\\/]/).pop()}?`;
  return fallback ? `${fallback}?` : "Do this?";
}

/** Turns a tool step into something you'd say out loud. */
function doing(e) {
  const known = [[/style\.py/, "deciding the look"], [/add_pack/, "adding a pack"], [/blender\.py/, "building in Blender"], [/^Draw/, "having ChatGPT paint"], [/trends\.py/, "checking the Roblox charts"], [/clip\.py/, "cutting a clip"], [/liveops\.py/, "reading your game's numbers"],
    [/check_model/, "checking a model"], [/job\.py/, "adding a job"], [/^(Search|Open) /, "looking things up"], [/^(Read|Look for|Find files|Skill)/, "reading"], [/^(Write|Edit) /, "writing"],
    [/^(Multi edit|Execute luau)/, "changing your game"], [/^(Script|Search game|Inspect|Get |List )/, "looking through your game"], [/^(Start stop play|Character|User )/, "playing your game"], [/^Screen capture/, "taking a look"], [/^Generate/, "making something in Studio"]];
  return `${name(e.agent)} is ${known.find(([find]) => find.test(e.text))?.[1] || "working"}`;
}

const say = (who, ...body) => el("div", { class: "say" }, face(who), el("div", {}, el("b", {}, name(who)), ...body));

/** Pictures the crew made. Click one to see it big. */
function album(files, more = 0) {
  return el("div", { class: "album" }, ...files.map((f) => {
    const label = f.split("/").pop().replace(/(_check)?\.\w+$/, "").replace(/([a-z])([A-Z])/g, "$1 $2").replace(/[_-]/g, " ");
    return el("button", { class: "photo", "aria-label": `See ${label} bigger`, onclick: () => openWork(f) }, el("img", { src: file(f), alt: "", loading: "lazy" }), el("span", {}, label));
  }), more ? el("p", { class: "soft" }, `And ${more} more in Review.`) : null);
}

function zoom(src, label) {
  const box = el("dialog", { class: "zoom", onclose: () => box.remove(), onclick: () => box.close() }, el("img", { src, alt: label }), el("button", { autofocus: true }, "Close"));
  document.body.append(box);
  box.showModal();
}
function playFilm(src) {
  const box = el("dialog", { class: "zoom", onclose: () => box.remove() }, el("video", { src, controls: true, autoplay: true }), el("button", { autofocus: true, onclick: () => box.close() }, "Close"));
  document.body.append(box);
  box.showModal();
}

/** Opens a file the crew wrote, on the page it belongs to. */
function openFile(path) {
  const game = path.match(/^games\/([^/]+)\//);
  if (game) { docView.game = game[1]; docView["game:" + game[1]] = path; return show("games"); }
  if (path.startsWith("clips/")) { tab.create = "clip"; return show("create"); }
  docView.reports = path;
  show("reports");
}

const fileKeys = (files) => el("div", { class: "row" }, ...files.map((f) => el("button", { onclick: () => openFile(f) }, (f.endsWith(".mp4") ? "Watch " : "Read ") + title(f.split("/").pop().replace(/\.\w+$/, "")).toLowerCase())));

function askCard(e) {
  const reply = (allow, extra = {}) => api("/api/answer", { id: e.id, allow, ...extra }).catch(cheer);
  const card = (what, keys) => el("div", { class: "ask", "data-ask": e.id }, face("lead"), el("div", {}, ...what, el("div", { class: "row" }, ...keys)));
  if (!e.questions) return card([el("h3", {}, plain(e.tool, JSON.parse(e.detail.length < 4000 ? e.detail : "{}"), e.title)), el("details", {}, el("summary", {}, "Show me exactly"), el("pre", {}, e.detail))],
    [el("button", { class: "main", onclick: () => reply(true) }, "Yes"), el("button", { onclick: () => reply(false) }, "No")]);
  const reads = [];
  const sets = e.questions.map((q, n) => {
    const other = el("input", { type: "text", placeholder: "Something else", "aria-label": "Your own answer" });
    const set = el("fieldset", {}, el("legend", {}, q.question), ...q.options.map((o) =>
      el("label", { class: "choice" }, el("input", { type: q.multiSelect ? "checkbox" : "radio", name: `q${e.id}${n}`, value: o.label }),
        el("span", {}, el("strong", {}, o.label), o.description ? " " + o.description : ""))), other);
    reads.push(() => [q.question, other.value.trim() || [...set.querySelectorAll("input:checked")].map((i) => i.value).join(", ")]);
    return set;
  });
  return card([el("h3", {}, "Quick question"), ...sets], [
    el("button", { class: "main", onclick: () => {
      const answers = Object.fromEntries(reads.map((read) => read()));
      if (Object.values(answers).some((a) => !a)) return toast("Pick an answer first.");
      reply(true, { answers });
    } }, "That one"),
    el("button", { onclick: () => reply(false, { message: "The owner skipped the question. Use your best judgment and say what you picked." }) }, "You pick")]);
}

let state = { jobs: [], ideas: [], review: [], games: [], library: [], reports: [], playbook: [], live: [], free: [], ledger: [], active: [], crew: [], clips: { in: [], out: [] }, settings: {}, keys: {}, setup: null, auto: {} };
let seen = 0;
const working = new Map();   // agent call id -> { run, agent, job, t }
const steps = new Map();     // run -> latest step in words
const asks = new Map();      // questions still waiting for you
const feed = [];             // the last things that happened
const read = new Map();      // rulebook file -> when someone last read it

/** Tells the crew which game you're on, unless it's a slash command that says so itself. */
const aboutGame = (text) => state.settings.game && !text.startsWith("/") ? `${text}\n\n(The owner is working on the game in games/${state.settings.game}/.)` : text;

function send(text, label, mode, pics = []) {
  return api("/api/send", { text: aboutGame(text), label: label || text, mode, shots: pics }).then(() => show("chat"));
}
/** Starts a job next to everything else that's running. */
const startJob = (text, label, who, pics = [], mode = "make") => api("/api/job", { do: "add", text: aboutGame(text), label, mode, who, shots: pics, now: true });

function add(node) {
  const log = $("log");
  const low = log.scrollHeight - log.scrollTop - log.clientHeight < 140;
  if (caughtUp) node.classList.add("new");
  log.append(node);
  if (!low) return;
  // Something taller than the window starts at its top, so you read it in order.
  log.scrollTop = node.offsetHeight > log.clientHeight - 60 ? node.offsetTop - log.offsetTop - 12 : log.scrollHeight;
}

function happened(e, who, text) {
  const last = feed[0];
  if (last && last.text === text && last.who === who) { last.t = e.t; return; }
  feed.unshift({ t: e.t, who, text, run: e.run });
  feed.length = Math.min(feed.length, 40);
}

function handle(e) {
  const chat = e.run === "chat";
  switch (e.kind) {
    case "you": add(el("div", { class: "you" }, e.text, e.shots?.length ? el("div", { class: "thumbs" }, ...e.shots.map((s) => el("button", { "aria-label": film(s) ? "Play your video" : "See your picture bigger", onclick: () => film(s) ? playFilm(shot(s)) : zoom(shot(s), "Your picture") }, thumbOf(s)))) : null)); break;
    case "show": add(say("modeler", el("p", {}, e.files.length === 1 ? "Here's how it looks." : "Here's how they look."), album(e.files, e.more))); happened(e, "modeler", `Finished ${count(e.files.length + (e.more || 0), "picture")}`); break;
    case "pitches": add(say("designer", el("p", {}, "Open one to see all of it, then say yes or no."), el("div", { class: "ideas" }, ...e.ideas.map(ideaCard)))); happened(e, "designer", `Pitched ${count(e.ideas.length, "idea")}`); break;
    case "made": add(say("lead", el("p", {}, "The details are saved here."), fileKeys(e.files))); break;
    case "lead": if (chat) add(say("lead", markdown(e.text))); break;
    case "error": add(el("p", { class: "error" }, e.text)); break;
    case "note": add(el("p", { class: "soft" }, e.text)); break;
    case "start":
      working.set(e.id, e);
      happened(e, e.agent, e.job || "Started working");
      if (chat) add(say(e.agent, el("p", {}, e.job || "On it.")));
      break;
    case "finish":
      if (working.has(e.id)) happened(e, e.agent, (e.failed ? "Ran into a problem: " : "Done: ") + (working.get(e.id).job || "their part"));
      working.delete(e.id);
      if (chat && e.failed) add(say(e.agent, el("p", {}, "I ran into a problem.")));
      break;
    case "step": {
      const rule = e.text.match(/^Read .*?playbook[\\/](\w+)\.md/);
      if (rule) read.set(rule[1], { t: e.t, who: e.agent });
      lit(e.text, e.t);
      steps.set(e.run, doing(e));
      happened(e, e.agent, doing(e).replace(/^.* is /, "").replace(/^./, (c) => c.toUpperCase()));
      break;
    }
    case "ask": asks.set(e.id, e); add(askCard(e)); alertOwner("The crew needs you", e.questions ? e.questions[0].question : "They need a yes or no."); break;
    case "answered":
      asks.delete(e.id);
      for (const card of document.querySelectorAll(`[data-ask="${e.id}"]`))
        if ($("log").contains(card)) card.replaceWith(el("p", { class: "you" }, (e.allow ? "Yes. " : "No. ") + card.querySelector("h3").textContent)); else card.remove();
      break;
    case "session": if (e.studio != null) state.studio = e.studio; break;
    case "status":
      if (state.running && !e.running) alertOwner("The crew is done", "Come see what they made.");
      state.running = e.running;
      if (!e.running) { steps.delete("chat"); clearRun("chat"); }
      return true;
    case "cleared": $("log").replaceChildren(); clearRun("chat"); break;
    case "board": return true;
  }
  return false;
}

let caughtUp = false;
/** A sound if you want one, and a notification when you're looking at something else. */
function alertOwner(head, body) {
  if (!caughtUp) return;
  if (state.settings.sounds) chime();
  if (!document.hidden) return;
  document.title = head + " - Afterdark";
  if ("Notification" in window && Notification.permission === "granted") {
    const n = new Notification(head, { body, icon: "/crew/logo.png", tag: "crew" });
    n.onclick = () => { window.focus(); show("chat"); n.close(); };
  }
}
let speaker;
function chime() {
  speaker ??= new AudioContext();
  for (const [note, at] of [[660, 0], [880, .13]]) {
    const tone = speaker.createOscillator(), level = speaker.createGain(), t = speaker.currentTime + at;
    tone.frequency.value = note;
    level.gain.setValueAtTime(.12, t);
    level.gain.exponentialRampToValueAtTime(.001, t + .35);
    tone.connect(level).connect(speaker.destination);
    tone.start(t); tone.stop(t + .36);
  }
}

function clearRun(run) {
  for (const [id, w] of working) if (w.run === run) working.delete(id);
}
const crewOn = (run) => [...working.values()].filter((w) => w.run === run).map((w) => w.agent);

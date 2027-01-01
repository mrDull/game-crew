// The page for a game that's being built: what's done, what they're on, what needs you, and everything nobody may forget.

const STAGE = { plan: "Plan", look: "Pictures", core: "Rough version", corner: "First finished corner", world: "The map", systems: "How it works", menus: "Menus", feel: "Effects and sound", polish: "Polish", ship: "Last checks" };
const STEP = { waiting: "Waiting its turn", working: "Working on it now", done: "Done", weak: "Not good enough", stuck: "Needs you", skipped: "Skipped" };
const isOver = (s) => ["done", "weak", "skipped"].includes(s.status);
const build = (game, body) => api("/api/build", { game, ...body });
const minutes = (s) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;

/** One line for Home. */
const gateLine = (b) => el("button", { type: "button", class: "line", onclick: () => { docView.game = b.slug; tab.build = "steps"; show("games"); } }, face("lead"), el("span", {}, el("strong", {}, b.gate.title), b.name));

/** Questions about this one game, answered by tapping. Nothing has to be filled in. */
function questionCard(b) {
  const g = b.gate, mine = (n) => drafts[`ask:${b.slug}:${n}`] ||= { pick: [], own: "" };
  const words = draft("gate:" + b.slug, el("textarea", { rows: 2, maxLength: 1500, placeholder: "My friends should be able to join halfway", "aria-label": "Anything else they should know?" }));
  const one = (q, n) => {
    const a = mine(n), own = el("input", { type: "text", maxLength: 160, value: a.own, placeholder: "Or say it your way", "aria-label": `Your own answer to: ${q.ask}`, oninput: (ev) => { a.own = ev.target.value; } });
    const picks = el("div", { class: "looks", role: "group", "aria-label": q.ask }, ...q.pick.map((p, i) => el("button", { type: "button", "aria-pressed": String(a.pick.includes(i)), onclick: () => {
      a.pick = a.pick.includes(i) ? a.pick.filter((x) => x !== i) : q.many ? [...a.pick, i] : [i];
      [...picks.children].forEach((k, j) => k.setAttribute("aria-pressed", String(a.pick.includes(j)))); } }, el("strong", {}, p.say), el("span", {}, p.means), i === q.best ? el("small", {}, "They'd pick this") : null)));
    return el("section", { class: "asked" }, el("h3", {}, q.ask, q.many ? el("span", { class: "soft" }, " Pick as many as you want.") : null), picks, own);
  };
  const send = (rows) => (ev) => busy(ev.target, "Starting", async () => {
    await build(b.slug, { do: "answer", yes: true, text: words.value, answers: rows() }); forget("gate:" + b.slug, ...g.asks.map((_, n) => `ask:${b.slug}:${n}`)); await refresh(); toast("Got it. They're writing the plan. Pictures are next."); });
  return el("section", { class: "gate" }, el("p", { class: "flag" }, "Waiting for you"), el("h2", {}, g.title), el("p", {}, g.text), ...g.asks.map(one), field("Anything else they should know?", words),
    el("div", { class: "row" }, button("Start planning", send(() => g.asks.map((_, n) => mine(n))), "main"), button("You decide all of it", send(() => []))));
}

/** The few things that wait for you, with everything you need to answer right there. */
function gateCard(b) {
  if (b.gate.kind === "questions") return questionCard(b);
  const g = b.gate, pics = state.review.filter((r) => r.path.startsWith(`games/${b.slug}/board/`)).slice(0, 8).map((r) => r.path);
  const words = draft("gate:" + b.slug, el("textarea", { rows: 2, maxLength: 1500, placeholder: { pictures: "Darker, and the shop should be round", play: "Digging feels too slow", review: "The shop is hard to find", stuck: "Try it without the moving parts" }[g.kind], "aria-label": "What should change?" }));
  const reply = (yes, label) => (ev) => busy(ev.target, label, async () => { await build(b.slug, { do: "answer", yes, text: words.value }); forget("gate:" + b.slug); await refresh(); });
  const change = (ev) => words.value.trim() ? reply(false, "Sending")(ev) : (words.focus(), toast("Say what to change first."));
  const keys = { pictures: [button("Yes, build it", reply(true, "Starting"), "main"), button("Change it", change)], play: [button("It's fun, build the rest", reply(true, "Starting"), "main"), button("Change it", change)],
    review: [button("Change something", change, "main"), button("It's done", reply(true, "Saving"))], stuck: [button("Try again", reply(true, "Starting"), "main"), button("Skip it", reply("skip", "Skipping"))] }[g.kind];
  return el("section", { class: "gate" }, el("p", { class: "flag" }, "Waiting for you"), el("h2", {}, g.title), el("p", {}, g.text), g.kind === "pictures" && pics.length ? album(pics) : null,
    g.kind === "play" ? el("p", { class: "soft" }, `Open games/${b.slug} in Roblox Studio and press Play.`) : null, field(g.kind === "stuck" ? "Got a tip for them? (you can skip this)" : "Want something different?", words), el("div", { class: "row" }, ...keys));
}

function openStep(b, s) {
  const why = el("textarea", { rows: 2, maxLength: 600, placeholder: "Bigger doors, and it should glow at night" });
  const go = button("Do it again", () => busy(go, "Sending", async () => { await build(b.slug, { do: "redo", id: s.id, text: why.value }); box.close(); toast("Back on the list, with your note."); }), "main");
  const job = state.jobs.filter((j) => j.build === b.slug && j.step === s.id).pop();
  const box = dialog("start", el("h2", {}, s.title), el("p", { class: "step-now " + s.status }, STEP[s.status] + (s.tries && s.status !== "done" ? `, try ${Math.min(s.tries + 1, 3)} of 3` : "")),
    s.said && isOver(s) ? el("p", {}, s.said) : null, s.done?.length ? el("section", {}, el("h3", {}, "It's done when"), el("ul", {}, ...s.done.map((d) => el("li", {}, d)))) : null,
    s.notes?.length && s.status !== "done" ? el("section", {}, el("h3", {}, "What was wrong last time"), el("p", {}, s.notes.at(-1))) : null,
    s.made?.some((f) => /\.(png|jpe?g|webp)$/i.test(f)) ? album(s.made.filter((f) => /\.(png|jpe?g|webp)$/i.test(f)).slice(0, 4).map((f) => `games/${b.slug}/${f}`)) : null,
    isOver(s) ? field("Want it different? Say how.", why) : null,
    el("div", { class: "row" }, isOver(s) ? go : null, job && ["working", "done", "failed"].includes(job.status) ? button("Peek", () => { box.close(); peekAt(job.id); }) : null,
      s.status === "waiting" ? button("Skip this one", () => build(b.slug, { do: "skip", id: s.id }).then(() => box.close()).catch(cheer)) : null, button("Close", () => box.close(), "plainer")));
}

/** Every step as a small block, by stage. Press one to read it. */
function wall(b) {
  const stages = Object.keys(STAGE).filter((id) => b.steps.some((s) => s.stage === id));
  return el("div", { class: "stages" }, ...stages.map((id) => {
    const steps = b.steps.filter((s) => s.stage === id), left = steps.filter((s) => !isOver(s)).length;
    return el("section", { class: left ? "" : "rest" }, el("h3", {}, STAGE[id], el("span", { class: "soft" }, left ? `${steps.length - left} of ${steps.length}` : "Done")),
      el("div", { class: "steps" }, ...steps.map((s) => el("button", { type: "button", class: "step " + s.status, title: `${s.title}. ${STEP[s.status]}`, onclick: () => openStep(b, s) }, el("span", { class: "mark", "aria-hidden": "true" }), el("span", {}, s.title), el("span", { class: "hide" }, STEP[s.status])))));
  }));
}

function factsList(b) {
  const box = draft("fact:" + b.slug, el("input", { type: "text", maxLength: 320, placeholder: "The shop is always round and never sells swords", "aria-label": "Something they must never forget" }));
  const add = el("button", { class: "main", type: "submit" }, "Add it");
  return el("div", {}, el("p", { class: "soft" }, "Everyone who works on this game gets this list, every time, whichever AI they are. Every few steps somebody checks each one in the real game. A broken one gets fixed by itself."),
    el("form", { class: "one", onsubmit: (ev) => { ev.preventDefault(); busy(add, "Adding", async () => { await build(b.slug, { do: "keep", text: box.value }); forget("fact:" + b.slug); await refresh(); }); } }, box, add),
    el("ul", { class: "keeps" }, ...b.facts.map((f) => el("li", {}, el("span", {}, f.text, f.by === "you" ? el("small", {}, "From you") : null, f.state === "broken" ? el("small", { class: "bad" }, "Broken: " + f.note) : f.state === "ok" ? el("small", { class: "ok" }, "Checked" + (f.note ? ": " + f.note : "")) : null),
      button("Remove", () => build(b.slug, { do: "forget", id: f.id }).then(refresh).catch(cheer), "plainer")))),
    b.said.length ? el("details", {}, el("summary", {}, `What you said about it (${b.said.length})`), el("ul", {}, ...b.said.slice().reverse().map((s) => el("li", {}, s.text)))) : null);
}

/** One run of the play bot as a line in time: a dot for everything new, red where nothing happened. */
function playRun(r, big) {
  const at = (t) => `${Math.min(t / Math.max(r.seconds, 1) * 100, 100)}%`, [gap, from] = r.gap;
  return el("div", { class: "run" }, el("div", { class: "row spread" }, el("strong", {}, r.wrong.length ? `${count(r.wrong.length, "thing")} to fix` : "Clean run"), el("span", { class: "soft" }, `${ago(r.t)}, played ${minutes(r.seconds)}`)),
    el("div", { class: "track", role: "img", "aria-label": `${r.news.length} new things in ${minutes(r.seconds)}. Longest stretch with nothing new: ${minutes(gap)}` }, gap > 60 ? el("span", { class: "gap", style: `left:${at(from)};width:${at(gap)}` }) : null, ...r.news.map(([t, what]) => el("span", { class: "dotmark", style: `left:${at(t)}`, title: `${minutes(t)} ${what}` }))),
    el("p", { class: "soft" }, [r.first == null ? "No number went up" : `First number up at ${minutes(r.first)}`, `longest quiet stretch ${minutes(gap)}`, count(r.errors, "error"), ...r.goals.map((g) => `${g.name} ${g.at == null ? "never happened" : "at " + minutes(g.at)}`)].join(", ") + "."),
    big && r.wrong.length ? el("ul", {}, ...r.wrong.map((w) => el("li", {}, w))) : null);
}

function savesList(b) {
  return el("div", {}, el("p", { class: "soft" }, "A copy of the whole game after every step. Going back also saves how it is now, so you can always undo that too."),
    el("ul", { class: "keeps" }, ...b.saves.map((s, i) => el("li", {}, el("span", {}, s.label, el("small", {}, ago(s.t))), i ? button("Go back to this", async () => {
      if (!confirm(`Put the game back to "${s.label}"?\n\nFirst close the place in Roblox Studio without saving. The steps after it get done again when you press Keep going.`)) return;
      try { const { place } = await build(b.slug, { do: "back", save: s.id }); await refresh(); toast(place ? "Done. Open the place again in Studio to see it." : "Done."); } catch (err) { cheer(err); } }, "plainer") : el("span", { class: "soft" }, "Newest")))));
}

function buildPage(page, b) {
  const done = b.steps.filter(isOver).length, now = b.steps.filter((s) => s.status === "working"), weak = b.steps.filter((s) => s.status === "weak");
  const running = state.jobs.some((j) => j.build === b.slug && j.status === "working"), limited = state.jobs.find((j) => j.build === b.slug && j.status === "next" && j.due * 1000 > Date.now());
  const doing = b.status === "finished" ? "Finished." : limited ? `Your AI plan ran out for now. It goes on by itself around ${clock(limited.due)}.` : !b.on ? b.pause || "Paused." : b.gate && !running ? "Waiting for you." : now.length ? `Working on: ${now.map((s) => s.title.toLowerCase()).join(", and ")}.` : "Picking the next step.";
  const go = b.on ? button("Pause", () => busy(go, "Pausing", async () => { await build(b.slug, { do: "pause" }); await refresh(); })) : button("Keep going", () => busy(go, "Starting", async () => { await build(b.slug, { do: "go" }); await refresh(); }), "main");
  page.append(el("div", { class: "row spread" }, el("div", {}, el("h2", {}, b.name), el("p", { class: "soft" }, doing)), el("div", { class: "row" }, b.status === "finished" ? null : go, button("Scratch it", () => scratchIt(b.name), "plainer"))));
  const known = b.steps.some((s) => s.stage === "core");
  page.append(el("div", { class: "far" }, el("progress", { max: b.steps.length, value: done, "aria-label": "How far along" }), el("span", {}, known ? `${done} of ${b.steps.length} steps` : "Writing the plan")));
  if (b.gate && b.status === "building") page.append(gateCard(b));
  if (["ask", "normal"].includes(state.settings.trust) && b.status === "building") page.append(el("p", { class: "note" }, "To leave it alone, let them work in this folder without asking. They still never publish, upload or buy anything. ", button("Turn on Automatic", () => api("/api/settings", { trust: "auto" }).then(refresh).catch(cheer))));
  if (now.length && running) { const live = el("div", { class: "doing" }); live.dataset.run = state.jobs.find((j) => j.build === b.slug && j.status === "working").id; page.append(live); }
  const broken = b.facts.filter((f) => f.state === "broken").length;
  page.append(pills([["steps", "Steps"], ["facts", "Never forget", broken || ""], ["plays", "Play tests", b.play.length || ""], ["saves", "Saves"], ["plan", "The plan"]], tab.build ??= "steps", turn("build")));
  if (tab.build === "steps") {
    if (weak.length) page.append(el("p", { class: "note" }, `${count(weak.length, "step")} didn't get good enough after three tries: ${weak.map((s) => s.title).join(", ")}. Press one to see why, or say what you'd want.`));
    page.append(wall(b));
    const most = draft("most:" + b.slug, el("input", { type: "number", min: 5, max: 2000, value: b.limit })), lanes = draft("lanes:" + b.slug, pick([[1, "1"], [2, "2"], [3, "3"]], b.lanes));
    page.append(el("details", {}, el("summary", {}, "Limits"), el("p", { class: "soft" }, `About $${b.spent.toFixed(0)} worth of AI so far. On a Claude or ChatGPT plan you don't pay that, it comes out of your plan's limits. It's only a brake.`),
      el("div", { class: "cols" }, field("Stop at this many dollars' worth", most), field("Steps at the same time", lanes)), button("Save", () => build(b.slug, { do: "limit", limit: most.value, lanes: lanes.value }).then(() => { forget("most:" + b.slug, "lanes:" + b.slug); toast("Saved."); return refresh(); }).catch(cheer))));
  }
  if (tab.build === "facts") page.append(factsList(b));
  if (tab.build === "plays") page.append(...(b.play.length ? [el("p", { class: "soft" }, "A bot plays the game by itself and measures it. It can tell when nothing happens, not when it's fun."), ...b.play.map((r, i) => playRun(r, !i))] : [empty("playtester", "The bot plays it as soon as there's something to play. What it finds shows up here.")]));
  if (tab.build === "saves") page.append(savesList(b));
}

PAGES.games = async (page) => {
  const ready = state.ideas.filter((i) => i.status === "approved"), gone = new Set(state.ideas.filter((i) => i.status === "scratched").map((i) => i.name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 40)));
  page.append(head("Games", "They build it step by step. You say yes to the pictures and play a rough version, and they do the rest."));
  if (ready.length) page.append(el("section", {}, el("h2", {}, "Ready to build"), ...ready.map((i) => el("div", { class: "jobrow" }, el("div", { class: "what" }, el("strong", {}, i.name), el("p", { class: "soft" }, i.hook)), el("div", { class: "keys" }, button("Open it", () => openIdea(i)))))));
  const names = [...new Set([...state.builds.map((b) => b.slug), ...state.games.map((g) => g.name)])].filter((n) => !gone.has(n));
  if (!names.length) return page.append(empty("builder", "Your games show up here once you say yes to an idea.", button("Find a game to make", () => show("ideas"), "main"), button("I have an idea", () => ownIdea())));
  const called = (n) => state.builds.find((b) => b.slug === n)?.name || title(n);
  const now = [docView.game, state.settings.game].find((n) => names.includes(n)) || names[0], b = state.builds.find((x) => x.slug === now), game = state.games.find((g) => g.name === now);
  if (names.length > 1) page.append(pills(names.map((n) => [n, called(n)]), now, (n) => { docView.game = n; draw(); }));
  if (b) buildPage(page, b);
  else {
    const go = button("Build it in steps", () => busy(go, "Starting", async () => { await build(now, { do: "start" }); await refresh(); toast("They read what's there first, then plan the rest."); }), "main");
    page.append(el("div", { class: "row spread" }, el("h2", {}, called(now)), el("div", { class: "row" }, go, button("Play test it", () => send(`Have playtester play the game in games/${now}/ that's open in Studio, with the play bot and on a phone sized screen too. List what's broken, confusing or boring, worst first. Don't fix anything yet.`, "Play test " + called(now), "build").catch(cheer)),
      button("Make it better", () => send(`/polish Find why players would quit ${now}, what would bring them back and what they'd gladly pay for. Rank fixes by keeping players first.`, "Make " + called(now) + " better", "build").catch(cheer)), button("Scratch it", () => scratchIt(called(now)), "plainer"))));
  }
  if (b && tab.build !== "plan") return;
  const pics = state.review.filter((r) => r.path.startsWith(`games/${now}/`) && r.kind !== "clip" && r.status !== "rejected");
  if (pics.length) page.append(album(pics.slice(0, 8).map((r) => r.path), Math.max(pics.length - 8, 0)));
  if (game) await docs(page, "game:" + now, game.docs);
};

/** What you want every time, learned from the changes you asked for. */
function rulesBox() {
  const text = draft("rule", el("input", { type: "text", maxLength: 240, placeholder: "Menus always have a big X in the top right corner", "aria-label": "A rule for the crew" }));
  const about = draft("rule:about", pick([["everything", "Everything"], ["menus", "Menus"], ["models", "Models"], ["maps", "Maps"], ["effects", "Effects"], ["sound", "Sound"], ["code", "Code"], ["pictures", "Thumbnails"], ["ideas", "Ideas"]], "everything"));
  const add = el("button", { class: "main", type: "submit" }, "Add it");
  return el("section", {}, el("h2", {}, "Your rules"), el("p", { class: "soft" }, "When you ask for a change that counts next time too, they write it down here. Nothing gets a pass until the critic has checked it against every rule that fits."),
    el("form", { class: "one", onsubmit: (ev) => { ev.preventDefault(); busy(add, "Adding", async () => { await api("/api/rule", { text: text.value, about: about.value }); forget("rule"); await refresh(); }); } }, text, about, add),
    state.rules.length ? el("ul", { class: "keeps" }, ...state.rules.slice().reverse().map((r) => el("li", { class: r.on ? "" : "off" }, el("span", {}, r.text, el("small", {}, `${r.about === "everything" ? "Everything" : title(r.about)}, ${r.by === "you" ? "from you" : "they learned it from you"}${r.on ? "" : ", off"}`)),
      button(r.on ? "Turn off" : "Turn on", () => act("/api/rule", { switch: r.id }), "plainer"), button("Remove", () => act("/api/rule", { remove: r.id }), "plainer")))) : el("p", { class: "soft" }, "None yet."));
}

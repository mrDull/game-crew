"""Runs the crew's sessions, the job board and autopilot. server.py puts a web page on top."""
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

import desk
import engines
import peek
import policy
import studio
from desk import pitches
import builds
from store import APP, DATA, PICTURES, ROOT, UserError, load, made, save

WINDOWS = os.name == "nt"
STUDIO = studio.NAME
MODES = ("plan", "make", "build")
SELF_ADDED_LIMIT = 12     # jobs the lead can queue for itself per autopilot session
SNAPSHOT_HOURS = 6
MOST_AT_ONCE = 5
LONGEST = 2 * 3600        # a ChatGPT or Gemini job
LIMIT = re.compile(r"(usage|session|weekly|rate) limit|limit (will )?reset|quota|RESOURCE_EXHAUSTED", re.I)
SIGNED_OUT = re.compile(r"authenticat|\b401\b|OAuth|not (logged|signed) in|isn't signed in|log ?in again|/login|invalid api key|token (is |has )?(invalid|expired|revoked)|refresh token", re.I)

HELPER = """
You are {agent} on this crew. The lead gave you one job and is waiting for your report. The lead may be a different AI, and only sees your last message.
Do that job and nothing else. Nobody else is here to pass work to. If something needs the owner, ask, or say so in your report.
End with a short report: what you made and the exact file paths, what you checked, and anything that's still wrong.
"""

FREE_HAND = """
The owner turned approvals off, so nothing stops to check with them. Don't wait for permission to use a tool, install something, upload or insert a model.
Because nobody will catch a mistake: look before you delete or overwrite, back up a place before big changes, and stay on what was asked.
Publishing a game, posting, messaging people and spending Robux or money still need the owner to have asked for that exact thing.
"""

# What each mode can do without asking. Anything else needs the owner.
READ_STUDIO = ["list_roblox_studios", "get_studio_state", "search_game_tree", "inspect_instance",
               "script_read", "script_search", "script_grep", "get_console_output", "screen_capture",
               "http_get", "skill", "list_roblox_skills", "get_roblox_skill", "get_best_practices", "list_place", "list_plugin_guis",
               "list_plugin_actions", "capture_plugin_gui", "video_capture", "search_asset", "wait_job_finished"]
EDIT_STUDIO = ["multi_edit", "execute_luau", "open_place", "store_image", "start_stop_play",
               "character_navigation", "user_keyboard_input", "user_mouse_input", "save_place"]
ALLOW = {}
ALLOW["plan"] = ["Read", "Glob", "Grep", "WebSearch", "WebFetch", "Skill", "Agent", "Task", "TodoWrite",
                 "Edit(reports/**)", "Edit(games/**)", "Edit(playbook/lessons.md)",
                 "Bash(python tools/trends.py *)", "Bash(python tools/liveops.py *)",
                 "Bash(python tools/skill.py *)", "Bash(python tools/brain.py *)", "Bash(python tools/ideas.py *)", "Bash(python tools/plan.py *)", "Bash(python tools/play.py *)", "Bash(python tools/rules.py *)", "Bash(python tools/assets.py *)", "Bash(python tools/style.py *)", "Bash(python tools/stock.py *)", "Bash(python tools/refs.py *)", "Bash(python tools/watch.py *)", "Bash(python tools/study.py *)", "Bash(python tools/score.py *)", "Bash(python tools/learn.py *)", "Bash(python tools/check_model.py *)", "Bash(python tools/job.py *)"]
ALLOW["make"] = ALLOW["plan"] + ["Edit(library/**)", "Bash(python tools/blender.py *)", "Bash(python tools/clip.py *)", "Bash(python tools/add_pack.py *)"]
ALLOW["build"] = ALLOW["make"] + [f"mcp__{STUDIO}__{t}" for t in EDIT_STUDIO]
for mode in MODES:
    ALLOW[mode] = ALLOW[mode] + [f"mcp__{STUDIO}__{t}" for t in READ_STUDIO]
ALWAYS_ASK = [f"mcp__{STUDIO}__insert_asset", f"mcp__{STUDIO}__upload_image", f"mcp__{STUDIO}__open_cloud_invoke", f"mcp__{STUDIO}__close_place",
              f"mcp__{STUDIO}__open_plugin", f"mcp__{STUDIO}__submit_feedback", f"mcp__{STUDIO}__create_skill", f"mcp__{STUDIO}__edit_skill", "mcp__meshy",
              "Bash(python tools/upload_model.py *)"]
# On Windows, Claude Code can run commands through PowerShell instead of Bash.
for rules in (*ALLOW.values(), ALWAYS_ASK):
    rules += [r.replace("Bash(", "PowerShell(", 1) for r in rules if r.startswith("Bash(")]


def describe(name, args):
    short = name.split("__")[-1]
    if args.get("command"):  # leave off the shell that gets wrapped around it
        args = {**args, "command": re.sub(r"""^\S*(?:sh|powershell(?:\.exe)?"?|pwsh(?:\.exe)?"?) .*?-(?:l?c|Command) (['"]?)(.*)\1$""", r"\2", str(args["command"]), flags=re.S | re.I)}
    target = (args.get("command") or args.get("file_path") or ", ".join(map(str, args.get("paths") or [])) or args.get("path") or args.get("query")
              or args.get("url") or args.get("pattern") or args.get("prompt") or args.get("skill") or "")
    label = {"Bash": "Run", "PowerShell": "Run", "Read": "Read", "Write": "Write", "Edit": "Edit", "WebSearch": "Search",
             "WebFetch": "Open", "Grep": "Look for", "Glob": "Find files"}.get(name, short.replace("_", " ").capitalize())
    target = str(target).replace(str(ROOT) + os.sep, "").replace("\n", " ")
    return f"{label} {target}".strip()[:180]


LINK = re.compile(r"https://(?:[\w-]+\.)*(?:youtube\.com|youtu\.be|tiktok\.com|twitch\.tv|medal\.tv|streamable\.com|vimeo\.com|x\.com|twitter\.com)/[^\s<>\"')]+", re.I)


def pictures(shots):
    """What to tell the crew about the pictures and videos that came along."""
    films = [s for s in shots if s.endswith((".mp4", ".mov", ".webm"))]
    still = [s for s in shots if s not in films]
    return (("\n\nThe owner attached pictures. Open each one with Read before you start:\n" + "\n".join(f"- data/shots/{s}" for s in still)) if still else "") + (
        ("\n\nThe owner attached videos. Watch each one before you start, following `playbook/watching.md`:\n" + "\n".join(f"- `python tools/watch.py data/shots/{s}`" for s in films)) if films else "")


def links(text):
    """Video links only help if somebody really watches them."""
    found = [] if text.startswith("/watch") else list(dict.fromkeys(u.rstrip(".,!?;") for u in LINK.findall(text)))[:4]
    return ("\n\nThere are video links in that. Watch each one before you start, following `playbook/watching.md`:\n" + "\n".join(f"- `python tools/watch.py {u}`" for u in found if not re.search(r"[`$;&|\\]", u))) if found else ""


class Run:
    def __init__(self, key, mode, session=None, job=None, engine="claude"):
        self.key, self.mode, self.session, self.job, self.engine = key, mode, session, job, engine
        self.began, self.handed = time.time(), False
        self.parent, self.agent, self.model, self.extra, self.done = None, "", "", 0.0, threading.Event()
        self.proc = None
        self.stopping = self.pausing = False
        self.working = {}
        self.last, self.error, self.cost, self.finished = "", "", 0.0, False
        self.had, self.looked, self.showed = made(), 0.0, []
        self.ideas = json.dumps(pitches())
        self.touched = self.judged = 0.0  # when somebody last changed the place, and when the critic last looked
        self.nags = self.painted = 0
        self.text = ""


class Crew:
    def __init__(self, ask_url):
        DATA.mkdir(exist_ok=True)
        (ROOT / "reports").mkdir(exist_ok=True)
        self.lock = threading.Condition(threading.RLock())
        self.ask_url, self.ask_key = ask_url, secrets.token_urlsafe(24)
        self.events, self.runs, self.waiting, self.grants = [], {}, {}, []
        self.connected, self.session, self.plans = None, None, load(DATA / "plan.json", {})
        if "used" in self.plans:
            self.plans = {"claude": self.plans}
        self.tired = {}  # plans that ran out, and when to try them again
        self.dry = 0  # when ChatGPT can paint again
        self.refused = set()  # sign-ins that turned out not to work
        self.jobs = load(DATA / "jobs.json", [])
        self.ledger = load(DATA / "ledger.json", [])
        self.auto = {"hours": 8, "budget": 20, "per_job": 4, "lanes": 2, "self_queue": True, "place": "",
                     **load(DATA / "auto.json", {}), "on": False, "until": 0, "spent": 0.0, "added": 0,
                     "fails": 0, "paused": 0, "note": ""}
        self.watched = 0  # goes up while a page is open
        self.snapping, self.awake = False, None
        for job in self.jobs:
            if job["status"] == "working":
                job.update(status="failed", result="The app closed while this was running. Run it again to pick it back up.")
        self.log = DATA / "chat.jsonl"
        for line in self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            event["n"] = len(self.events)
            self.events.append(event)
            if event.get("session"):
                self.session = {"engine": event.get("engine", "claude"), "id": event["session"]}
        threading.Thread(target=self.loop, daemon=True).start()

    # events ---------------------------------------------------------------------

    def emit(self, kind, run="chat", keep=False, **fields):
        helper = self.runs.get(run)
        if helper and helper.parent:  # a helper shows up as that crew member at work, not as a second chat
            if kind != "step":
                return
            run, fields["agent"] = helper.parent.key, helper.agent
        with self.lock:
            event = {"kind": kind, "run": run, "t": int(time.time()), **fields, "n": len(self.events)}
            self.events.append(event)
            if keep and run == "chat":
                with open(self.log, "a", encoding="utf-8") as f:
                    f.write(json.dumps(event) + "\n")
            self.lock.notify_all()

    def since(self, n, wait=20):
        end = time.time() + wait
        with self.lock:
            while len(self.events) <= n and time.time() < end:
                self.lock.wait(max(end - time.time(), 0.01))
            return self.events[n:]

    def changed(self):
        save(DATA / "jobs.json", self.jobs)
        self.emit("board", run="")

    # sessions ---------------------------------------------------------------------

    def room(self, mode):
        """One session changes Studio at a time. Others can research and make models alongside it."""
        return not (mode == "build" and any(r.mode == "build" for r in self.runs.values() if not r.parent))

    def pick(self, wanted=""):
        """Whose turn it is. If that plan ran out and the owner allows it, the next one that's set up."""
        wants, now = desk.settings(), time.time()
        first = wanted or wants["engine"]
        if not wanted and not engines.find(first):  # nothing chosen yet, so use what's here
            first = next((e for e in engines.NAMES if engines.find(e)), first)
        if (self.tired.get(first, 0) > now or first in self.refused) and wants["relay"]:
            return next((e for e in engines.NAMES if e not in self.refused and self.tired.get(e, 0) <= now and engines.look(e)["ok"]), first)
        return first

    def rules(self, run):
        allow, ask = ALLOW[run.mode], ALWAYS_ASK
        if desk.settings()["trust"] == "ask":  # looking is free, every change waits for a yes
            looking = {f"mcp__{STUDIO}__{t}" for t in READ_STUDIO}
            changes = [r for r in allow if r not in looking and (r.startswith("mcp__") or "(" in r)]
            allow, ask = [r for r in allow if r not in changes], ask + changes
        return allow, ask

    def studio_tools(self):
        return {t.split("__")[-1] for t in ALLOW["build"] + ALWAYS_ASK if t.startswith(f"mcp__{STUDIO}__")}

    def finished(self, run):
        """What's left before this counts as done, in words for the lead. None when there's nothing."""
        if not desk.settings()["gate"] or run.parent or run.stopping or run.pausing:
            return None
        new, back = desk.unjudged(run.had)
        out = []
        old = [(p, o) for p, o in desk.repeats() if o.get("t", 0) < run.began] if json.dumps(pitches()) != run.ideas else []
        if old:
            out.append("The owner already answered these, so the app won't show them: " + "; ".join(f"{p['name']} is too close to {o['name']} ({desk.SAID.get(o['status'], 'pitched before')})" for p, o in old)
                       + ". Changing the name or the theme isn't enough. Have designer bring different ideas, following `playbook/ideas.md`, and save the round again.")
        if back:
            out.append("The critic sent these back and they haven't been fixed: " + "; ".join(f"{p} got {r['score']} ({r['fix'][:160]})" for p, r in back[:6]) + ". Give each one back to whoever made it with that note, then have the critic score it again.")
        if new:
            out.append(f"Nobody has judged {len(new)} new pieces: {', '.join(new[:10])}{' and more' if len(new) > 10 else ''}. Send them to critic with the style page and what they have to match. Pictures only used while working belong in a `before`, `board` or `reference` folder.")
        if run.touched > run.judged:
            out.append("The place in Studio changed and the critic hasn't seen it. Have builder save pictures of what changed to `games/<slug>/look/`, then send them to critic.")
        return "Not finished yet. " + " ".join(out) if out else None

    def hook(self, key, body):
        """Claude Code tells us before a tool runs and before it stops."""
        run, helper = self.runs.get(key), body.get("agent_id")
        tool, args = str(body.get("tool_name")), body.get("tool_input") or {}
        if body.get("hook_event_name") == "Stop":
            why = self.finished(run) if run and run.nags < 5 else None
            if why:
                run.nags += 1
                self.emit("step", run.key, agent="lead", text="Not done yet, the critic has to pass it")
                return {"decision": "block", "reason": why}
            return {}
        code, wrong = policy.from_file(args) if tool.endswith("__execute_luau") else (None, None)
        args = code or args
        if wrong or policy.studio_ai(tool):
            why = wrong or policy.studio_ai(tool)
        elif run and run.parent:
            why = self.locked(run, run.agent, tool, args)
        elif helper:
            why = "Only the critic scores work." if policy.scoring(args) and body.get("agent_type") != "critic" else self.locked(run, body.get("agent_type"), tool, args)
        else:
            why = policy.not_the_leads(tool, args)
            if not why and tool in ("Agent", "Task") and args.get("prompt"):  # crew members start blank, so this is how they know
                known = self.memory(run, str(args.get("subagent_type") or ""), args["prompt"])
                code = {**args, "prompt": args["prompt"] + "\n\n" + known} if known else None
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}} if why else {"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": code}} if code else {}

    def locked(self, run, who, tool, args):
        """Pictures come first. Why this can't touch Studio yet, or None."""
        run = run and (run.parent or run)
        wants = desk.settings()
        if not run or run.mode != "build" or who not in ("builder", "modeler", "ui-artist", "vfx-artist") or not wants["gate"] or wants["trust"] == "danger":
            return None
        if not tool.startswith("mcp__") or tool.split("__")[-1] not in policy.MAKERS:
            return None
        if tool.endswith("__execute_luau") and not policy.changes(args):
            return None  # only looking around or measuring
        if run.job and run.job.get("build"):  # the build asked the owner already
            b = builds.get(run.job["build"]) or {}
            return None if "pictures" in b.get("yes", []) else "The owner hasn't said yes to the pictures yet, so nothing goes into Studio."
        waiting = desk.board_waiting()
        how = "The lead asks with a question that has the header `Pictures` and the choices `Yes, build it` and `Change something`, and names the files."
        if waiting:
            return f"The owner hasn't said yes to these pictures yet: {', '.join(waiting[:6])}. Nothing goes into Studio before that. {how}"
        big = re.match(r"/(build|menus|restyle|map)\b", run.text)
        if big and not desk.board_yes():
            return f"This is a big change, so it starts with pictures the owner says yes to. art-director writes `style.json`, builder makes the room with `blender/mockup.py`, ui-artist makes the screen with `blender/uikit.py screen`. They go in `games/<slug>/board/`. {how}"
        return None

    def changed_place(self, run, who, tool):
        if who in ("builder", "ui-artist", "modeler", "vfx-artist", "animator") and tool.startswith("mcp__") and tool.split("__")[-1] in policy.MAKERS:
            (run.parent or run).touched = time.time()

    def judge(self, key, tool, args):
        """ChatGPT and Gemini check here first. Claude Code follows the same rules by itself."""
        run = self.runs.get(key)
        code, wrong = policy.from_file(args) if tool.endswith("__execute_luau") else (None, None)
        args = code or args
        if wrong or policy.studio_ai(tool):
            return {"behavior": "deny", "message": wrong or policy.studio_ai(tool)}
        if run and run.agent and run.agent != "critic" and policy.scoring(args):
            return {"behavior": "deny", "message": "Only the critic scores work."}
        if run and run.engine != "claude":
            why = self.locked(run, run.agent, tool, args) if run.agent else policy.not_the_leads(tool, args)
            for path in (args.get("paths") or []) if tool == "Edit" and not run.agent else []:
                why = why or policy.not_the_leads(tool, {"file_path": path})
            if why:
                return {"behavior": "deny", "message": why.replace("with the Agent tool", "with the `hand_off` tool")}
        if run:
            self.changed_place(run, run.agent, tool)
        if run and policy.fine(tool, args, *self.rules(run)):
            return {"behavior": "allow", "updatedInput": args}
        return self.ask(key, tool, args)

    def game_of(self, run, text=""):
        """Which game a run is about, so it gets that game's facts."""
        run = run and (run.parent or run)
        if run and run.job and run.job.get("build"):
            return run.job["build"]
        slugs = {b["slug"] for b in builds.every()}
        named = [m for m in re.findall(r"games/([a-z0-9][a-z0-9\-]*)", f"{text} {run.text if run else ''}") if m in slugs]
        return named[0] if named else desk.settings()["game"] if desk.settings()["game"] in slugs else ""

    def memory(self, run, agent="", text=""):
        """What nobody may forget: the game's facts, the owner's own words, their rules, and ideas they already answered."""
        return "\n".join(t for t in (builds.remember(self.game_of(run, text)), desk.rules_text(agent), desk.past() if agent in ("designer", "trend-scout", "critic") else "") if t)

    def words(self, run):
        """What it's told before it starts."""
        if run.parent:
            card = re.sub(r"\A---.*?\n---\n", "", (ROOT / ".claude" / "agents" / f"{run.agent}.md").read_text(encoding="utf-8"), flags=re.S)
            return "\n".join([card, (APP / "brief" / f"{run.mode}.md").read_text(encoding="utf-8"), HELPER.format(agent=run.agent), desk.learned(run.agent), FREE_HAND if desk.settings()["trust"] == "danger" else "", desk.taste(), self.memory(run, run.agent)])
        out = [(APP / "brief" / f"{name}.md").read_text(encoding="utf-8")
               for name in ("lead", run.mode, *(["autopilot"] if run.job else []))]
        if run.job and run.mode == "build":
            spot = run.job.get("build") and builds.place(run.job["build"])
            out.append(f"The only place you may change is: {spot or self.auto['place']}\nIf a different place is open, " + ("close it only if it has no unsaved work, then open this one. Otherwise stop and say so.\n" if spot else "stop and say so.\n"))
        out.append(desk.learned())
        if desk.settings()["trust"] == "danger":
            out.append(FREE_HAND)
        away = self.elsewhere(run.engine)
        if away and run.engine != "claude":
            out.append("Your crew are real, separate workers. Start them with the `hand_off` tool: " + ", ".join(sorted(away)) + ". Put everything they need in the job, because they can't see this chat. "
                       "Up to four at once when their jobs don't depend on each other, and only one at a time in Studio. Read the report and look at what they made before you go on.\n")
        elif away:
            out.append("These crew members run on a different AI today: " + ", ".join(sorted(away)) + ". Never do their part yourself and never start them any other way. "
                       "Give them work with the `hand_off` tool, with everything they need in the job, because they can't see this chat. Read their report and check what they made before you go on.\n")
        return "\n".join([*out, desk.taste(), desk.past(), self.memory(run)])

    def elsewhere(self, engine):
        """Crew members the owner put on a certain AI, as {name: (ai, model)}. Only counts AIs that are set up."""
        out = {} if engine == "claude" else {f.stem: (engine, "") for f in (ROOT / ".claude" / "agents").glob("*.md")}
        for agent, pick in desk.settings()["crew"].items():
            who, _, model = pick.partition(":")
            if (who != engine or model) and engines.find(who) and who not in self.refused:
                out[agent] = (who, model)
        # Someone who didn't make it should judge it, and a different AI doesn't share the maker's blind spots.
        if desk.settings()["second"] and "critic" not in desk.settings()["crew"]:
            other = next((e for e in engines.NAMES if e != engine and e not in self.refused and self.tired.get(e, 0) <= time.time() and engines.signed_in(e)), None)
            if other:
                out["critic"] = (other, "")
        return out

    def hand_off(self, key, jobs):
        """Several helpers at once. The lead gets every report when the last one is in."""
        jobs = [j for j in jobs if isinstance(j, dict)][:4] if isinstance(jobs, list) else []
        if not jobs:
            return {"text": "Say who does what in `jobs`.", "bad": True}
        back = [None] * len(jobs)

        def go(i):
            back[i] = self.helper(key, jobs[i])
        crew = [threading.Thread(target=go, args=(i,), daemon=True) for i in range(len(jobs))]
        for t in crew:
            t.start()
        for t in crew:
            t.join()
        back = [b or {"text": "Something went wrong with that one.", "bad": True} for b in back]
        return {"text": "\n\n".join(f"## {j.get('agent')}{' (this one FAILED, their part is not done)' if b.get('bad') else ''}\n\n{b['text']}" for j, b in zip(jobs, back)), "bad": all(b.get("bad") for b in back)}

    def draw(self, key, body):
        """A picture by ChatGPT, for whoever on the crew asked."""
        run, prompt = self.runs.get(key), str(body.get("prompt") or "").strip()[:6000]
        if not run or run.stopping:
            return {"text": "This run already ended.", "bad": True}
        owner, save_as = run.parent or run, str(body.get("save") or "").replace("\\", "/")
        target = (ROOT / save_as).resolve()
        if not prompt or target.suffix.lower() != ".png" or not any(policy.within(target, f"{d}/**") for d in ("games", "library", "reports")):
            return {"text": "Say what to paint, and save it as a .png inside games, library or reports.", "bad": True}
        words = prompt + ("\n\nOne thing, centered, whole, nothing cut off, on a transparent background with no shadow, glow or floor. Only if you can't do transparent: one flat background color, exactly #FF00FF, and none of that color in the thing itself."
                          if body.get("clear") else "") + "\n\nNo writing, logos or watermarks, unless asked for above. Nothing from another game, film or brand."
        if not engines.find("chatgpt") or not engines.signed_in("chatgpt") or max(self.tired.get("chatgpt", 0), self.dry) > time.time():
            note = target.with_suffix(".txt")
            note.parent.mkdir(parents=True, exist_ok=True)
            note.write_text(words, encoding="utf-8")
            return {"text": f"ChatGPT isn't ready on this computer, so nothing was painted. The words are saved in {note.relative_to(ROOT).as_posix()}. The owner can paste them into ChatGPT and drop the picture in the chat. Go on without it, and use the mockup for now.", "bad": True}
        if owner.painted >= 12:
            return {"text": "That's 12 pictures in one go, which is plenty. Work with the ones you have.", "bad": True}
        owner.painted += 1
        looks = [p for p in ((ROOT / str(x)).resolve() for x in (body.get("pictures") or [])[:4]) if p.is_file() and policy.within(p, "**") and p.suffix.lower() in PICTURES]

        class Desk:
            stopping, proc = False, None
        try:
            painter = engines.Painter(Desk())
            data = painter.paint(words, looks)
        except (UserError, OSError, KeyError, TypeError) as err:
            if LIMIT.search(str(err)):
                self.dry = time.time() + 1800
            return {"text": f"No picture: {err}", "bad": True}
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        said = f"Saved {save_as}. Open it and look before you use it."
        if body.get("clear") and not painter.clear:
            done = subprocess.run([sys.executable, str(ROOT / "tools" / "blender.py"), str(ROOT / "blender" / "uikit.py"), "cut", str(target)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", **studio.HIDDEN)
            said = f"Saved {save_as[:-4]}_cut.png with the background cut out. Open it and look at the edges before you use it." if done.returncode == 0 else said + " Cutting out the background failed, so it's still pink. Run blender/uikit.py cut on it."
        self.look(owner)
        return {"text": said}

    def helper(self, key, body):
        """Runs one crew member on their own AI and waits for the report."""
        parent, agent, text = self.runs.get(key), str(body.get("agent") or "").strip().lower(), str(body.get("job") or "").strip()[:20_000]
        if not parent or parent.parent or parent.stopping:
            return {"text": "That can't be handed off from here. Do it yourself.", "bad": True}
        away = self.elsewhere(parent.engine)
        if agent not in away or not text:
            return {"text": f"Hand off only to {', '.join(sorted(away)) or 'nobody right now'}, and say what the job is.", "bad": True}
        engine, model = away[agent]
        tried, call, good = set(), uuid.uuid4().hex[:8], False
        self.emit("start", parent.key, keep=True, agent=agent, job=str(body.get("title") or text)[:140], id=call, ai=engine)
        try:
            while True:
                tried.add(engine)
                run = Run(uuid.uuid4().hex[:8], parent.mode, None, parent.job, engine)
                run.parent, run.agent, run.model = parent, agent, model
                try:
                    self.launch(run, text)
                except (UserError, OSError) as err:
                    return {"text": str(err), "bad": True}
                run.done.wait()
                parent.extra += run.cost
                if parent.stopping:
                    return {"text": "Stopped.", "bad": True}
                if not run.error:
                    good = True
                    if agent == "critic":
                        parent.judged = time.time()
                    return {"text": run.last or "They finished but didn't write a report. Check the files."}
                spare = next((e for e in (parent.engine, *engines.NAMES) if e not in tried and e not in self.refused and self.tired.get(e, 0) <= time.time() and engines.look(e)["ok"]), None)
                if not (run.handed and spare and desk.settings()["relay"]):
                    return {"text": f"{agent} couldn't finish: {run.error}", "bad": True}
                engine, model = spare, ""
        finally:
            self.emit("finish", parent.key, keep=True, agent=agent, id=call, failed=not good)

    def launch(self, run, text, label=""):
        run.text = run.text or text
        how = engines.find(run.engine)
        if not how:
            raise UserError(f"{engines.NAMES[run.engine]} isn't set up on this computer yet. Open Settings to add it.")
        run.peek = peek.Beside(run.parent.peek, run.agent) if run.parent else peek.Peek(run.key, label or (run.job or {}).get("label") or text, run.engine, run.mode)
        run.peek.note("told", "lead", self.words(run) + (engines.ALONE.format(root=ROOT) if run.engine != "claude" else ""))
        run.peek.note("prompt", "lead", engines.spell_out(text), by="lead" if run.parent else "you", ai=run.engine)
        if run.engine != "claude":
            self.runs[run.key] = run
            threading.Thread(target=self.drive, args=(run, text), daemon=True).start()
            return
        exe = how[0]
        tag = DATA / f"run-{run.key}"
        settings, config, brief = Path(f"{tag}-settings.json"), Path(f"{tag}-mcp.json"), Path(f"{tag}-brief.md")
        wants = desk.settings()
        allow, ask = self.rules(run)
        save(settings, {"showThinkingSummaries": True, "permissions": {"defaultMode": "default", "allow": [*allow, "mcp__owner__hand_off", "mcp__owner__draw"], "ask": ask,
                                                                                    "deny": [f"mcp__{STUDIO}__{t}" for t in policy.STUDIO_AI] + [f"{t}({a})" for a in ([] if run.parent else self.elsewhere("claude")) for t in ("Agent", "Task")]},
                        **({"hooks": {"PreToolUse": [{"matcher": "mcp__.*__execute_luau|" + policy.AI_TOOLS, "hooks": [
                            {"type": "http", "url": self.ask_url + "/lead", "headers": {"X-Ask-Key": self.ask_key, "X-Run": run.key}, "timeout": 10}]}]}} if run.parent else {"hooks": {"PreToolUse": [{"matcher": policy.LEAD_TOOLS, "hooks": [
                            {"type": "http", "url": self.ask_url + "/lead", "headers": {"X-Ask-Key": self.ask_key, "X-Run": run.key}, "timeout": 10}]}],
                            "Stop": [{"hooks": [{"type": "http", "url": self.ask_url + "/lead", "headers": {"X-Ask-Key": self.ask_key, "X-Run": run.key}, "timeout": 20}]}]}})})
        studio_server = studio.server()
        save(config, {"mcpServers": {**({STUDIO: studio_server} if studio_server else {}), "owner": {
            "type": "stdio", "command": sys.executable, "args": [str(APP / "approve.py")],
            "env": {"STUDIO_ASK_URL": self.ask_url, "STUDIO_ASK_KEY": self.ask_key, "STUDIO_RUN": run.key}}}})
        brief.write_text(self.words(run), encoding="utf-8")
        args = [exe, "-p", "--output-format", "stream-json", "--verbose", "--settings", str(settings),
                "--mcp-config", str(config), "--permission-prompt-tool", "mcp__owner__approve",
                "--append-system-prompt-file", str(brief), *engines.extras(exe)]
        for flag, value in (("model", run.model or wants["model"]), ("effort", wants["effort"])):
            if value:
                args += [f"--{flag}", value]
        if run.session:
            args += ["--resume", run.session]
        if run.job:
            # Resumed sessions count their earlier spending too, so the cap moves up with it.
            args += ["--max-budget-usd", f"{self.per_job(run) / 2 if run.parent else run.job.get('cost', 0) + self.per_job(run):.2f}"]
        extra = {"creationflags": subprocess.CREATE_NO_WINDOW} if WINDOWS else {"start_new_session": True}
        self.runs[run.key] = run
        run.proc = subprocess.Popen(args, cwd=ROOT, env={**os.environ, "MCP_TOOL_TIMEOUT": str(12 * 3600 * 1000)},
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    text=True, encoding="utf-8", errors="replace", **extra)
        threading.Thread(target=self.follow, args=(run, text, (settings, config, brief)), daemon=True).start()
        if run.parent and (run.parent.stopping or run.parent.key not in self.runs):  # stopped while this one was starting
            self.stop(run.key)

    def per_job(self, run):
        """A step of a whole game needs more room than a small job."""
        return max(self.auto["per_job"], 15) if run.job.get("build") else self.auto["per_job"]

    def drive(self, run, text):
        """Runs ChatGPT or Gemini."""
        work = None
        try:
            work = engines.OTHERS[run.engine](self, run, text, self.words(run))
            work.go()
            while run.nags < 3 and (why := self.finished(run)):  # not until the critic is happy
                run.nags += 1
                self.emit("step", run.key, agent="lead", text="Not done yet, the critic has to pass it")
                self.kill(run)
                run.proc.wait()
                work = engines.OTHERS[run.engine](self, run, why, self.words(run))
                work.go()
            run.finished = True
        except (UserError, OSError, KeyError, TypeError) as err:
            if not run.stopping:
                run.error = str(err) if isinstance(err, UserError) else f"{engines.NAMES[run.engine]} sent something unexpected: {err}"
        if work:
            work.be("lead")
        self.look(run, True)
        if run.proc:
            self.kill(run)
            run.proc.wait()
        self.over(run)

    def follow(self, run, text, files):
        errors = []
        drain = threading.Thread(target=lambda: errors.extend(run.proc.stderr), daemon=True)
        drain.start()
        try:
            # The message goes in through stdin so nothing in it can be read as a command line.
            run.proc.stdin.write(text)
            run.proc.stdin.close()
        except OSError:
            pass
        for line in run.proc.stdout:
            try:
                message = json.loads(line)
            except ValueError:
                continue
            try:
                self.read(run, message)
            except (KeyError, TypeError, AttributeError):
                continue  # a message shape we don't know
        self.look(run, True)
        code = run.proc.wait()
        drain.join(2)
        for f in files:
            f.unlink(missing_ok=True)
        if not run.error and (code or not run.finished) and not run.stopping:
            run.error = "".join(errors).strip()[-600:] or "Claude Code quit early. Run claude in a terminal here to check you're signed in."
        self.over(run)

    def over(self, run):
        for ask in [a for a, w in list(self.waiting.items()) if w["run"] is run]:
            self.answer(ask, False, "The run ended.")
        out = bool(run.error and LIMIT.search(run.error))
        locked = bool(run.error and not out and SIGNED_OUT.search(run.error))
        if locked:
            self.refused.add(run.engine)
            name = engines.NAMES[run.engine]
            run.error = f"{name} turned down your sign-in, so nothing ran. Open Settings and press Sign in next to {name}."
        elif not run.error and not run.stopping:
            self.refused.discard(run.engine)
        run.handed = out or locked
        run.peek.note("end", "lead", run.error or ("Stopped." if run.stopping else "Finished."), bad=bool(run.error))
        if out:
            resets = (self.plans.get(run.engine) or {}).get("resets") or 0
            self.tired[run.engine] = resets if time.time() < resets < time.time() + 7 * 86400 else time.time() + 1800
        with self.lock:
            self.runs.pop(run.key, None)
        for other in [r for r in list(self.runs.values()) if r.parent is run]:
            self.stop(other.key)
        if run.parent:
            run.done.set()
        elif run.job:
            self.settle(run)
        else:
            if re.search(r"No conversation found|no rollout found|(thread|session) not found", run.error, re.I):
                self.session, run.error = None, "That conversation is gone. Send it again to start a new one."
            if run.stopping:
                self.emit("note", keep=True, text="Stopped.")
            elif run.error:
                other = self.pick() if run.handed else run.engine
                self.emit("error", keep=True, text=run.error + (f"\n\nSend it again and {engines.NAMES[other]} takes over." if other != run.engine else ""))
            self.emit("status", running=False)

    def read(self, run, m):
        kind, chat = m.get("type"), not run.job
        if kind == "system":
            if m.get("subtype") == "init":
                run.session = m.get("session_id")
                servers = {s.get("name"): s.get("status") for s in m.get("mcp_servers", [])}
                self.connected = servers.get(STUDIO) == "connected"
                if chat and not run.parent:
                    self.session = {"engine": "claude", "id": run.session}
                self.emit("session", run.key, keep=True, session=run.session, engine="claude", studio=self.connected)
            elif m.get("subtype") == "task_notification":
                self.done(run, m.get("tool_use_id"))
        elif kind == "assistant":
            parent = m.get("parent_tool_use_id")
            who = run.working.get(parent, "crew") if parent else "lead"
            for block in m["message"].get("content", []):
                if block.get("type") == "thinking":
                    run.peek.note("think", who, block.get("thinking") or "")
                elif block.get("type") == "text":
                    run.peek.note("say", who, block["text"])
                if block.get("type") == "text" and not parent and block["text"].strip():
                    run.last = block["text"].strip()
                    self.emit("lead", run.key, keep=True, text=run.last)
                elif block.get("type") == "tool_use":
                    name, args = block.get("name", ""), block.get("input") or {}
                    if name in ("Agent", "Task"):
                        agent = args.get("subagent_type") or "crew"
                        run.working[block["id"]] = agent
                        self.emit("start", run.key, keep=True, agent=agent, job=args.get("description") or "", id=block["id"])
                        run.peek.calls[block["id"]] = (agent, "Finished")
                        run.peek.note("prompt", agent, args.get("prompt") or "", by=who)
                    elif name != "AskUserQuestion":
                        self.emit("step", run.key, agent=who, text=describe(name, args))
                        run.peek.did(block["id"], who, describe(name, args), args)
                        self.changed_place(run, who, name)
        elif kind == "user":
            content = m["message"].get("content")
            for block in content if isinstance(content, list) else []:
                receipt = "launched successfully" in json.dumps(block.get("content"))[:200].lower()
                if block.get("type") == "tool_result" and not receipt:
                    run.peek.got(block.get("tool_use_id"), block.get("content"), block.get("is_error"))
                # A background agent answers right away with a receipt. It isn't done yet.
                if block.get("type") == "tool_result" and "launched" not in json.dumps(block.get("content"))[:200].lower():
                    self.done(run, block.get("tool_use_id"), block.get("is_error"))
            self.look(run)
        elif kind == "rate_limit_event":
            self.usage(m.get("rate_limit_info") or {})
        elif kind == "result":
            run.finished = True
            run.cost = float(m.get("total_cost_usd") or 0)
            run.error = ""
            if m.get("subtype") == "error_max_budget_usd":
                run.error = "Hit its spending cap before finishing."
            elif m.get("is_error"):
                run.error = str(m.get("result") or "The run failed.")[:600]

    def usage(self, info, engine="claude"):
        """How much of a plan is left, when it says."""
        used = info.get("utilization")
        if isinstance(used, (int, float)) and not isinstance(used, bool):
            used = round(used * 100 if used <= 1 else used)
        else:
            used = None
        resets = info.get("resetsAt")
        self.plans[engine] = {"used": used, "status": str(info.get("status") or ""), "window": str(info.get("rateLimitType") or ""),
                     "resets": resets if isinstance(resets, (int, float)) else 0, "t": int(time.time())}
        save(DATA / "plan.json", self.plans)
        self.emit("board", run="")

    def look(self, run, final=False):
        """Shows pictures as they're made, and everything else once the run ends."""
        if run.parent:
            return self.look(run.parent)
        now = time.time()
        if not final and now - run.looked < 2:
            return
        run.looked, have = now, made()
        fresh = [f for f, at in have.items() if at > run.had.get(f, 0) and (final or now - at > 1)]
        pictures = [f for f in fresh if Path(f).suffix.lower() in PICTURES]
        files = [f for f in fresh if f not in pictures] if final else []
        for f in pictures + files:
            run.had[f] = have[f]
        run.showed += [f for f in pictures + files if f not in run.showed]
        if run.job:
            return
        if pictures:
            self.emit("show", keep=True, files=pictures[:12], more=max(len(pictures) - 12, 0))
        if final:
            old = [p["name"] for p, _ in desk.repeats()]
            ideas = [p for p in pitches() if p["name"] not in old]
            if ideas and json.dumps(ideas) != run.ideas:
                self.emit("pitches", keep=True, ideas=[{**i, "id": desk.key_of(i)} for i in ideas])
            if files:
                self.emit("made", keep=True, files=files[:12])

    def done(self, run, call, failed=False):
        agent = run.working.pop(call, None)
        if agent == "critic" and not failed:
            run.judged = time.time()
        if agent:
            self.emit("finish", run.key, keep=True, agent=agent, id=call, failed=bool(failed))

    def recap(self):
        """What was said so far, for when a different AI picks up the chat."""
        said = [f"{'Owner' if e['kind'] == 'you' else 'Crew'}: {e['text'][:1500]}" for e in self.events[self.fresh():] if e["run"] == "chat" and e["kind"] in ("you", "lead")][-12:]
        return "You're picking up a chat that another AI was having with the owner. This is the end of it:\n\n" + "\n\n".join(said) + "\n\nThe owner's next message:\n\n" if said else ""

    def fresh(self):
        return max((e["n"] for e in self.events if e["kind"] == "cleared"), default=0)

    def send(self, text, mode, label="", shots=(), engine=""):
        said = text
        if re.match(r"\W*(yes|yep|yeah|yea|ok|okay|perfect|looks (good|great)|love it|approved|build it|go ahead|do it)\b(?!.*\b(but|except|change|instead|not)\b)", text, re.I | re.S) and len(text) < 200 and desk.board_waiting():
            desk.board_ok()  # said it in the chat instead of pressing the button
        with self.lock:
            if "chat" in self.runs:
                raise UserError("The crew is still working. Stop them first, or wait.")
            if not self.room(mode):
                raise UserError("Another job is changing your game right now. Wait for it to finish.")
            engine, session = self.pick(engine), self.session
            text += links(text) + (pictures(shots) if shots else "")
            if session and session["engine"] != engine:
                text, session = self.recap() + text, None
            self.launch(Run("chat", mode, session and session["id"], engine=engine), text, label or said)
            # Still holding the lock, so a run that ends instantly can't announce it first.
            self.emit("you", keep=True, text=label or said, mode=mode, shots=list(shots), engine=engine)
            self.emit("status", running=True)
        builds.heard(said, desk.settings()["game"] if builds.HOME.exists() and re.fullmatch(r"[a-z0-9][a-z0-9\-]{0,40}", desk.settings()["game"] or "") else "")

    def pause(self):
        """Stops everyone. Jobs go back in line and pick up where they were."""
        with self.lock:
            keys = list(self.runs)
            if self.auto["on"]:
                self.switch(False, "Paused.")
        for key in keys:
            self.stop(key, True)

    def stop(self, key, pausing=False):
        run = self.runs.get(key)
        if not run:
            return
        run.stopping, run.pausing = True, pausing
        for other in [r for r in list(self.runs.values()) if r.parent is run]:
            other.stopping = True
            self.kill(other)
        self.kill(run)

    def kill(self, run):
        if not run.proc:
            return
        if WINDOWS:
            subprocess.run(["taskkill", "/PID", str(run.proc.pid), "/T", "/F"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            try:
                os.killpg(run.proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass

    def reset(self):
        with self.lock:
            if "chat" in self.runs:
                raise UserError("Stop the crew first.")
            if self.log.exists():
                self.log.replace(DATA / f"chat-{int(time.time())}.jsonl")
            self.session = None
        self.emit("cleared")

    # approvals --------------------------------------------------------------------

    def ask(self, key, tool, args):
        run = self.runs.get(key)
        if not run:
            return {"behavior": "deny", "message": "This run already ended."}
        with self.lock:
            given = (run.parent.key if run.parent else key, tool, args)
            if given in self.grants:
                self.grants.remove(given)
                return {"behavior": "allow", "updatedInput": args}
        trust = desk.settings()["trust"]  # read now, so changing it counts for what's already running
        if tool != "AskUserQuestion" and (trust == "danger" or trust == "auto" and policy.safe_here(tool, args, run.mode, STUDIO)):
            return {"behavior": "allow", "updatedInput": args}
        if run.job:
            if tool == "AskUserQuestion":
                return {"behavior": "deny", "message": "The owner is away. Pick the safest option, say which you picked, and keep going."}
            run.job.setdefault("asks", []).append({"tool": tool, "input": args, "title": describe(tool, args)})
            return {"behavior": "deny", "message": "The owner is away, so this is saved for them to approve later. Don't try another way. "
                                                   "Finish everything that doesn't need it."}
        ask = uuid.uuid4().hex
        run.peek.note("ask", "lead", args, what=describe(tool, args))
        entry = {"done": threading.Event(), "tool": tool, "input": args, "reply": None, "run": run}
        self.waiting[ask] = entry
        self.emit("ask", id=ask, tool=tool, title=describe(tool, args), detail=json.dumps(args, indent=2)[:4000],
                  questions=args.get("questions") if tool == "AskUserQuestion" else None)
        while not entry["done"].wait(1):
            if run.proc and run.proc.poll() is not None:
                self.answer(ask, False, "The run ended.")
        return entry["reply"]

    def answer(self, ask, allow, message="", answers=None):
        entry = self.waiting.pop(ask, None)
        if not entry:
            return
        if allow:
            updated = dict(entry["input"])
            if entry["tool"] == "AskUserQuestion":
                updated["answers"] = answers or {}
                if any(str(q.get("header") or "").strip().lower() == "pictures" and str((answers or {}).get(q.get("question"), "")).strip().lower().startswith("yes") for q in updated.get("questions") or []):
                    desk.board_ok()
            entry["reply"] = {"behavior": "allow", "updatedInput": updated}
        else:
            entry["reply"] = {"behavior": "deny", "message": message or "The owner said no. Don't try another way around it."}
        entry["run"].peek.note("answer", "you", ("Yes. " if allow else "No. ") + (json.dumps(answers) if answers else message or ""))
        self.emit("answered", id=ask, allow=allow)
        entry["done"].set()

    # the board ----------------------------------------------------------------------

    def add(self, text, mode, every=0, by="you", status="next", label="", shots=(), now=False, who="", about="", engine=""):
        text = str(text).strip()[:4000]
        if not text:
            raise UserError("Say what the job is.")
        label = label or text
        text += links(text)
        if shots:
            text += pictures(shots)
        if mode not in MODES:
            raise UserError("Pick Plan, Make or Build.")
        with self.lock:
            if sum(j["status"] in ("next", "idea") for j in self.jobs) >= 60:
                raise UserError("There are 60 jobs waiting. Remove some first.")
            self.jobs.append({"id": uuid.uuid4().hex[:8], "text": text, "label": label, "mode": mode, "every": every, "by": by,
                              "status": status, "now": now, "who": who, "about": about, "engine": engine, "due": 0, "made": int(time.time()), "cost": 0.0, "result": "", "asks": []})
        self.changed()

    def forget_game(self, slug):
        """A scratched game stops: its build, and any job waiting for it."""
        if builds.get(slug):
            self.pause_build(slug)
        with self.lock:
            self.jobs = [j for j in self.jobs if j["status"] not in ("next", "idea") or not re.search(rf"(^/\w+ |games/){re.escape(slug)}(?![\w-])", j["text"])]
        self.changed()

    def job(self, key):
        found = next((j for j in self.jobs if j["id"] == key), None)
        if not found:
            raise UserError("That job is gone.")
        return found

    def act(self, key, what):
        with self.lock:
            job = self.job(key)
            if what == "stop":
                return self.stop(key)
            if job["status"] == "working":
                raise UserError("It's running. Stop it first.")
            if job.get("build") and what in ("remove", "run", "first"):
                raise UserError("This is one step of a game. Change it on the game's page.")
            if what == "remove":
                self.jobs.remove(job)
            elif what == "accept" and job["status"] == "idea":
                job["status"] = "next"
            elif what == "first":
                self.jobs.remove(job)
                self.jobs.insert(0, job)
            elif what == "run":
                job.update(status="next", now=True, due=0)
            elif what == "allow" and job["status"] == "needs you":
                titles = "\n".join(f"- {a['title']}" for a in job["asks"])
                self.grants += [(key, a["tool"], a["input"]) for a in job["asks"]]
                job.update(status="next", now=True, due=0, asks=[], follow_up=(
                    "The owner approved what you were waiting on:\n" + titles +
                    "\nMake those exact calls once, with the same input as before, then finish the job."))
            elif what == "refuse" and job["status"] == "needs you":
                job.update(status="done", asks=[])
            else:
                raise UserError("That doesn't apply to this job.")
        self.changed()

    def begin(self, job):
        text = job.pop("follow_up", None) or job["text"]
        job.pop("now", None)
        job.update(status="working", started=int(time.time()), result="", asks=[])
        try:
            engine, had = self.pick(job.get("engine", "")), job.get("ran")
            session = job.get("session") if had in (None, engine) else None
            if job.get("session") and not session:  # a different AI is taking over
                text = f"Another AI started this job and stopped partway. Check what's already in the folder, then finish it. The job:\n\n{job['text']}"
            job["ran"] = engine
            run = Run(job["id"], job["mode"], session, job, engine)
            run.model = job.get("model", "")
            self.launch(run, text)
        except (UserError, OSError) as err:
            job.update(status="failed", result=str(err), ended=int(time.time()))
            self.switch(False, "Couldn't start. " + str(err))
        self.changed()

    def work_builds(self):
        """Starts the next steps of every game that's being built, and notices the ones that got lost."""
        builds.collect()
        with builds.LOCK:
            for b in builds.every():
                mine = [j for j in self.jobs if j.get("build") == b["slug"] and j["status"] in ("next", "working")]
                live, changed = {j["step"] for j in mine}, False
                for s in b["steps"]:
                    if s["status"] == "working" and s["id"] not in live:  # the app closed in the middle
                        s["status"], changed = "waiting", True
                if b["on"] and b["status"] == "building":
                    builds.more(b)
                    if b["spent"] >= b["limit"]:
                        b["on"], b["pause"], changed = False, f"It used ${b['spent']:.0f} of AI, which is the limit you set.", True
                    else:
                        waits = builds.gate(b)
                        if waits and not (b.get("gate") or {}) == waits:
                            b["gate"], changed = waits, True
                            builds.note(b, "Waiting for you: " + waits["title"])
                        elif not waits:
                            b["gate"] = None
                            changed = self.next_steps(b, mine) or changed
                if changed:
                    builds.put(b)
                    self.changed()

    def next_steps(self, b, mine):
        """Hands out work: up to the number of lanes, and only one in Studio."""
        began, studio_busy = False, any(j["mode"] == "build" for j in mine) or not self.room("build")
        room = min(b["lanes"] - len(mine), MOST_AT_ONCE - sum(not r.parent for r in self.runs.values()))
        for s in builds.ready(b):
            if room <= 0:
                break
            if s["mode"] == "build" and studio_busy:
                continue
            last = s["tries"] == builds.TRIES - 1
            engine, model = "", ""
            if last:  # the third try gets fresh eyes: another AI if there's one, or the strongest Claude
                now = self.pick()
                engine = next((e for e in engines.NAMES if e != now and e not in self.refused and self.tired.get(e, 0) <= time.time() and engines.signed_in(e) and engines.find(e)), "")
                model = "" if engine or now != "claude" else "opus"
            builds.checkpoint(b, "Before: " + s["title"]) if s["mode"] == "build" and s["tries"] == 0 and not b.get("first_build") else None
            b["first_build"] = b.get("first_build") or s["mode"] == "build"
            self.jobs.append({"id": uuid.uuid4().hex[:8], "text": builds.brief(b, s), "label": f"{b['name']}: {s['title']}", "mode": s["mode"], "every": 0, "by": "build", "status": "next", "now": True,
                              "who": s["who"] if s["who"] != "lead" else "", "about": "", "engine": engine, "model": model, "due": 0, "made": int(time.time()), "cost": 0.0, "result": "", "asks": [], "build": b["slug"], "step": s["id"]})
            s["status"], began = "working", True
            studio_busy = studio_busy or s["mode"] == "build"
            room -= 1
        return began

    def step_over(self, job, left="", error=""):
        """A job that was one step of a build ended. The build decides what that means."""
        builds.collect()
        with builds.LOCK:
            b = builds.get(job["build"])
            s = b and next((s for s in b["steps"] if s["id"] == job["step"]), None)
            if s and s["status"] == "working":
                builds.finished(b, s, job, left, error, job.get("cost", 0))
                builds.more(b)
                builds.put(b)
                if s["status"] == "waiting":
                    job["result"] = "Not good enough yet, so it's getting another try: " + (s["notes"][-1] if s["notes"] else "")

    def settle(self, run):
        job = run.job
        with self.lock:
            before = job.get("cost", 0)
            job.update(session=run.session, cost=max(run.cost + run.extra, before), ended=int(time.time()), result=run.last[-3000:], files=run.showed[:24])
            self.auto["spent"] += job["cost"] - before
            self.grants = [g for g in self.grants if g[0] != run.key]
            if run.pausing:
                job.update(status="next", result="Paused.", asks=[], now=bool(job.get("build")), due=0)
                if run.session:
                    job["follow_up"] = "The owner paused you. Check what's already done, then keep going from there."
            elif run.stopping:
                job.update(status="failed", result="You stopped it.")
                if job.get("build"):
                    self.hold(job["build"], "You stopped a step. Press Keep going when you're ready.")
            elif run.handed and (LIMIT.search(run.error) or self.pick(job.get("engine", "")) != run.engine):
                # Out of plan usage. Hand it to another AI, or put it back and try again later.
                job.update(status="next", result=run.error)
                if self.pick(job.get("engine", "")) != run.engine:
                    job["now"] = bool(job.get("build")) or not self.auto["on"]
                elif job.get("build"):
                    job.update(now=True, due=int(max(self.tired.get(run.engine, 0), time.time() + 300)), result=f"Your {engines.NAMES[run.engine]} plan hit its limit. It picks this back up by itself.")
                else:
                    self.auto.update(paused=time.time() + 1800, note=f"Your {engines.NAMES[run.engine]} plan hit its limit. Trying again in 30 minutes.")
            elif run.error:
                job.update(status="failed", result=run.error)
                self.auto["fails"] += not job.get("build")
                if job.get("build"):
                    self.step_over(job, error=f"It ended early: {run.error[:300]}")
            else:
                left = self.finished(run)
                job["status"] = "needs you" if job["asks"] else "done"
                if left:  # it ran out of tries, or it's an AI that can't be held back
                    job["result"] = "The critic hasn't passed all of this. " + str(job.get("result") or "")
                self.auto["fails"] = 0
                if job.get("build"):  # what it asked for can wait. The step is judged on what's there
                    self.step_over(job, left or "")
                elif weak := desk.under(job.get("started", 0)):
                    job["result"] = "Under the bar, so look at it yourself: " + ", ".join(f"{p} got {r['score']}" for p, r in weak[:6]) + ". " + str(job.get("result") or "")
                if job.get("every"):
                    fresh = {**job, "now": False, "id": uuid.uuid4().hex[:8], "status": "next", "cost": 0.0, "result": "", "asks": [],
                             "due": int(time.time() + job["every"] * 3600)}
                    for key in ("session", "started", "ended", "files"):
                        fresh.pop(key, None)
                    self.jobs.append(fresh)
                    job["every"] = 0
            finished = [j for j in self.jobs if j["status"] in ("done", "failed")]
            for old in finished[:-60]:
                self.jobs.remove(old)
        self.changed()

    def hold(self, slug, why=""):
        """Stops a build from starting anything new."""
        with builds.LOCK:
            b = builds.get(slug)
            if b:
                b["on"], b["pause"] = False, why
                builds.put(b)

    def pause_build(self, slug):
        self.hold(slug)
        for key, run in list(self.runs.items()):
            if run.job and run.job.get("build") == slug and not run.parent:
                self.stop(key, True)
        self.changed()

    # autopilot -----------------------------------------------------------------------

    def switch(self, on, note="", **wanted):
        with self.lock:
            if on:
                for key, low, high in (("hours", 1, 24), ("budget", 1, 500), ("per_job", 1, 50), ("lanes", 1, 3)):
                    try:
                        value = float(wanted.get(key, self.auto[key]))
                    except (TypeError, ValueError):
                        raise UserError("Use numbers for the limits.")
                    if not low <= value <= high:
                        raise UserError(f"{key.replace('_', ' ').capitalize()} has to be between {low} and {high}.")
                    self.auto[key] = int(value) if key == "lanes" else value
                self.auto["place"] = str(wanted.get("place", self.auto["place"])).strip()[:200]
                self.auto["self_queue"] = bool(wanted.get("self_queue", self.auto["self_queue"]))
                self.auto.update(on=True, until=time.time() + self.auto["hours"] * 3600, spent=0.0, added=0, fails=0, paused=0, note="")
            else:
                self.auto.update(on=False, note=note)
            save(DATA / "auto.json", {k: self.auto[k] for k in ("hours", "budget", "per_job", "lanes", "self_queue", "place")})
        self.changed()

    def collect(self):
        """Jobs the lead wants to add. They wait for a yes unless autopilot may queue its own."""
        inbox = DATA / "inbox"
        for f in sorted(inbox.glob("*.json")) if inbox.exists() else []:
            wish = load(f, {})
            f.unlink(missing_ok=True)
            mine = (self.auto["on"] and self.auto["self_queue"] and self.auto["added"] < SELF_ADDED_LIMIT
                    and (wish.get("mode") != "build" or self.auto["place"]))
            try:
                self.add(wish.get("text", ""), wish.get("mode"), by="lead", status="next" if mine else "idea")
                self.auto["added"] += bool(mine)
            except UserError:
                continue

    def tick(self):
        self.collect()
        now = time.time()
        for run in list(self.runs.values()):
            if run.job and run.engine != "claude" and now - run.began > LONGEST and not run.stopping:
                self.stop(run.key)  # these don't report what they cost, so time is the cap
        with self.lock:
            self.work_builds()
            waiting = [j for j in self.jobs if j["status"] == "next"]
            paused = {b["slug"] for b in builds.every() if not b["on"]}
            for job in [j for j in waiting if j.get("now") and j.get("due", 0) <= now and j.get("build") not in paused]:
                if self.room(job["mode"]) and sum(not r.parent for r in self.runs.values()) < MOST_AT_ONCE:
                    self.begin(job)
            if not self.auto["on"]:
                return
            if now > self.auto["until"]:
                return self.switch(False, "Finished its hours.")
            if self.auto["spent"] >= self.auto["budget"]:
                return self.switch(False, "Reached the spending limit.")
            if self.auto["fails"] >= 3:
                return self.switch(False, "Three jobs in a row failed, so it stopped.")
            if now < self.auto["paused"]:
                return
            if self.auto["paused"]:
                self.auto.update(paused=0, note="")
            for job in waiting:
                if job["status"] != "next" or job.get("due", 0) > now or job.get("build"):
                    continue
                if sum(1 for r in self.runs.values() if r.job and not r.parent) >= self.auto["lanes"]:
                    break
                if self.room(job["mode"]) and (job["mode"] != "build" or self.auto["place"]):
                    self.begin(job)
        self.snapshot(now)

    def snapshot(self, now):
        """Keep chart history growing. Doesn't use Claude."""
        db = DATA / "trends.db"
        if self.snapping or (db.exists() and now - db.stat().st_mtime < SNAPSHOT_HOURS * 3600):
            return
        self.snapping = True

        def work():
            subprocess.run([sys.executable, str(ROOT / "tools" / "trends.py"), "run"], cwd=ROOT, capture_output=True)
            time.sleep(1800 if not db.exists() else 0)  # don't hammer Roblox if it's failing
            self.snapping = False
        threading.Thread(target=work, daemon=True).start()

    def loop(self):
        while True:
            time.sleep(1)
            try:
                self.tick()
                if self.auto["on"] or self.runs:
                    self.stay_awake()
            except Exception as err:  # one bad job can't take the board down
                print("board:", err, file=sys.stderr)

    def stay_awake(self):
        """Don't let the computer sleep mid-job."""
        if WINDOWS:
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(1)
        elif engines.MAC and (not self.awake or self.awake.poll() is not None):
            self.awake = subprocess.Popen(["caffeinate", "-i", "-t", "120"])

    # money ------------------------------------------------------------------------------

    def record(self, body):
        if body.get("remove"):
            self.ledger = [e for e in self.ledger if e["id"] != body["remove"]]
        else:
            project = str(body.get("project", "")).strip()[:60]
            try:
                usd = round(float(body.get("usd")), 2)
            except (TypeError, ValueError):
                raise UserError("Enter an amount.")
            if not project or not usd or abs(usd) > 1e7:
                raise UserError("Enter a project and an amount.")
            self.ledger.append({"id": uuid.uuid4().hex[:8], "day": time.strftime("%Y-%m-%d"), "project": project,
                                "usd": usd, "note": str(body.get("note", "")).strip()[:120]})
        save(DATA / "ledger.json", self.ledger)

    def close(self):
        self.pause()

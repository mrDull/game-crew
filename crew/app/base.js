"use strict";
// Small tools every page uses.

const $ = (id) => document.getElementById(id);

function el(tag, props = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key.includes("-")) node.setAttribute(key, value);
    else node[key] = value;
  }
  node.append(...kids.filter((k) => k != null));
  return node;
}

const title = (id) => id.replace(/-/g, " ").replace(/^./, (c) => c.toUpperCase()).replace(/^(Vfx|Ui)\b/, (w) => w.toUpperCase());

async function api(path, body) {
  const res = await fetch(path, body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json", "X-Studio": "1" }, body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({ error: "The app stopped. Start it again from its window." }));
  if (!res.ok) throw new Error(data.error || "That didn't work.");
  return data;
}

/** A handful of bits that fly out and are gone in under a second. */
function burst(x, y) {
  if (document.body.dataset.motion === "calm" || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  for (let i = 0; i < 14; i++) {
    const bit = el("span", { class: "spark-bit" }), a = Math.random() * 6.28, far = 50 + Math.random() * 80;
    Object.assign(bit.style, { left: x + "px", top: y + "px", background: ["#ffcf3f", "#ff7d5c", "#8fe39a", "#7cd6f0"][i % 4] });
    for (const [k, v] of [["--x", `${Math.cos(a) * far}px`], ["--y", `${Math.sin(a) * far - 40}px`], ["--r", `${Math.random() * 540 - 270}deg`]]) bit.style.setProperty(k, v);
    document.body.append(bit);
    setTimeout(() => bit.remove(), 800);
  }
}

let toastTimer;
function toast(text) {
  $("toast").hidden = true;
  $("toast").textContent = text;
  void $("toast").offsetWidth;  // so it slides in again for each new one
  $("toast").hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $("toast").hidden = true; }, 7000);
}

async function busy(button, label, job) {
  const before = button.textContent;
  button.style.minWidth = button.offsetWidth + "px";
  button.disabled = true;
  button.textContent = label;
  try { return await job(); }
  catch (err) { toast(err.message); }
  finally { button.disabled = false; button.textContent = before; button.style.minWidth = ""; }
}

// Small markdown reader. Builds real nodes, so nothing in a report can run as code.
function inline(text) {
  const out = [];
  const find = /\*\*(.+?)\*\*|`([^`]+)`|\[((?:[^\[\]]|\[[^\]]*\])+)\]\((https?:\/\/[^\s)]+)\)|(https?:\/\/[^\s)<]+)/g;
  let at = 0;
  for (const m of text.matchAll(find)) {
    out.push(text.slice(at, m.index));
    if (m[1]) out.push(el("strong", {}, ...inline(m[1])));
    else if (m[2]) out.push(el("code", {}, m[2]));
    else out.push(el("a", { href: m[4] || m[5], target: "_blank", rel: "noreferrer" }, m[3] || m[5]));
    at = m.index + m[0].length;
  }
  out.push(text.slice(at));
  return out;
}

function markdown(source) {
  const box = el("div", { class: "md" });
  const lines = source.replace(/\r/g, "").split("\n");
  const cells = (line) => line.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!line.trim()) continue;
    if (line.startsWith("```")) {
      const code = [];
      while (++i < lines.length && !lines[i].startsWith("```")) code.push(lines[i]);
      box.append(el("pre", {}, code.join("\n")));
    } else if (/^#{1,6} /.test(line)) {
      const level = Math.min(line.match(/^#+/)[0].length, 3);
      box.append(el("h" + level, {}, ...inline(line.replace(/^#+ /, ""))));
    } else if (line.trim().startsWith("|") && /^\s*\|[\s:|-]+\|?\s*$/.test(lines[i + 1] || "")) {
      const table = el("table", {}, el("thead", {}, el("tr", {}, ...cells(line).map((c) => el("th", {}, ...inline(c))))));
      const body = el("tbody");
      i++;
      while ((lines[i + 1] || "").trim().startsWith("|"))
        body.append(el("tr", {}, ...cells(lines[++i]).map((c) => el("td", {}, ...inline(c)))));
      table.append(body);
      box.append(el("div", { class: "scroll" }, table));
    } else if (/^\s*([-*]|\d+\.) /.test(line)) {
      const list = el(/^\s*\d/.test(line) ? "ol" : "ul");
      i--;
      while (/^\s*([-*]|\d+\.) /.test(lines[i + 1] || ""))
      {
        const [, , tick, words] = lines[++i].match(/^\s*([-*]|\d+\.) (?:\[([ xX])\] )?(.*)$/);
        list.append(el("li", { class: tick ? "tick" : "" }, tick ? el("input", { type: "checkbox", checked: tick !== " ", disabled: true, "aria-label": tick === " " ? "Not done" : "Done" }) : null, ...inline(words)));
      }
      box.append(list);
    } else {
      const words = [line];
      while (lines[i + 1]?.trim() && !/^(#|```|\s*[-*] |\s*\d+\. |\s*\|)/.test(lines[i + 1])) words.push(lines[++i]);
      box.append(el("p", {}, ...inline(words.join(" "))));
    }
  }
  return box;
}

const svg = (tag, props, ...kids) => {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(props)) node.setAttribute(k, v);
  node.append(...kids);
  return node;
};
const ICONS = {
  work: "M4 6h2M4 12h2M4 18h2M10 6h10M10 12h10M10 18h10", make: "M4 20l1-5L16 4l4 4L9 19zM13.5 6.5l4 4", play: "M8 7h8a5 5 0 0 1 5 5.5c0 3-1 5-2.7 5-1.5 0-2-2-3.3-2H9c-1.3 0-1.8 2-3.3 2C4 17.5 3 15.5 3 12.5A5 5 0 0 1 8 7zM8 10.5v3M6.5 12h3M15.5 11h.01M17.5 13h.01", numbers: "M4 20V10M10 20V4M16 20v-7M21 20H3",
  home: "M4 11 12 4l8 7v8a1 1 0 0 1-1 1h-4v-6H9v6H5a1 1 0 0 1-1-1z", chat: "M4 6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-6l-5 4v-4H6a2 2 0 0 1-2-2z",
  jobs: "M9 6h11M9 12h11M9 18h11M4 6l1 1 2-2M4 12l1 1 2-2M4 18l1 1 2-2", review: "M3 12s3.5-6 9-6 9 6 9 6-3.5 6-9 6-9-6-9-6zM12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5",
  ideas: "M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9V15h7v-1.1A6 6 0 0 0 12 3z", create: "M14 5l5 5L9 20H4v-5zM12 7l5 5", library: "M12 3l8 4.5v9L12 21l-8-4.5v-9zM4 7.5l8 4.5 8-4.5M12 12v9",
  games: "M7 8h10a4 4 0 0 1 4 4l-.5 4a2.4 2.4 0 0 1-4.3 1L15 15H9l-1.2 2a2.4 2.4 0 0 1-4.3-1L3 12a4 4 0 0 1 4-4zM8 10.5v3M6.5 12h3M16 12h.01", reports: "M7 3h7l5 5v12a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1zM14 3v5h5M9 13h6M9 17h6", market: "M4 19V5M4 19h16M8 15l4-4 3 2 5-6",
  improve: "M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.5 6.6 19.5l1.2-6L3.3 9.3l6.1-.7z", live: "M3 12h4l3-7 4 14 3-7h4", money: "M12 3v18M16.5 7.5C15.5 6 14 5.5 12 5.5c-2.5 0-4.3 1.2-4.3 3.2 0 4.3 9 2.3 9 6.6 0 2-2 3.2-4.7 3.2-2.3 0-4-.8-5-2.5", crew: "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2.5 20c0-3.5 3-6 6.5-6s6.5 2.5 6.5 6M16 4.5a3.5 3.5 0 0 1 0 6.5M18 14.5c2 .8 3.5 2.8 3.5 5.5",
  settings: "M4 7h9M17 7h3M4 17h3M11 17h9M15 4.5v5M9 14.5v5", help: "M9 9a3 3 0 1 1 4 2.8c-.7.3-1 .9-1 1.7M12 17h.01M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18", search: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM16 16l4.5 4.5", picture: "M5 5h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2zM4 17l5-4 3.5 3L16 12l5 5M8.5 9.5h.01",
  peek: "M8 4h8a5 5 0 0 1 0 10h-1l-3 3v-3H8A5 5 0 0 1 8 4zM8 9h.01M12 9h.01M16 9h.01M6 18.5h.01M4 21h.01", mic: "M12 4a2.5 2.5 0 0 0-2.5 2.5v5a2.5 2.5 0 0 0 5 0v-5A2.5 2.5 0 0 0 12 4zM6 11.5a6 6 0 0 0 12 0M12 17.5V21", menu: "M4 7h16M4 12h16M4 17h16",
};
const icon = (id, size = 22) => svg("svg", { viewBox: "0 0 24 24", width: size, height: size, fill: "none", stroke: "currentColor", "stroke-width": 2, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true" }, svg("path", { d: ICONS[id] }));

/** A tiny line of the last week. */
function spark(values, w = 120, h = 34) {
  if (values.length < 2) return null;
  const low = Math.min(...values), span = Math.max(...values) - low || 1;
  const at = values.map((v, i) => [3 + i / (values.length - 1) * (w - 8), h - 4 - (v - low) / span * (h - 8)]);
  return svg("svg", { viewBox: `0 0 ${w} ${h}`, class: "spark", "aria-hidden": "true" }, svg("polyline", { points: at.map((p) => p.map((n) => n.toFixed(1)).join(",")).join(" "), fill: "none", stroke: "currentColor", "stroke-width": 2.5, "stroke-linejoin": "round", "stroke-linecap": "round" }),
    svg("circle", { cx: at.at(-1)[0].toFixed(1), cy: at.at(-1)[1].toFixed(1), r: 3.2, fill: "currentColor" }));
}

const short = (n) => n == null ? "-" : n >= 1e9 ? (n / 1e9).toFixed(1) + "B" : n >= 1e6 ? (n / 1e6).toFixed(1) + "M" : n >= 1e3 ? (n / 1e3).toFixed(n >= 1e5 ? 0 : 1) + "K" : String(Math.round(n));
const percent = (n) => n == null ? "-" : Math.round(n * 100) + "%";
const signed = (n) => n == null ? "-" : (n > 0 ? "+" : "") + Math.round(n * 100) + "%";
const clock = (t) => new Date(t * 1000).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
const money = (n) => (n < 0 ? "-$" : "$") + Math.abs(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const spaced = (s) => s.replace(/(_check)?\.\w+$/, "").replace(/([a-z])([A-Z])/g, "$1 $2").replace(/[_-]+/g, " ").trim().replace(/^./, (c) => c.toUpperCase());
const count = (n, one, many = one + "s") => `${n} ${n === 1 ? one : many}`;
function ago(t) {
  const s = Date.now() / 1000 - t;
  return s < 60 ? "just now" : s < 3600 ? `${Math.floor(s / 60)} min ago` : s < 86400 ? `${Math.floor(s / 3600)} hr ago` : s < 172800 ? "yesterday" : new Date(t * 1000).toLocaleDateString([], { month: "short", day: "numeric" });
}

const file = (path, at = "") => "/api/file?path=" + encodeURIComponent(path) + (at ? "&v=" + Math.round(at * 1000) : "");
const shot = (id) => "/api/shot?id=" + encodeURIComponent(id);
const field = (label, input, cls = "") => el("label", { class: "field " + cls }, label, input);
const pick = (options, value) => el("select", {}, ...options.map(([v, l]) => el("option", { value: v, selected: String(v) === String(value) }, l)));
const button = (label, onclick, cls = "") => el("button", { type: "button", class: cls, onclick }, label);
const pills = (items, now, choose, cls = "") => el("div", { class: "pills " + cls }, ...items.map(([id, label, n]) =>
  el("button", { type: "button", "data-tab": id, "aria-pressed": String(id === now), onclick: () => choose(id) }, label, n ? el("span", { class: "n" }, String(n)) : null)));

/** Keeps what you typed when a page redraws. */
const drafts = {};
function draft(key, input) {
  const box = input.type === "checkbox";
  if (key in drafts) input[box ? "checked" : "value"] = drafts[key];
  input.addEventListener(input.tagName === "SELECT" || box ? "change" : "input", () => { drafts[key] = box ? input.checked : input.value; });
  return input;
}
const forget = (...keys) => keys.forEach((k) => delete drafts[k]);

function dialog(cls, ...kids) {
  const box = el("dialog", { class: cls, onclose: () => { setTimeout(() => box.remove(), 220); refresh(); }, onclick: (ev) => { if (ev.target === box) box.close(); } }, ...kids);
  document.body.append(box);
  box.showModal();
  return box;
}

/** Pictures you attach: button, paste or drop. Up to six. */
const held = {};
let pasteInto = null;
function pictureBox(key) {
  const list = held[key] ??= [];
  const strip = el("div", { class: "shots" });
  const draw = () => { strip.hidden = !list.length; strip.replaceChildren(...list.map((id) => el("button", { type: "button", "aria-label": "Take this picture off", title: "Take it off",
    onclick: () => { list.splice(list.indexOf(id), 1); draw(); } }, el("img", { src: shot(id), alt: "" }), el("span", {}, "\u00d7")))); };
  const add = async (files) => {
    for (const f of [...files].filter((x) => x.type.startsWith("image/"))) {
      if (list.length >= 6) { toast("Six pictures at most."); break; }
      try { list.push(await keepPicture(f)); draw(); } catch (err) { toast(err.message || "That picture didn't work."); }
    }
  };
  const input = el("input", { type: "file", class: "picker", accept: "image/png,image/jpeg,image/webp,image/gif", multiple: true, hidden: true, onchange: () => { add(input.files); input.value = ""; } });
  const open = el("button", { type: "button", class: "attach", "aria-label": "Add a picture", title: "Add a picture. You can also paste or drop one.", onclick: () => input.click() }, icon("picture", 24));
  draw();
  pasteInto = add;
  return { strip, open, input, list, add, clear: () => { list.length = 0; draw(); } };
}
async function keepPicture(blob) {
  const res = await fetch("/api/shot", { method: "POST", headers: { "X-Studio": "1" }, body: blob });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error);
  return data.id;
}
document.addEventListener("paste", (ev) => { if (pasteInto && ev.clipboardData?.files.length) { ev.preventDefault(); pasteInto(ev.clipboardData.files); } });
for (const kind of ["dragover", "drop"]) document.addEventListener(kind, (ev) => { if (ev.dataTransfer?.types.includes("Files")) { ev.preventDefault(); if (kind === "drop" && pasteInto) pasteInto(ev.dataTransfer.files); } });

/** The box you type in. `go` gets the words and the pictures. */
function askBox(key, hint, label, go, extra = null) {
  const text = draft("ask:" + key, el("textarea", { rows: 1, placeholder: hint, "aria-label": hint }));
  const pics = pictureBox(key);
  const done = el("button", { type: "submit", class: "main go" }, label);
  const form = el("form", { class: "asker", onsubmit: async (ev) => {
    ev.preventDefault();
    const words = text.value.trim();
    if (!words && !pics.list.length) return text.focus();
    done.disabled = true;
    try { await go(words, [...pics.list]); text.value = ""; forget("ask:" + key); pics.clear(); } catch (err) { toast(err.message); }
    done.disabled = false;
  } }, pics.strip, el("div", { class: "ask-box" }, pics.open, pics.input, text, voice(text), done), extra);
  text.addEventListener("keydown", (ev) => { if (ev.key === "Enter" && !ev.shiftKey && !ev.isComposing) { ev.preventDefault(); form.requestSubmit(); } });
  return form;
}
function voice(text) {
  const Talk = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Talk || /Electron/.test(navigator.userAgent)) return null;  // the app window has no speech service, but your keyboard's dictation works
  const key = el("button", { type: "button", class: "attach", "aria-label": "Talk instead of typing", title: "Talk instead of typing. Your browser turns it into words.", onclick: () => {
    const ear = new Talk();
    key.classList.add("on");
    ear.onresult = (ev) => { text.value = (text.value + " " + ev.results[0][0].transcript).trim(); text.dispatchEvent(new Event("input")); };
    ear.onend = () => { key.classList.remove("on"); text.focus(); };
    ear.onerror = () => toast("Your browser couldn't hear you. Check the microphone permission.");
    ear.start();
  } }, icon("mic", 24));
  return key;
}

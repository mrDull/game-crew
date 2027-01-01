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
// Line icons from Lucide (ISC license, see fonts/Lucide-LICENSE.txt).
const ICONS = {"home":[["path",{"d":"M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"}],["path",{"d":"M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"}]],"chat":[["path",{"d":"M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z"}]],"work":[["path",{"d":"M13 5h8"}],["path",{"d":"M13 12h8"}],["path",{"d":"M13 19h8"}],["path",{"d":"m3 17 2 2 4-4"}],["path",{"d":"m3 7 2 2 4-4"}]],"make":[["path",{"d":"m21.64 3.64-1.28-1.28a1.21 1.21 0 0 0-1.72 0L2.36 18.64a1.21 1.21 0 0 0 0 1.72l1.28 1.28a1.2 1.2 0 0 0 1.72 0L21.64 5.36a1.2 1.2 0 0 0 0-1.72"}],["path",{"d":"m14 7 3 3"}],["path",{"d":"M5 6v4"}],["path",{"d":"M19 14v4"}],["path",{"d":"M10 2v2"}],["path",{"d":"M7 8H3"}],["path",{"d":"M21 16h-4"}],["path",{"d":"M11 3H9"}]],"play":[["line",{"x1":"6","x2":"10","y1":"11","y2":"11"}],["line",{"x1":"8","x2":"8","y1":"9","y2":"13"}],["line",{"x1":"15","x2":"15.01","y1":"12","y2":"12"}],["line",{"x1":"18","x2":"18.01","y1":"10","y2":"10"}],["path",{"d":"M17.32 5H6.68a4 4 0 0 0-3.978 3.59l-.017.152C2.604 9.416 2 14.456 2 16a3 3 0 0 0 3 3c1 0 1.5-.5 2-1l1.414-1.414A2 2 0 0 1 9.828 16h4.344a2 2 0 0 1 1.414.586L17 18c.5.5 1 1 2 1a3 3 0 0 0 3-3c0-1.545-.604-6.584-.685-7.258q-.01-.075-.017-.151A4 4 0 0 0 17.32 5"}]],"numbers":[["path",{"d":"M3 3v16a2 2 0 0 0 2 2h16"}],["path",{"d":"m19 9-5 5-4-4-3 3"}]],"crew":[["path",{"d":"M14 22v-1a3 3 0 0 0-3-3H5a3 3 0 0 0-3 3v1"}],["path",{"d":"M22 16v-1a3 3 0 0 0-3-3h-4"}],["circle",{"cx":"16","cy":"5","r":"3"}],["circle",{"cx":"8","cy":"11","r":"3"}]],"brain":[["path",{"d":"M12 18V5"}],["path",{"d":"M15 13a4.17 4.17 0 0 1-3-4 4.17 4.17 0 0 1-3 4"}],["path",{"d":"M17.598 6.5A3 3 0 1 0 12 5a3 3 0 1 0-5.598 1.5"}],["path",{"d":"M17.997 5.125a4 4 0 0 1 2.526 5.77"}],["path",{"d":"M18 18a4 4 0 0 0 2-7.464"}],["path",{"d":"M19.967 17.483A4 4 0 1 1 12 18a4 4 0 1 1-7.967-.517"}],["path",{"d":"M6 18a4 4 0 0 1-2-7.464"}],["path",{"d":"M6.003 5.125a4 4 0 0 0-2.526 5.77"}]],"settings":[["path",{"d":"M14 17H5"}],["path",{"d":"M19 7h-9"}],["circle",{"cx":"17","cy":"17","r":"3"}],["circle",{"cx":"7","cy":"7","r":"3"}]],"help":[["circle",{"cx":"12","cy":"12","r":"10"}],["path",{"d":"M9 9.5a3 2.5 0 0 1 6 0c0 2-2 2-3 3.5"}],["path",{"d":"M12 17h.01"}]],"search":[["path",{"d":"m21 21-4.34-4.34"}],["circle",{"cx":"11","cy":"11","r":"8"}]],"picture":[["path",{"d":"M16 5h6"}],["path",{"d":"M19 2v6"}],["path",{"d":"M21 11.5V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h7.5"}],["path",{"d":"m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"}],["circle",{"cx":"9","cy":"9","r":"2"}]],"mic":[["path",{"d":"M12 19v3"}],["path",{"d":"M19 10v2a7 7 0 0 1-14 0v-2"}],["rect",{"x":"9","y":"2","width":"6","height":"13","rx":"3"}]],"menu":[["path",{"d":"M4 5h16"}],["path",{"d":"M4 12h16"}],["path",{"d":"M4 19h16"}]],"plus":[["path",{"d":"M5 12h14"}],["path",{"d":"M12 5v14"}]],"check":[["circle",{"cx":"12","cy":"12","r":"10"}],["path",{"d":"m16 9-5.5 5.5L8 12"}]],"arrow":[["path",{"d":"M5 12h14"}],["path",{"d":"m12 5 7 7-7 7"}]],"jobs":[["path",{"d":"M13 5h8"}],["path",{"d":"M13 12h8"}],["path",{"d":"M13 19h8"}],["path",{"d":"m3 17 2 2 4-4"}],["path",{"d":"m3 7 2 2 4-4"}]],"review":[["path",{"d":"M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"}],["circle",{"cx":"12","cy":"12","r":"3"}]],"ideas":[["path",{"d":"M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"}],["path",{"d":"M9 18h6"}],["path",{"d":"M10 22h4"}]],"create":[["path",{"d":"m21.64 3.64-1.28-1.28a1.21 1.21 0 0 0-1.72 0L2.36 18.64a1.21 1.21 0 0 0 0 1.72l1.28 1.28a1.2 1.2 0 0 0 1.72 0L21.64 5.36a1.2 1.2 0 0 0 0-1.72"}],["path",{"d":"m14 7 3 3"}],["path",{"d":"M5 6v4"}],["path",{"d":"M19 14v4"}],["path",{"d":"M10 2v2"}],["path",{"d":"M7 8H3"}],["path",{"d":"M21 16h-4"}],["path",{"d":"M11 3H9"}]],"library":[["path",{"d":"M2.97 12.92A2 2 0 0 0 2 14.63v3.24a2 2 0 0 0 .97 1.71l3 1.8a2 2 0 0 0 2.06 0L12 19v-5.5l-5-3z"}],["path",{"d":"m7 16.5-4.74-2.85"}],["path",{"d":"m7 16.5 5-3"}],["path",{"d":"M7 16.5v5.17"}],["path",{"d":"M12 13.5V19l3.97 2.38a2 2 0 0 0 2.06 0l3-1.8a2 2 0 0 0 .97-1.71v-3.24a2 2 0 0 0-.97-1.71L17 10.5z"}],["path",{"d":"m17 16.5-5-3"}],["path",{"d":"m17 16.5 4.74-2.85"}],["path",{"d":"M17 16.5v5.17"}],["path",{"d":"M7.97 4.42A2 2 0 0 0 7 6.13v4.37l5 3 5-3V6.13a2 2 0 0 0-.97-1.71l-3-1.8a2 2 0 0 0-2.06 0z"}],["path",{"d":"M12 8 7.26 5.15"}],["path",{"d":"m12 8 4.74-2.85"}],["path",{"d":"M12 13.5V8"}]],"games":[["line",{"x1":"6","x2":"10","y1":"11","y2":"11"}],["line",{"x1":"8","x2":"8","y1":"9","y2":"13"}],["line",{"x1":"15","x2":"15.01","y1":"12","y2":"12"}],["line",{"x1":"18","x2":"18.01","y1":"10","y2":"10"}],["path",{"d":"M17.32 5H6.68a4 4 0 0 0-3.978 3.59l-.017.152C2.604 9.416 2 14.456 2 16a3 3 0 0 0 3 3c1 0 1.5-.5 2-1l1.414-1.414A2 2 0 0 1 9.828 16h4.344a2 2 0 0 1 1.414.586L17 18c.5.5 1 1 2 1a3 3 0 0 0 3-3c0-1.545-.604-6.584-.685-7.258q-.01-.075-.017-.151A4 4 0 0 0 17.32 5"}]],"reports":[["path",{"d":"M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"}],["path",{"d":"M14 2v5a1 1 0 0 0 1 1h5"}],["path",{"d":"M10 9H8"}],["path",{"d":"M16 13H8"}],["path",{"d":"M16 17H8"}]],"market":[["path",{"d":"M16 7h6v6"}],["path",{"d":"m22 7-8.5 8.5-5-5L2 17"}]],"improve":[["path",{"d":"M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z"}],["path",{"d":"M20 2v4"}],["path",{"d":"M22 4h-4"}],["circle",{"cx":"4","cy":"20","r":"2"}]],"live":[["path",{"d":"M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"}]],"money":[["path",{"d":"M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"}],["path",{"d":"M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"}]],"peek":[["path",{"d":"M3 7V5a2 2 0 0 1 2-2h2"}],["path",{"d":"M17 3h2a2 2 0 0 1 2 2v2"}],["path",{"d":"M21 17v2a2 2 0 0 1-2 2h-2"}],["path",{"d":"M7 21H5a2 2 0 0 1-2-2v-2"}],["circle",{"cx":"12","cy":"12","r":"1"}],["path",{"d":"M18.944 12.33a1 1 0 0 0 0-.66 7.5 7.5 0 0 0-13.888 0 1 1 0 0 0 0 .66 7.5 7.5 0 0 0 13.888 0"}]],"lead":[["path",{"d":"M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z"}],["path",{"d":"M20 2v4"}],["path",{"d":"M22 4h-4"}],["circle",{"cx":"4","cy":"20","r":"2"}]],"trend-scout":[["path",{"d":"M19.07 4.93A10 10 0 0 0 6.99 3.34"}],["path",{"d":"M4 6h.01"}],["path",{"d":"M2.29 9.62a10 10 0 1 0 19.02-1.27"}],["path",{"d":"M16.24 7.76a6 6 0 1 0-8.01 8.91"}],["path",{"d":"M12 18h.01"}],["path",{"d":"M17.99 11.66a6 6 0 0 1-2.22 5.01"}],["circle",{"cx":"12","cy":"12","r":"2"}],["path",{"d":"m13.41 10.59 5.66-5.66"}]],"designer":[["path",{"d":"M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"}],["path",{"d":"M9 18h6"}],["path",{"d":"M10 22h4"}]],"art-director":[["circle",{"cx":"13.5","cy":"6.5","r":".5"}],["circle",{"cx":"17.5","cy":"10.5","r":".5"}],["circle",{"cx":"6.5","cy":"12.5","r":".5"}],["circle",{"cx":"8.5","cy":"7.5","r":".5"}],["path",{"d":"M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"}]],"critic":[["path",{"d":"m14 13-8.381 8.38a1 1 0 0 1-3.001-3l8.384-8.381"}],["path",{"d":"m16 16 6-6"}],["path",{"d":"m21.5 10.5-8-8"}],["path",{"d":"m8 8 6-6"}],["path",{"d":"m8.5 7.5 8 8"}]],"builder":[["path",{"d":"m15 12-9.373 9.373a1 1 0 0 1-3.001-3L12 9"}],["path",{"d":"m18 15 4-4"}],["path",{"d":"m21.5 11.5-1.914-1.914A2 2 0 0 1 19 8.172v-.344a2 2 0 0 0-.586-1.414l-1.657-1.657A6 6 0 0 0 12.516 3H9l1.243 1.243A6 6 0 0 1 12 8.485V10l2 2h1.172a2 2 0 0 1 1.414.586L18.5 14.5"}]],"modeler":[["path",{"d":"M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"}],["path",{"d":"m3.3 7 8.7 5 8.7-5"}],["path",{"d":"M12 22V12"}]],"animator":[["path",{"d":"m12.296 3.464 3.02 3.956"}],["path",{"d":"M20.2 6 3 11l-.9-2.4c-.3-1.1.3-2.2 1.3-2.5l13.5-4c1.1-.3 2.2.3 2.5 1.3z"}],["path",{"d":"M3 11h18v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"}],["path",{"d":"m6.18 5.276 3.1 3.899"}]],"vfx-artist":[["path",{"d":"M12 3q1 4 4 6.5t3 5.5a1 1 0 0 1-14 0 5 5 0 0 1 1-3 1 1 0 0 0 5 0c0-2-1.5-3-1.5-5q0-2 2.5-4"}]],"scripter":[["path",{"d":"m18 16 4-4-4-4"}],["path",{"d":"m6 8-4 4 4 4"}],["path",{"d":"m14.5 4-5 16"}]],"ui-artist":[["rect",{"width":"18","height":"18","x":"3","y":"3","rx":"2"}],["path",{"d":"M3 9h18"}],["path",{"d":"M9 21V9"}]],"sound-designer":[["path",{"d":"M2 10v3"}],["path",{"d":"M6 6v11"}],["path",{"d":"M10 3v18"}],["path",{"d":"M14 8v7"}],["path",{"d":"M18 5v13"}],["path",{"d":"M22 10v3"}]],"playtester":[["line",{"x1":"6","x2":"10","y1":"11","y2":"11"}],["line",{"x1":"8","x2":"8","y1":"9","y2":"13"}],["line",{"x1":"15","x2":"15.01","y1":"12","y2":"12"}],["line",{"x1":"18","x2":"18.01","y1":"10","y2":"10"}],["path",{"d":"M17.32 5H6.68a4 4 0 0 0-3.978 3.59l-.017.152C2.604 9.416 2 14.456 2 16a3 3 0 0 0 3 3c1 0 1.5-.5 2-1l1.414-1.414A2 2 0 0 1 9.828 16h4.344a2 2 0 0 1 1.414.586L17 18c.5.5 1 1 2 1a3 3 0 0 0 3-3c0-1.545-.604-6.584-.685-7.258q-.01-.075-.017-.151A4 4 0 0 0 17.32 5"}]],"reviewer":[["path",{"d":"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"}],["path",{"d":"m9 12 2 2 4-4"}]],"thumbnail-artist":[["rect",{"width":"18","height":"18","x":"3","y":"3","rx":"2","ry":"2"}],["circle",{"cx":"9","cy":"9","r":"2"}],["path",{"d":"m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"}]],"marketer":[["path",{"d":"M11 6a13 13 0 0 0 8.4-2.8A1 1 0 0 1 21 4v12a1 1 0 0 1-1.6.8A13 13 0 0 0 11 14H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z"}],["path",{"d":"M6 14a12 12 0 0 0 2.4 7.2 2 2 0 0 0 3.2-2.4A8 8 0 0 1 10 14"}],["path",{"d":"M8 6v8"}]],"live-ops":[["path",{"d":"M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"}]]};
ICONS.people = ICONS.crew;
const icon = (id, size = 18) => svg("svg", { viewBox: "0 0 24 24", width: size, height: size, fill: "none", stroke: "currentColor", "stroke-width": 1.9, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true" }, ...ICONS[id].map(([tag, at]) => svg(tag, at)));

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

/** Pictures and videos you attach: button, paste or drop. Up to six. */
const film = (id) => /\.(mp4|mov|webm)$/.test(id);
const thumbOf = (id, cls = "") => film(id) ? el("video", { src: shot(id) + "#t=0.1", muted: true, preload: "metadata", playsInline: true, class: cls }) : el("img", { src: shot(id), alt: "", class: cls });
const held = {};
let pasteInto = null;
function pictureBox(key) {
  const list = held[key] ??= [];
  const strip = el("div", { class: "shots" });
  const draw = () => { strip.hidden = !list.length; strip.replaceChildren(...list.map((id) => el("button", { type: "button", "aria-label": film(id) ? "Take this video off" : "Take this picture off", title: "Take it off",
    onclick: () => { list.splice(list.indexOf(id), 1); draw(); } }, thumbOf(id), el("span", {}, "\u00d7")))); };
  const add = async (files) => {
    for (const f of [...files].filter((x) => /^(image|video)\//.test(x.type) || /\.(mp4|mov|webm)$/i.test(x.name))) {
      if (list.length >= 6) { toast("Six at most."); break; }
      if (f.size > 40e6) toast("Adding your video. Give it a second.");
      try { list.push(await keepPicture(f)); draw(); } catch (err) { toast(err.message || "That one didn't work."); }
    }
  };
  const input = el("input", { type: "file", class: "picker", accept: "image/png,image/jpeg,image/webp,image/gif,video/mp4,video/quicktime,video/webm", multiple: true, hidden: true, onchange: () => { add(input.files); input.value = ""; } });
  const open = el("button", { type: "button", class: "attach", "aria-label": "Add a picture or video", title: "Add a picture or a video. You can also paste or drop one.", onclick: () => input.click() }, icon("picture", 18));
  draw();
  pasteInto = add;
  return { strip, open, input, list, add, clear: () => { list.length = 0; draw(); } };
}
async function keepPicture(blob) {
  const res = await fetch(/^image\//.test(blob.type) ? "/api/shot" : "/api/film", { method: "POST", headers: { "X-Studio": "1" }, body: blob });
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
  } }, icon("mic", 18));
  return key;
}

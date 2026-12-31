"use strict";
// Gets the newest crew files from GitHub. Only the part that changes often, so it's small. The window itself comes with the download.
const crypto = require("crypto");
const fs = require("fs");
const path = require("path");

const FEED = "https://raw.githubusercontent.com/mrDull/game-crew/main/update/";
const BIGGEST = 80e6;
const read = (file) => { try { return JSON.parse(fs.readFileSync(file, "utf8")); } catch { return null; } };
const sum = (data) => crypto.createHash("sha256").update(data).digest("hex");
const newer = (a, b) => a.split(".").map(Number).reduce((r, n, i) => r || n - (Number(b.split(".")[i]) || 0), 0) > 0;
const sane = (n) => n && Number.isSafeInteger(n.build) && Number.isSafeInteger(n.size) && n.size > 0 && n.size < BIGGEST && /^[0-9a-f]{64}$/.test(n.sha256) && /^\d+\.\d+\.\d+$/.test(n.shell) && n.file === `kit-${n.build}.pyz`;

/** The newest copy on this computer: the one that came with the app, or one downloaded since. */
function best(came, folder) {
  const own = { ...(read(came.replace(/kit\.pyz$/, "kit.json")) || { build: 0 }), path: came, own: true };
  const got = read(path.join(folder, "got.json"));
  if (!sane(got) || got.build <= own.build) return own;
  const file = path.join(folder, got.file);
  try { return sum(fs.readFileSync(file)) === got.sha256 ? { ...got, path: file } : own; } catch { return own; }
}

/** Looks for something newer and downloads it. Gives back {ready}, {shell} when the whole app needs replacing, or {}. Being offline is fine. */
async function look(get, now, folder, shell, saying, feed = FEED) {
  const ask = async (url, ms) => { const res = await get(url, { cache: "no-store", signal: AbortSignal.timeout(ms) }); if (!res.ok) throw new Error(`GitHub said ${res.status}`); return res; };
  const next = await (await ask(feed + "latest.json", 5000)).json();
  if (!sane(next)) throw new Error("The update list didn't make sense.");
  if (next.build <= now.build || read(path.join(folder, "bad.json"))?.build === next.build) return {};
  if (newer(next.shell, shell)) return { shell: next.shell };
  saying();
  const data = Buffer.from(await (await ask(feed + next.file, 120000)).arrayBuffer());
  if (data.length !== next.size || sum(data) !== next.sha256) throw new Error("The update came through broken.");
  fs.mkdirSync(folder, { recursive: true });
  const file = path.join(folder, next.file);
  fs.writeFileSync(file + ".part", data);
  fs.renameSync(file + ".part", file);
  fs.writeFileSync(path.join(folder, "got.json.part"), JSON.stringify(next));
  fs.renameSync(path.join(folder, "got.json.part"), path.join(folder, "got.json"));
  for (const old of fs.readdirSync(folder)) if (/^kit-\d+\.pyz/.test(old) && old !== next.file) fs.rmSync(path.join(folder, old), { force: true });
  return { ready: next.build };
}

/** An update that won't start gets skipped, and the copy that came with the app takes over. */
function refuse(folder, build) {
  fs.writeFileSync(path.join(folder, "bad.json"), JSON.stringify({ build }));
  fs.rmSync(path.join(folder, "got.json"), { force: true });
}

module.exports = { best, look, refuse, read, FEED };

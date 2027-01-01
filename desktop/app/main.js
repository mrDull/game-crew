"use strict";
// The Afterdark window. Starts the app behind it with the Python that comes along, and shows it.
const { app, BrowserWindow, Menu, dialog, net, shell, session, screen } = require("electron");
const { spawn } = require("child_process");
const fs = require("fs");
const http = require("http");
const path = require("path");
const update = require("./update");

const MAC = process.platform === "darwin", WIN = process.platform === "win32";
const extra = app.isPackaged ? process.resourcesPath : process.env.GAMECREW_EXTRA;
// It used to be called Game Crew. Whoever had it then keeps their folders, so no games or settings move.
const kept = (folder) => path.join(folder, fs.existsSync(path.join(folder, "Game Crew", ...(folder === app.getPath("home") ? ["data"] : []))) ? "Game Crew" : "Afterdark");
const home = kept(app.getPath("home"));
const python = process.env.GAMECREW_PYTHON || path.join(extra, "python", ...(WIN ? ["python.exe"] : ["bin", "python3.13"]));
app.setPath("userData", kept(app.getPath("appData")));
app.setAppUserModelId("local.gamecrew.app");  // its own spot in the Windows taskbar

const came = path.join(extra, "kit.pyz"), updates = path.join(app.getPath("userData"), "updates"), feed = (!app.isPackaged && process.env.GAMECREW_FEED) || update.FEED;
let win = null, splash = null, link = null, leaving = false;

/** Unpacks what's new, starts the server if it isn't running, and gives back its private link. */
function begin(kit) {
  return new Promise((ok, no) => {
    const env = { ...process.env, GAMECREW_HOME: home, PYTHONUTF8: "1", PYTHONPYCACHEPREFIX: path.join(home, "data", "pycache") };
    delete env.ELECTRON_RUN_AS_NODE;
    const run = spawn(python, [kit, "--serve"], { env, windowsHide: true, stdio: ["ignore", "pipe", "pipe"] });
    let said = "", wrong = "";
    run.stdout.on("data", (d) => { said += d; });
    run.stderr.on("data", (d) => { wrong += d; });
    run.on("error", no);
    // Not "close": the server it starts can hold on to the pipes.
    run.on("exit", () => setTimeout(() => { const found = said.match(/^LINK (http:\/\/127\.0\.0\.1:\d+\/\?key=[\w-]+)/m); found ? ok(found[1]) : no(new Error((wrong || said).trim().split("\n").pop() || "It didn't say why.")); }, 100));
  });
}

/** Something to look at while an update downloads. */
function say(text) {
  if (splash) return;
  splash = new BrowserWindow({ width: 360, height: 150, frame: false, resizable: false, backgroundColor: "#08090c", title: "Afterdark", webPreferences: { sandbox: true, javascript: false } });
  splash.loadURL("data:text/html;charset=utf-8," + encodeURIComponent(`<body style="margin:0;height:100vh;display:grid;place-items:center;background:#08090c;color:#eceef3;font:600 18px system-ui">${text}`));
}

/** True if the crew kept going after the window closed last time. An update would interrupt them, so it waits. */
async function stillBusy() {
  try {
    link = fs.readFileSync(path.join(home, "data", "link.txt"), "utf8").trim();
    if (!/^http:\/\/127\.0\.0\.1:\d+\//.test(link)) return false;
    await net.fetch(link, { signal: AbortSignal.timeout(3000) });
    const state = await call("GET", "/api/state");
    return state.active.length > 0 || state.auto.on;
  } catch { return false; } finally { link = null; }
}

/** Updates first if there's something new, then starts whichever copy is newest. */
async function start() {
  let kit = update.best(came, updates), shellToo = "";
  if (update.read(path.join(home, "data", "settings.json"))?.updates !== false && !await stillBusy()) {
    try {
      const got = await update.look((url, how) => net.fetch(url, how), kit, updates, app.getVersion(), () => say("Getting the newest version"), feed);
      if (got.ready) kit = update.best(came, updates);
      shellToo = got.shell || "";
    } catch (err) { console.log("no update:", err.message); }
  }
  try { link = await begin(kit.path); } catch (err) {
    if (kit.own) throw err;
    update.refuse(updates, kit.build);
    link = await begin(came);
  }
  return shellToo;
}

const origin = () => new URL(link).origin;
async function call(method, where) {
  const cookies = (await session.defaultSession.cookies.get({ url: origin() })).map((c) => `${c.name}=${c.value}`).join("; ");
  return new Promise((ok, no) => {
    const req = http.request(origin() + where, { method, headers: { Cookie: cookies, "X-Studio": "1" }, timeout: 8000 }, (res) => { let text = ""; res.on("data", (d) => { text += d; }); res.on("end", () => res.statusCode === 200 ? ok(JSON.parse(text)) : no(new Error(text))); });
    req.on("error", no);
    req.on("timeout", () => req.destroy(new Error("too slow")));
    req.end(method === "POST" ? "{}" : undefined);
  });
}

/** True if the window may close. Asks first when someone's still working. */
async function mayLeave() {
  let state;
  try { state = await call("GET", "/api/state"); } catch { return true; }
  if (state.active.length || state.auto.on) {
    const { response } = await dialog.showMessageBox(win, { type: "question", message: "The crew is still working.", detail: "They can keep going with the window closed. Open Afterdark again any time to see how it's going.",
      buttons: ["Let them keep going", "Pause them and quit", "Cancel"], defaultId: 0, cancelId: 2, noLink: true });
    if (response === 2) return false;
    if (response === 0) return true;
  }
  await call("POST", "/api/quit").catch(() => {});
  return true;
}

const spot = path.join(app.getPath("userData"), "window.json");
function where() {
  try {
    const b = JSON.parse(fs.readFileSync(spot, "utf8")), on = screen.getDisplayMatching(b).workArea;
    if (b.width >= 500 && b.height >= 400 && b.x < on.x + on.width - 80 && b.y < on.y + on.height - 80 && b.x + b.width > on.x + 80 && b.y >= on.y - 10) return b;
  } catch { /* first time */ }
  return { width: 1360, height: 880 };
}

function open() {
  win = new BrowserWindow({ ...where(), minWidth: 420, minHeight: 480, title: "Afterdark", backgroundColor: "#08090c", show: false, autoHideMenuBar: true,
    ...(MAC ? {} : { icon: path.join(extra, "app.png") }), webPreferences: { contextIsolation: true, sandbox: true, nodeIntegration: false, spellcheck: MAC } });
  win.once("ready-to-show", () => win.show());
  // Only the app itself loads in here. Links go to your normal browser.
  const outside = (url) => { if (/^https:\/\//.test(url)) shell.openExternal(url); };
  win.webContents.setWindowOpenHandler(({ url }) => { outside(url); return { action: "deny" }; });
  win.webContents.on("will-navigate", (ev, url) => { if (url === "gamecrew:close") { ev.preventDefault(); return win.close(); } if (new URL(url).origin !== origin()) { ev.preventDefault(); outside(url); } });
  win.webContents.on("context-menu", (_, p) => {
    const items = [...p.dictionarySuggestions.map((w) => ({ label: w, click: () => win.webContents.replaceMisspelling(w) })), ...(p.isEditable ? [{ role: "cut" }, { role: "copy" }, { role: "paste" }] : p.selectionText ? [{ role: "copy" }] : [])];
    if (items.length) Menu.buildFromTemplate(items).popup();
  });
  win.on("close", (ev) => {
    if (!win.isMinimized() && !win.isFullScreen()) try { fs.writeFileSync(spot, JSON.stringify(win.getNormalBounds())); } catch { /* not important */ }
    if (leaving) return;
    ev.preventDefault();
    mayLeave().then((yes) => { if (yes) { leaving = true; app.quit(); } });
  });
  win.loadURL(link);
}

if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on("second-instance", () => { if (win) { if (win.isMinimized()) win.restore(); win.show(); win.focus(); } });
  app.on("activate", () => win?.show());
  app.on("window-all-closed", () => { if (win) app.quit(); });
  app.on("before-quit", (ev) => { if (!leaving && win) { ev.preventDefault(); win.close(); } });
  app.whenReady().then(async () => {
    Menu.setApplicationMenu(MAC ? Menu.buildFromTemplate([{ role: "appMenu" }, { role: "editMenu" }, { role: "viewMenu" }, { role: "windowMenu" }]) : null);
    const fine = (wc, permission) => link && wc && new URL(wc.getURL()).origin === origin() && ["notifications", "clipboard-sanitized-write"].includes(permission);
    session.defaultSession.setPermissionRequestHandler((wc, permission, done) => done(fine(wc, permission)));
    session.defaultSession.setPermissionCheckHandler((wc, permission) => fine(wc, permission));
    let shellToo = "";
    try { shellToo = await start(); } catch (err) {
      dialog.showErrorBox("Afterdark couldn't start", `${err.message}\n\nThe log is in ${path.join(home, "data", "app.log")}`);
      leaving = true;
      return app.quit();
    }
    open();
    splash?.destroy();
    if (shellToo) win.webContents.once("did-finish-load", async () => {
      const { response } = await dialog.showMessageBox(win, { message: "There's a new Afterdark app.", detail: "This update changes the app itself, so it has to be downloaded again. Your games and settings stay.", buttons: ["Open the download page", "Later"], defaultId: 0, cancelId: 1, noLink: true });
      if (response === 0) shell.openExternal("https://github.com/mrDull/game-crew/releases/latest");
    });
  });
}

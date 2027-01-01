import { packager } from "@electron/packager";
import path from "path";
const base = { dir: "app", out: "out", overwrite: true, name: "Afterdark", electronVersion: "45.8.3", electronZipDir: path.resolve("zips"), asar: true, appVersion: "3.2.0", prune: false };
console.log(await packager({ ...base, platform: "darwin", arch: "arm64", icon: "app.icns", appBundleId: "local.gamecrew.app", appCategoryType: "public.app-category.developer-tools", extraResource: ["extra/kit.pyz", "extra/kit.json", "mac/python"], darwinDarkModeSupport: true }));
console.log(await packager({ ...base, platform: "win32", arch: "x64", icon: "/home/claude/exe/app.ico", win32metadata: { FileDescription: "Afterdark", ProductName: "Afterdark", CompanyName: "Afterdark", InternalName: "Afterdark", OriginalFilename: "Afterdark.exe" }, extraResource: ["extra/kit.pyz", "extra/kit.json", "extra/app.png", "winpy/python"] }));

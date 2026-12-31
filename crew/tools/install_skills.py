"""Fill the crew's shelf: expert skills and a Roblox note vault other people made and gave away.

  python tools/install_skills.py          shows what it would get
  python tools/install_skills.py --yes    downloads it into data/shelf

Every pack is locked to the exact version that was checked, so a later
change to someone's repo can't reach you. No git needed. Each keeps its license.
"""
import argparse
import importlib.util
import io
import json
import shutil
import ssl
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHELF, PYLIB = ROOT / "data" / "shelf", ROOT / "data" / "pylib"
ODD = ["blockforge", "beastforge", "runehide", "vfx", "roblox-vfx-flipbook", "roblox-pet-vfx", "roblox-smooth-release", "roblox-cinematic-director", "roblox-animal-batch",
       "roblox-one-prompt-pets", "roblox-studded-textures", "roblox-stud-icons", "roblox-stud-ui", "roblox-thumbnail-lab", "roblox-thumbnail-gfx", "roblox-weapon-from-reference",
       "roblox-blocky-rig", "roblox-preproduction", "roblox-voxel-boss", "roblox-studio-tools", "consistent-roblox-icons", "blender-hard-surface-modeling", "blender-character-modeling",
       "blender-creature-modeling", "blender-material-authoring", "blender-rigging", "blender-environment-modeling"]
# id, repo, version, where its skills are ("" means the repo is one skill), which ones (None means all), license, extra folders
PACKS = [
    ("rodesigner", "RoDesignerAI/roblox-skills", "5bdca0cdfe43ba056916e01ebe3e5baddba19c3d", "plugins/roblox-skills/skills", None, "MIT", []),
    ("syphodev", "SyphoDev-yt/roblox-ai-skills", "cf6891a952c9dff7c6d102fc4fcedac8947bb90c", "skills", ["roblox-3d-model", "roblox-vfx", "roblox-map", "roblox-ui", "roblox-sfx", "roblox-animation", "roblox-cutscene", "roblox-liveops",
                                                                    "roblox-game-health", "roblox-market-research", "roblox-game-ideas", "game-feasibility", "roblox-texture-gen"], "free to use, from SyphoDev on YouTube", []),
    ("el4cteo", "EL4CTEO/roblox-skills", "1cf65e4ca987b65ba2705f8ce6901aa66fc44d42", "skills", None, "MIT", []),
    ("oddblock", "ralstonraphael/oddblock-skills", "742a85a295d9315cbab069d2d182b34bbeb08988", "skills", ODD, "Oddblock Skills License", []),
    ("lihfolk", "lihfolk-cy/v2-vault", "43ba05dbad93e9ff4e4b06633d10260ca59f0602", "skills", ["quality-score", "lihfolk-systems", "lihfolk-ui", "lihfolk-vfx", "lihfolk-sfx", "lihfolk-tutorial",
        "lihfolk-worldbuilding", "roblox-blender-modeling", "roblox-anti-exploit-review", "roblox-datastore-safety", "roblox-monetization-compliance", "roblox-performance-audit", "roblox-debugging",
        "roblox-asset-import"], "CC BY 4.0, LihFolk Vault V2", ["LihFolk Vault V2"]),
    ("juice", "m4bwav/game-juice", "b842ff4e95c93ca2550823332c6a5815066c800c", "skills", None, "MIT", []),
    ("ash", "AshExplained/roblox-skills", "a3a7b940f0899d4a69c1a7df625996bdfc917388", ".", ["roblox-economy-balancing", "roblox-retention-monetization", "roblox-social-systems",
        "roblox-quest-progression-systems", "roblox-growth-marketing", "roblox-publishing-discovery"], "MIT", []),
    ("voxel", "Likecheese67/voxel-skills", "5a39b558fba74750eba9c4a80de0fc76f4536d18", "skills", ["voxel-creatures", "voxel-items", "voxel-objects", "voxel-creatures-vfx"], "MIT", []),
    ("roblox-lighting", "cramjah-coder/Roblox-Lighting-CLAUDE-SKILL-Eureka-", "35d6e6cf9b9c4de30be52181fc76eb1ce167a4fb", "", None, "MIT", []),
    ("roblox-icon-generator", "mvvthw/roblox-icon-generator", "73381dd37d5b229dbc9cc4e087afda44ec2b8a43", "", None, "MIT", []),
    ("unslop", "SalvatoreCampagnese/unslop-skill", "d16fe29e08bd285d611f7a40138e36bdbe809b68", "", None, "MIT", []),
]
NOTES = {".md", ".py", ".json", ".csv", ".txt"}  # the vault without its pictures and 3D files
VERSION = "3 " + " ".join(p[2][:7] for p in PACKS)


def fetch(url):
    context = ssl.create_default_context()
    if not context.get_ca_certs() and Path("/etc/ssl/cert.pem").exists():  # Python that comes with an app can miss the Mac's own list
        context.load_verify_locations("/etc/ssl/cert.pem")
    for again in range(3):
        try:
            with urllib.request.urlopen(url, timeout=120, context=context) as res:
                return res.read()
        except OSError:
            if again == 2:
                raise
            time.sleep(2 + 4 * again)


def wanted(name, where, skills, extra):
    """Where a file from the pack goes on the shelf, or None to leave it out."""
    top = name.split("/")
    if ".." in top or name.startswith("/") or any(ord(c) < 32 for c in name):
        return None
    if len(top) == 1 and top[0].upper().split(".")[0] in ("LICENSE", "THIRD_PARTY_NOTICES", "NOTICE"):
        return name
    if not where:
        return "skills/@/" + name if top[0] in ("SKILL.md", "references", "scripts", "assets", "templates", "agents") else None
    if any(name.startswith(e + "/") for e in extra):
        return name if Path(name).suffix.lower() in NOTES and "/." not in name else None
    base = "" if where == "." else where + "/"
    if not name.startswith(base):
        return None
    rest = name[len(base):]
    skill = rest.split("/")[0]
    if "/" not in rest or (skills is not None and skill not in skills):
        return None
    return "skills/" + rest


def get(pack, dest):
    name, repo, version, where, skills, _, extra = pack
    data = fetch(f"https://codeload.github.com/{repo}/zip/{version}")
    new = dest / f"{name}.new"
    shutil.rmtree(new, ignore_errors=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if z.comment.decode("ascii", "ignore") != version:  # GitHub writes the version it packed in here
            sys.exit(f"{repo} sent a different version than the one that was checked.")
        for info in z.infolist():
            to = None if info.is_dir() else wanted(info.filename.split("/", 1)[1], where, skills, extra)
            if to and (info.external_attr >> 28) != 0xA:  # no links
                path = new / to.replace("@", name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(z.read(info))
    shutil.rmtree(dest / name, ignore_errors=True)
    new.rename(dest / name)
    return len(list((dest / name / "skills").glob("*/SKILL.md")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--dest", type=Path, default=SHELF)
    args = ap.parse_args()
    for name, repo, version, _, skills, terms, _ in PACKS:
        print(f"github.com/{repo} at {version[:10]} ({terms})" + (": " + ", ".join(skills) if skills else ""))
    if not args.yes:
        return print("\nNothing downloaded. Add --yes to get them.")
    args.dest.mkdir(parents=True, exist_ok=True)
    mark = args.dest / "have.json"
    try:
        have = json.loads(mark.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        have = {}
    packs, missed = have.get("packs", {}), []
    for i, pack in enumerate(PACKS):
        if packs.get(pack[0], [""])[0] != VERSION.split()[0] + pack[2] or not (args.dest / pack[0]).is_dir():
            print(f"Getting {pack[0]} ({i + 1} of {len(PACKS)})", flush=True)
            try:
                packs[pack[0]] = [VERSION.split()[0] + pack[2], get(pack, args.dest)]
            except (OSError, zipfile.BadZipFile, KeyError) as err:
                missed.append(f"{pack[0]}: {err}")
                continue
            mark.write_text(json.dumps({"packs": packs}), encoding="utf-8")
    if args.dest == SHELF and not all(importlib.util.find_spec(m) or (PYLIB / m).is_dir() for m in ("PIL", "numpy", "scipy")):
        print("Getting the picture and math parts they need", flush=True)
        done = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "--only-binary=:all:", "--target", str(PYLIB), "--upgrade", "pillow", "numpy", "scipy"],
                              capture_output=True, text=True)
        if done.returncode:
            missed.append("pillow, numpy and scipy: " + (done.stderr.strip().splitlines() or ["pip failed"])[-1])
    if missed:
        sys.exit("Couldn't get everything. " + "; ".join(missed))
    mark.write_text(json.dumps({"packs": packs, "version": VERSION}), encoding="utf-8")
    print(f"Ready. {sum(p[1] for p in packs.values())} expert skills and the note vault are on the shelf.")


if __name__ == "__main__":
    main()

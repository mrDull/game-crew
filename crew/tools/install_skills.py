"""Fill the crew's shelf: expert skills and a Roblox note vault other people made and gave away.

  python tools/install_skills.py          shows what it would get
  python tools/install_skills.py --yes    downloads it into data/shelf

Every pack is locked to the exact version that was checked, so a later
change to someone's repo can't reach you. No git needed. Each keeps its license.
"""
import argparse
import hashlib
import importlib.util
import io
import json
import shutil
import ssl
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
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
    ("kogical", "kogical/roblox-skills", "d3de49cb08a2bfe3b9afeca8c16c99d1e3a860d4", "skills", ["roblox-modern-luau", "roblox-replication", "roblox-ui-guidelines", "roblox-ui-iteration", "roblox-audio", "roblox-input",
        "roblox-character-controller", "roblox-server-authority"], "MIT", []),
    ("unslop", "SalvatoreCampagnese/unslop-skill", "d16fe29e08bd285d611f7a40138e36bdbe809b68", "", None, "MIT", []),
]
NOTES = {".md", ".py", ".json", ".csv", ".txt"}  # the vault without its pictures and 3D files
# These keep their own folders, because their guides point at each other: id, repo, version, license, what to keep, one file at a time
WHOLE = [
    ("guide", "jestermaxdelta/roblox-building-skill", "c152eaca3b3deb3f620ecc36ab2fa465fc787b53", "free on GitHub, see its CREDITS.md", ["SKILL.md", "references", "skills", "templates", "kit", "assets/reference"], False),
    ("vfxmith", "Frxctured/roblox-vfxmith", "593834d68038e99547709a70653138a391b470a5", "MIT, the studied effects belong to their makers", ["library/cards", "THIRD_PARTY.md"], False),
    ("vfxcraft", "Frxctured/roblox-vfxmith", "593834d68038e99547709a70653138a391b470a5", "MIT", ["archive/knowledge"], True),
    ("roclicks", "zriptic/roclicks-skills", "a8b66c1bb9cad59cc7c188a0688e80a0637a9f55", "MIT", ["studify", "roblox-ui-maker", "roblox-trailer", "skills/studify", "skills/roblox-ui-maker", "skills/roblox-trailer"], False),
    ("rbxui", "MarkRuiz00/RbxUiStudio", "55f51557983878a2689fbda761ad1b10539aafac", "MIT", ["SKILL.md", "checklist.md", "juegos", "estilos", "roblox-ui", "ejemplos", "rbxui"], True),
    ("studui", "TemporaryLooker22/Stud-UI-Clean-Roblox", "7ae67f3f4cf4bd55a597d8f58d81feebb1be7dee", "MIT", ["SKILL.md", "THIRD_PARTY_NOTICES.md", "references", "src", "examples", "assets/screenshots"], False),
    ("robrain", "TabooHarmony/roblox-brain", "df19f2545ec5eae64022cf22754b0ee29d6b6aa9", "MIT", ["skills"], False),
    ("blender5", "EL4CTEO/blender-skills", "b41afe28b202d88502666979493aaf093e3fccef", "MIT", ["skills"], True),
    ("flowrpot", "Flowerpotqq/Flowrpot-Roblox-Skills", "f9fc0bd3eb59cb345923b815082b159f0d609da8", "MIT", ["skills"], False),
    ("gamestack", "rondorkerin/gamestack", "0419358df31455e63820bdd89f3c5b446665f604", "MIT", ["plugins/gamestack/skills"], False),
    ("craft", "gamedev-skills/awesome-gamedev-agent-skills", "1963ef1e45628f2e7ade9acf23ef5f2cb09c0c74", "Apache 2.0", ["skills/disciplines", "skills/genres", "skills/other-engines/roblox-simulator-economy", "skills/other-engines/roblox-ui"], False),
    ("gates", "0CE4NS/claude-roblox-gamedev-kit", "d22f4ccff76969116301915654dbaf84f7cec3a3", "MIT", ["skills"], False),
    ("lessons", "rodrigo-guerraa/roblox-hub", "550dd77f65850111bd97341c239c6a94f97fd4b6", "MIT", ["skills/roblox-lessons", "skills/game-video"], False),
    ("agentcode", "m4bwav/roblox-agent", "76b907eba14f8f514934dabfd5f3abf53af0f8eb", "MIT", ["skills"], False),
    ("practices", "andrian-syh/roblox-best-practices-skill", "66e195433dd10e152fa91cbef33cd51edb354d7d", "MIT", ["roblox-best-practices"], False),
    ("topgames", "Filhao2019/Roblox-Obsidian-Vault", "d8d1a62c33034ceacf6b03ed7e1b25dce7e7e320", "MIT", ["01 Games", "02 Game Design", "03 3D Assets and Models", "04 UI and GUI", "05 Animation and Cutscenes", "06 SFX and Audio", "07 VFX", "08 Coding", "10 Reference Workflows"], True),
    ("moves", "zawarudoovaheaven/gamedev-vault", "e18e57d545456073a2a3a69d1db346750adccf6e", "CC BY 4.0", ["03 Notes", "05 Reference"], False),
    ("course", "MintCodes/roblox-dev-skills", "5e7aece20f4847c3f6eb5672fa529575b9ca3596", "MIT", ["skills", "guide"], False),
    ("grill", "Matt-Hulme/grill-my-game", "45e6b72039f3d512fa255e859a6ef545206df6cc", "MIT", ["skills"], False),
    ("mechanics", "luisMDev/game-mechanics-skill", "eef5c8ddcffeb66da4910e3df7bcb800bcd77024", "free on GitHub", ["skills"], False),
    ("engine", "MSayib/roblox-dev-skill", "46cc55d07eacb6e665b8d290f4fec8e2ca7ddcfb", "MIT", ["SKILL.md", "references"], False),
    ("workflow", "zawarudoovaheaven/roblox-workflow-skills", "a79a76a327b446a5187eb015642b6d0b3e0f951d", "MIT", ["skills/roblox-workflow"], False),
    ("town", "laSenu/roblox-in-this-town", "b1352660e291d26fcbdec57e0034c7c5a4732382", "MIT", ["SKILL.md", "references"], False),
    ("scenario", "scenario-labs/skills", "e873613a66c4571f9619fea4b524a8c266913867", "MIT", ["skills/game-engines/roblox/scenario-roblox-animation", "skills/game-engines/roblox/scenario-roblox-architecture", "skills/game-engines/roblox/scenario-roblox-assets", "skills/game-engines/roblox/scenario-roblox-data", "skills/game-engines/roblox/scenario-roblox-environment", "skills/game-engines/roblox/scenario-roblox-expert", "skills/game-engines/roblox/scenario-roblox-gameplay", "skills/game-engines/roblox/scenario-roblox-luau", "skills/game-engines/roblox/scenario-roblox-monetization", "skills/game-engines/roblox/scenario-roblox-networking", "skills/game-engines/roblox/scenario-roblox-performance", "skills/game-engines/roblox/scenario-roblox-ui", "skills/game-engines/roblox/scenario-roblox-vfx-audio", "skills/dcc/blender/scenario-blender-animation", "skills/dcc/blender/scenario-blender-blockout", "skills/dcc/blender/scenario-blender-expert", "skills/dcc/blender/scenario-blender-export", "skills/dcc/blender/scenario-blender-geometry-nodes", "skills/dcc/blender/scenario-blender-hard-surface", "skills/dcc/blender/scenario-blender-lighting-rendering", "skills/dcc/blender/scenario-blender-retopology", "skills/dcc/blender/scenario-blender-rigging", "skills/dcc/blender/scenario-blender-sculpting", "skills/dcc/blender/scenario-blender-texturing-shading", "skills/dcc/blender/scenario-blender-uv-baking"], True),
    ("akito", "AkitoDevs/roblox-brain", "fb69c1c893b54b280559bb853beb8424204ce327", "MIT", ["knowledge"], False),
    ("vfxmotion", "KanzeroG/roblox-vfx-animation", "7a9ef2484e2cbb4d08e8dcc174165cf5513858df", "MIT", ["SKILL.md", "references", "templates", "scripts"], False),
    ("vfxsim", "1nird/roblox-vfx-v2", "b2a2a1daa6be92fe7a060d7c6e3a1ad3328c82c1", "free to use, can't be sold", ["skills/roblox-vfx/SKILL.md", "skills/roblox-vfx/references"], False),
    ("cinema", "adnvli/roblox-cinematic-animation", "405147e9020344157c50047952aee1ef10445dab", "MIT", ["SKILL.md", "references", "recipes", "templates", "scripts"], False),
    ("r6r15", "dillydog580/animate-roblox-characters", "9f73625a84abdf40144bf769d5c72f6d9a93318e", "MIT", ["animate-roblox-characters"], False),
    ("keyframes", "Guilherme-M-Mateus/keyframe-coach", "9d21312d4984f78188b7317df74c1890f64df812", "MIT", ["skills"], False),
    ("gfx", "Temicide/roblox-gfx-skill", "631cc001172691a862eace6a8a872483a1fddeeb", "MIT", ["skills"], False),
    ("uipro", "isaiahagi/roblox-ui-skill", "9a15b5bd1d00e36e76fbd098138df356ba72ea56", "MIT", ["skills"], False),
    ("studkit", "archieharris0n/StudUI-Roblox-Skill", "d543f3bb757f05cb37837c3c477d9eb88d36e1f8", "MIT", ["SKILL.md", "THIRD_PARTY_NOTICES.md", "references", "src"], False),
    ("devkit", "PROROBLOX43/roblox-devkit-ai", "b2e3523b665ec3cedcd9b2420c50c936a98172b3", "MIT", ["skills", "agents"], False),
    ("suite", "nonlooped/roblox-suite", "6f065c14c76b59ca08be1cd27ca6fe5a37f16503", "MIT", ["roblox-animation", "roblox-audio", "roblox-audit", "roblox-core", "roblox-datastores", "roblox-gamepasses", "roblox-npcs", "roblox-physics", "roblox-teleport", "roblox-testing", "roblox-user-interfaces", "roblox-vfx"], False),
    ("crusher", "Crusherfire-Media/roblox-skills", "61c3dcae71befd4cdd7add65d130ee052f4fe43a", "MIT", ["plugins/roblox-dev/skills/game-architecture", "plugins/roblox-dev/skills/game-ui-design", "plugins/roblox-dev/skills/luau-style-guide", "plugins/roblox-dev/skills/rbx-perf-profiling", "plugins/roblox-dev/skills/roblox-performance", "plugins/roblox-dev/skills/roblox-testing"], False),
    ("designer", "excaldev/ro-engineer", "54067e1a67d9251b6521d0e047fbf9cfc18f8a5b", "MIT", ["SKILL.md", "references", "workflows"], False),
    ("gamemodels", "mintdotgg/mint-threejs-skills", "8154839b302eb3cc1ede5417785c5761d847e2df", "MIT, the models are CC0", ["plugins/mint-game-models/skills/3d-models-for-games"], False),
    ("worldbuilder", "benigeci/roblox-world-builder", "301b66d510cf08cd5ebc5e4dfcc0764a88663818", "MIT", ["SKILL.md"], False),
    ("official", "Roblox/roblox-studio-agent-plugin", "57d72048b1d36da3621628dc280baa86e0c6b125", "MIT, by Roblox", ["skills"], False),
]
KEEP = NOTES | {".luau", ".lua", ".png", ".jpg", ".jpeg"}
VERSION = "6 " + " ".join(p[2][:7] for p in PACKS + WHOLE)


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


def ours(name, keep):
    """Is this a file we want from a pack that keeps its own folders?"""
    if ".." in name.split("/") or name.startswith("/") or "/." in "/" + name or any(ord(c) < 32 or c in '<>:"|?*\\' for c in name):
        return False
    if "/" not in name and name.upper().split(".")[0] in ("LICENSE", "CREDITS", "NOTICE"):
        return True
    return any(name == k or name.startswith(k + "/") for k in keep) and Path(name).suffix.lower() in KEEP


def get_whole(pack, dest):
    name, repo, version, _, keep, single = pack
    new = dest / f"{name}.new"
    shutil.rmtree(new, ignore_errors=True)
    if single:  # most of these are pictures and videos we don't need, so ask for the notes one by one
        want = json.loads((ROOT / "tools" / "shelf_files.json").read_text(encoding="utf-8"))[name]  # every path with the fingerprint of the file that was checked

        def one(f):
            data = fetch(f"https://raw.githubusercontent.com/{repo}/{version}/{urllib.parse.quote(f[0])}")
            if hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() != f[1]:
                raise OSError(f"{f[0]} isn't the file that was checked")
            return f[0], data
        with ThreadPoolExecutor(12) as pool:
            files = list(pool.map(one, want))
    else:
        with zipfile.ZipFile(io.BytesIO(fetch(f"https://codeload.github.com/{repo}/zip/{version}"))) as z:
            if z.comment.decode("ascii", "ignore") != version:
                sys.exit(f"{repo} sent a different version than the one that was checked.")
            files = [(i.filename.split("/", 1)[1], z.read(i)) for i in z.infolist()
                     if not i.is_dir() and (i.external_attr >> 28) != 0xA and i.file_size < 2_000_000 and ours(i.filename.split("/", 1)[1], keep)]
    for path, data in files:
        to = new / path
        to.parent.mkdir(parents=True, exist_ok=True)
        to.write_bytes(data)
    if not files:
        raise OSError("nothing came")
    shutil.rmtree(dest / name, ignore_errors=True)
    new.rename(dest / name)
    return sum(1 for f in (dest / name).rglob("SKILL.md"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--dest", type=Path, default=SHELF)
    args = ap.parse_args()
    for name, repo, version, _, skills, terms, _ in PACKS:
        print(f"github.com/{repo} at {version[:10]} ({terms})" + (": " + ", ".join(skills) if skills else ""))
    for name, repo, version, terms, keep, _ in WHOLE:
        print(f"github.com/{repo} at {version[:10]} ({terms}): " + ", ".join(keep))
    if not args.yes:
        return print("\nNothing downloaded. Add --yes to get them.")
    args.dest.mkdir(parents=True, exist_ok=True)
    mark = args.dest / "have.json"
    try:
        have = json.loads(mark.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        have = {}
    packs, missed = have.get("packs", {}), []
    packs = {k: v for k, v in packs.items() if k in {p[0] for p in PACKS + WHOLE}}
    todo = [(p, "3" + p[2], get) for p in PACKS] + [(p, "4" + p[2], get_whole) for p in WHOLE]
    for i, (pack, stamp, how) in enumerate(todo):
        if packs.get(pack[0], [""])[0] != stamp or not (args.dest / pack[0]).is_dir():
            print(f"Getting {pack[0]} ({i + 1} of {len(todo)})", flush=True)
            try:
                packs[pack[0]] = [stamp, how(pack, args.dest)]
            except (OSError, zipfile.BadZipFile, KeyError, ValueError) as err:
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
    count = ""
    if args.dest == SHELF:
        print("Sorting the notes so they can be searched", flush=True)
        import skill
        count = f" and {skill.build():,} searchable notes"
    print(f"Ready. {sum(p[1] for p in packs.values())} expert skills{count} are on the shelf.")


if __name__ == "__main__":
    main()

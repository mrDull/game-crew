"""Install the community skills this kit uses. All are MIT licensed. Needs git.

  python tools/install_skills.py          shows what it would install
  python tools/install_skills.py --yes    installs into .claude/skills

Each pack is locked to the exact version that was reviewed, so a later change to
someone's repo can't reach you. Skills you already have are left alone.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PACKS = [
    ("EL4CTEO/blender-skills", "d26a1324ab74b5e1b952b1f7d5e776231d3aae8e", "skills", [
        "blender-core", "blender-scene-setup", "blender-hardsurface-modeling", "blender-sculpting",
        "blender-retopology-uv", "blender-pbr-materials", "blender-texture-baking",
        "blender-geometry-nodes", "blender-character-rigging", "blender-animation",
        "blender-game-optimization", "blender-export-pipelines", "blender-asset-qa",
        "blender-stylized-npr", "blender-environment-kits", "blender-rendering",
        "blender-lighting-lookdev", "blender-camera-framing", "blender-simulation"]),
    ("nonlooped/roblox-suite", "7c32357fc1e3957599d5959d5c8da88616e5ae8d", "", [
        "roblox-core", "roblox-networking", "roblox-vfx", "roblox-animation", "roblox-audio",
        "roblox-user-interfaces", "roblox-npcs", "roblox-physics", "roblox-gamepasses"]),
    ("AshExplained/roblox-skills", "a3a7b940f0899d4a69c1a7df625996bdfc917388", "", [
        "roblox-creator-store-security-audit", "roblox-economy-balancing",
        "roblox-publishing-discovery", "roblox-retention-monetization", "roblox-game-ux",
        "roblox-social-systems", "roblox-quest-progression-systems", "roblox-liveops-roadmap",
        "roblox-growth-marketing"]),
    ("TabooHarmony/roblox-brain", "df19f2545ec5eae64022cf22754b0ee29d6b6aa9", "skills/design", [
        "roblox-growth", "roblox-monetization", "roblox-analytics"]),
    ("guus6457/roblox-game-feel", "f2c8f3fbd4d80f1de236aab91b094b428b88b311", None, ["roblox-game-feel"]),
    ("cramjah-coder/Roblox-Lighting-CLAUDE-SKILL-Eureka-", "35d6e6cf9b9c4de30be52181fc76eb1ce167a4fb", None, ["roblox-lighting"]),
    ("mvvthw/roblox-icon-generator", "73381dd37d5b229dbc9cc4e087afda44ec2b8a43", None, ["roblox-icon-generator"]),
    ("IrisSwasgasher/Roblox-Claude-Code-Kitbash-Method", "14b37db98d67745f65e8e5abb65cf0db154087dc", "skills", ["roblox-kitbash"]),
    ("Likecheese67/voxel-skills", "5a39b558fba74750eba9c4a80de0fc76f4536d18", "skills", [
        "voxel-creatures", "voxel-items", "voxel-objects", "voxel-creatures-vfx"]),
    ("SalvatoreCampagnese/unslop-skill", "d16fe29e08bd285d611f7a40138e36bdbe809b68", None, ["unslop"]),
]


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, stdout=subprocess.DEVNULL)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--dest", type=Path,
                    default=Path(__file__).resolve().parent.parent / ".claude" / "skills")
    args = ap.parse_args()
    for repo, commit, _, skills in PACKS:
        print(f"\ngithub.com/{repo} at {commit[:10]}")
        for skill in skills:
            print(f"  {skill}" + ("  (already here, skipping)" if (args.dest / skill).exists() else ""))
    if not args.yes:
        print("\nNothing installed. Add --yes to install.")
        return
    if not shutil.which("git"):
        sys.exit("git isn't installed.")
    added = 0
    for repo, commit, folder, skills in PACKS:
        with tempfile.TemporaryDirectory(**({"ignore_cleanup_errors": True} if sys.version_info >= (3, 10) else {})) as tmp:
            git("init", "-q", cwd=tmp)
            git("fetch", "-q", "--depth", "1", f"https://github.com/{repo}", commit, cwd=tmp)
            git("checkout", "-q", "FETCH_HEAD", cwd=tmp)
            for skill in skills:
                target = args.dest / skill
                if target.exists():
                    continue
                if folder is None:  # the whole repo is one skill, so take only the parts it uses
                    target.mkdir(parents=True)
                    shutil.copy(Path(tmp) / "SKILL.md", target / "SKILL.md")
                    for part in ("references", "scripts"):
                        if (Path(tmp) / part).is_dir():
                            shutil.copytree(Path(tmp) / part, target / part)
                else:
                    shutil.copytree(Path(tmp) / folder / skill, target)
                shutil.copy(Path(tmp) / "LICENSE", target / "LICENSE")
                added += 1
    print(f"\nInstalled {added} skills in {args.dest}. Restart Claude Code to load them.")


if __name__ == "__main__":
    main()

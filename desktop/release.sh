# Publishes the kit as an update: bash release.sh "what changed"
set -e
cd /home/claude/kit-tests; bash pack.sh; cd /home/claude/desk; bash build.sh
R=/home/claude/game-crew; cd $R; git pull -q --ff-only; rm -rf crew update pictures; cp -r /home/claude/pictures pictures; mkdir crew update desktop -p
T=$(mktemp -d); unzip -q /home/claude/roblox-studio-kit.zip -d $T; cp -r $T/roblox-studio-kit/. crew/
cp -r /home/claude/desk/{app,build.sh,pack.mjs,fixlinks.py,NEWS.md,release.sh} desktop/; cp /home/claude/exe/__main__.py desktop/
F=$(python3 -c "import json;print(json.load(open('/home/claude/desk/extra/kit.json'))['file'])"); cp /home/claude/desk/extra/kit.pyz update/$F; cp /home/claude/desk/extra/kit.json update/latest.json
if (unzip -Z1 update/$F; find . -path ./.git -prune -o -type f -print) | grep -iE "parked|reports/|/data/|\.env"; then echo "PRIVATE FILES, stopping"; exit 1; fi
git add -A; git commit -qm "$1"; git push origin main 2>&1 | tail -1

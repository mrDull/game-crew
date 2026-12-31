set -e
cd /home/claude/desk
# the kit, zipped so Python can run it directly
python3 - <<'P'
import hashlib, json, shutil, sys, time, zipfile
from pathlib import Path
Path('extra').mkdir(exist_ok=True); build = int(time.strftime('%y%m%d%H%M', time.gmtime())); notes = Path('NEWS.md').read_text(encoding='utf-8').strip(); src = zipfile.ZipFile('/home/claude/roblox-studio-kit.zip'); h = hashlib.sha256()
with zipfile.ZipFile('extra/kit.pyz', 'w', zipfile.ZIP_DEFLATED) as z:
    z.write('/home/claude/exe/__main__.py', '__main__.py')
    for n in sorted(src.namelist()):
        d = src.read(n)
        if n.endswith('app/news.json'): d = json.dumps({'build': str(build), 'text': notes}).encode()
        h.update(n.encode() + d); z.writestr('kit/' + n.split('/', 1)[1], d)
    z.writestr('version', h.hexdigest()[:16])
shutil.copy('/home/claude/exe/app.png', 'extra/app.png'); print(h.hexdigest()[:16])
k = Path('extra/kit.pyz').read_bytes(); shell = json.loads(Path('app/package.json').read_text())['needs']  # the oldest app that can run this kit
Path('extra/kit.json').write_text(json.dumps({'build': build, 'file': f'kit-{build}.pyz', 'size': len(k), 'sha256': hashlib.sha256(k).hexdigest(), 'shell': shell}))
P

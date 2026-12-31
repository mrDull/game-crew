"""Links in the packed app must stay inside it. Turns the ones pointing at the build machine into relative ones, then checks them all."""
import os, sys
app, src = os.path.realpath(sys.argv[1]), "/home/claude/desk/mac/python"
n = 0
for top, ds, fs in os.walk(app):
    for f in ds + fs:
        p = os.path.join(top, f)
        if not os.path.islink(p): continue
        to = os.readlink(p)
        if to.startswith(src):
            os.unlink(p); os.symlink(os.path.relpath(app + "/Contents/Resources/python" + to[len(src):], top), p)
        n += 1; to = os.readlink(p); real = os.path.realpath(p)
        assert not to.startswith("/") and real.startswith(app + "/") and os.path.exists(real), (p, to)
print(n, "links fine")

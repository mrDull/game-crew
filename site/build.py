"""Writes public/index.html. Run it after changing any words: python3 site/build.py"""
from pathlib import Path
OUT = Path(__file__).resolve().parent / "public"
M = ["..###..", ".##....", "##.....", "##.....", "##....#", ".#####.", "..###.."]
col = lambda n: "#ffe9a8" if n < 5 else "#ffc94d" if n < 8 else "#f0a42b"
moon = "".join(f'<rect x="{c*50+2}" y="{r*50+2}" width="46" height="46" rx="9" fill="{col(c+r)}"/>' for r, row in enumerate(M) for c, ch in enumerate(row) if ch == "#") + '<rect x="252" y="102" width="46" height="46" rx="9" fill="#fff"/>'
mark = f'<svg viewBox="0 0 350 350" aria-hidden="true">{moon}</svg>'
night = [
    ("11:40 PM", "You say what you want", "“The shop looks bare. Make it feel like a real diner.” The art director shows you a picture first. You say yes and go to bed.", "An empty room with a checkered floor, at night"),
    ("12:20 AM", "It gets blocked out", "Plain gray shapes go in first, so the sizes and the walking space are right before anyone makes something pretty.", "The same room filled with plain gray boxes"),
    ("2:10 AM", "The real models go in", "Some come from the free library. The rest get made from scratch in Blender. All of it lands in your game in Roblox Studio.", "The room with a kitchen, a counter and tables, still dark"),
    ("4:30 AM", "Lights on, then it gets judged", "Lighting, effects and sound go in. A critic scores the work, a tester plays it, and weak parts get sent back to be fixed.", "The diner lit up warm with string lights and a glowing sign"),
    ("7:15 AM", "You wake up to it", "Before and after pictures are waiting for you. Keep it, ask for changes, or say no.", "The finished diner in morning sun"),
]
steps = "".join(f'<div class="step" data-frame="{i}"><div><time>{t}</time><h2>{h}</h2><p>{p}</p><img class="still" src="/night-{i}.webp" alt="{a}" width="1800" height="1260" loading="lazy"></div></div>' for i, (t, h, p, a) in enumerate(night))
frames = "".join(f'<img data-at="{i}" src="/night-{i}.webp" alt="" width="1800" height="1260"{" class=on" if i == 3 else ""}{" fetchpriority=high" if i == 3 else ""}>' for i in range(5))
views = [("crew", "Crew", "One lead and sixteen specialists, each with a single job. You can give each one a different AI."),
         ("level", "Level up", "Fix the game you already have. Pick what bothers you, like a bare map or boring menus, and press Go."),
         ("ideas", "Ideas", "They check what’s growing on Roblox, pitch a few games and throw out the weak ones."),
         ("library", "Library", "Search models, surfaces and sounds. Press Add and it’s in your project, sized for a Roblox player."),
         ("review", "Review", "Everything they make comes to you as a picture. Draw on it to show what you want changed.")]
tabs = "".join(f'<button type="button" role="tab" id="t-{k}" aria-controls="view" aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}" data-src="/{k}.webp" data-say="{d}">{n}</button>' for i, (k, n, d) in enumerate(views))
html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Afterdark, AI automation for Roblox Studio</title>
<meta name="description" content="A crew of AI agents that builds your Roblox game in Studio and Blender while you’re away. You say yes or no.">
<meta property="og:title" content="Afterdark">
<meta property="og:description" content="AI automation for Roblox Studio. Your crew works after dark.">
<meta property="og:image" content="https://afterdark.ilyfredo.com/og.png">
<meta property="og:url" content="https://afterdark.ilyfredo.com/">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0a0e22">
<link rel="icon" href="/icon.png">
<link rel="preload" href="/bricolage.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/site.css">
<script src="/site.js" defer></script>
</head>
<body>
<header><a class="brand" href="/">{mark}Afterdark</a><a class="quiet" href="#get">Download</a></header>
<main>
<section class="story">
<div class="stage" aria-hidden="true">{frames}<p class="credit">Made in Blender with free models that come with Afterdark</p></div>
<div class="words">
<div class="step hero" data-frame="3"><div>
<h1>Your Roblox game gets built while you sleep</h1>
<p>Afterdark is AI automation for Roblox Studio. Tell a crew of AI agents what you want. They model it, build it and test it. You say yes or no.</p>
<a class="button" href="#get">Get Afterdark</a>
<img class="still" src="/night-3.webp" alt="A little diner at night, lit by string lights" width="1800" height="1260">
</div></div>
{steps}
</div>
</section>

<section class="lineup">
<div class="wrap"><h2>6,545 free models, ready to drop in</h2><p>Plus 2,937 photo-real surfaces and thousands of sounds. Every model is free to use in your game, and already the right size for a Roblox player.</p></div>
<img src="/lineup.webp" alt="A row of models from the library: a shop, a pirate ship, a burger, an elephant, a train and more" width="2800" height="620" loading="lazy">
</section>

<section class="inside wrap">
<h2>This is where you run it</h2>
<div class="tabs" role="tablist" aria-label="Parts of the app">{tabs}</div>
<figure id="view" role="tabpanel" aria-labelledby="t-crew"><figcaption aria-live="polite">{views[0][2]}</figcaption><img src="/crew.webp" alt="The Crew page in Afterdark" width="1600" height="1000" loading="lazy"></figure>
</section>

<section class="video wrap">
<div><h2>Can’t explain it? Show them a video</h2><p>Paste a YouTube or TikTok link, or attach a clip, and say which part you mean. Your crew goes through it frame by frame, works out why it feels good, and uses that to make your own.</p></div>
<div class="film" aria-hidden="true">{"".join(f'<span style="--n:{i}"></span>' for i in range(6))}</div>
</section>

<section class="facts wrap">
<div><h2>What it won’t do</h2><ul><li>Publish your game, post for you, or buy ads</li><li>Spend your Robux or your money</li><li>Start a big change before you’ve seen a picture of it</li><li>Move your files off your computer, except what your AI needs to see to do the job</li></ul></div>
<div><h2>What you need</h2><ul><li>A Mac with an Apple chip, or a Windows PC</li><li>Roblox Studio and Blender, both free</li><li>An AI to run it: Claude, ChatGPT or Gemini</li><li>Your computer on while they work</li></ul></div>
</section>

<section class="get" id="get">
<div class="wrap">{mark}<h2>Almost ready to download</h2><p>The first public version for Mac and Windows is being finished. It’ll be right here.</p></div>
</section>
</main>
<footer class="wrap"><p>Afterdark isn’t made by or connected to Roblox, Anthropic, OpenAI or Google.</p><a href="https://ilyfredo.com">Made by Fredo</a></footer>
</body>
</html>
'''
(OUT / "index.html").write_text(html, encoding="utf-8")
print("wrote", len(html))

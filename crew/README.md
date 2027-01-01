# Afterdark

AI automation for Roblox Studio. An AI crew that makes Roblox games on your computer, built around one goal: high quality games people keep playing. They find an idea worth making, build it in Roblox Studio, test it, and keep improving it from real numbers. It uses your own Claude plan.

## Setup

**Windows:** Unzip `Afterdark Windows.zip`, keep the folder somewhere permanent and open `Afterdark.exe` in it. To keep it in your taskbar, right-click its icon there and pick Pin to taskbar.

**Mac (Apple chip):** Unzip `Afterdark Mac.zip`, drag Afterdark to Applications and open it. The first time, macOS blocks it because it isn't from a registered Apple developer. Go to System Settings, Privacy & Security, scroll down and press Open Anyway.

Everything it makes goes in the `Afterdark` folder in your home folder. If you had it back when it was called Game Crew, it keeps using your `Game Crew` folder. It brings its own Python. Then:

1. In Afterdark, open Settings. Next to Claude, ChatGPT or Gemini, press Install, then Sign in. One is enough.
2. In Roblox Studio, open a game, then Assistant Settings > MCP Servers, and turn on Studio as an MCP server.
3. Back in Settings, press Check now. It should say Roblox Studio is connected and name your open game.

## Claude, ChatGPT and Gemini

- Each one runs through its own company's program (Claude Code, Codex, Antigravity CLI) with your own plan. This app never sees a password.
- Pick who's in charge in Settings, or pick one for a single job in New task. Switch in the middle of a chat and the new one gets what was said.
- Mix them: on Crew, pick the AI each member runs on, even a certain model. The lead hands them their part and checks the result.
- When a plan runs out, another one takes over the job. You can turn that off.
- All three follow the same rules: they write only in the game folders, and uploads, store models and credits always ask you.
- Claude can put several crew members on a job at once. ChatGPT and Gemini play each role one at a time.
- Spending limits only count Claude, because the others don't say what a job cost. Their jobs stop after 2 hours instead.

A newer version updates the app and keeps your games, models, ideas and any rules you changed. Closing the window stops the app, unless the crew is working and you tell them to keep going.

You can also run it without the app window: `python app/server.py` opens it in your browser (Python 3.9 or newer).

The commands load the lead's rules by themselves. To use them in normal chat too, make a file called `CLAUDE.md` in this folder with one line in it: `@playbook/lead.md`

Work on a copy of any game you care about until you trust it.

## The base game

`base/BaseGame.rbxlx` is a working Roblox game: throw, collect critters, earn, upgrade, rebirth. Open it in Studio and press Play. Your games start from it, so saving, menus and the shop are done before you begin. `base/README.md` says what to change first.

## The app

| Page | What it's for |
|---|---|
| Home | Say what you want, see what needs you, who's working and what just happened |
| Chat | Talk to the lead. Yes or no questions show up here |
| Jobs | Everything running or waiting. Press Start working to leave them to it |
| Peek | See their prompts, their thinking, and every step with what came back |
| Review | Look at what they made. Say yes, or draw on the picture and send it back |
| Ideas | Pick genres and rules, get pitches, compare them, pick a look, say yes |
| Create | Models, effects, thumbnails, icons and clips from a sentence or a picture |
| Library | 6,500 free models, 2,900 surfaces, 10,000 sounds, 4,900 songs, pictures of real games, your own packs, plus everything your crew made, plus Creator Store search |
| Games | Each game's plan and what's next |
| Market | Which games are growing, which are new, full charts, genres with room |
| Live numbers | How your published games do next to others, and what to fix |
| Money | What each project made and cost |
| Crew | Who does what, and the rules they go by |
| Settings | Which Claude, how hard they think, when they ask you, colors, sounds |

- Ctrl+K jumps anywhere. Pause all stops everyone, and jobs pick up where they were.
- They only change your open game if you check that box or start something that says so. Uploads, store models and credits always ask.
- What you say in Review goes to whoever works next, so they stop repeating what you didn't like.
- Growth on Market needs a check from about the same time yesterday. Press Check again once a day, or let autopilot do it.
- The free models are by Kay Lousberg (KayKit), Kenney and Quaternius, public domain. They download one at a time or by the pack.
- Surfaces are from Poly Haven and ambientCG. Sounds and music are from OpenGameArt, Kenney, UI SFX and roblox-ai. All CC0, mostly through the zuujis-cc0 copies on GitHub, and every file is locked to the version that was checked.
- Pictures of real games and links to creators' posts come from github.com/isaiahagi/roblox-ai. They belong to their makers, download one at a time to your computer, and never go in a game.
- The menu fonts in `blender/fonts` are Fredoka, Montserrat and Press Start 2P, under the SIL Open Font License. Their notice is in that folder.

To show the crew a video, paste its link in the chat or attach the file, and say which part you mean. They look at it frame by frame. `/watch` does the same and saves a breakdown. To have them study a topic on YouTube, type `/study` and the topic. It reads what people say in the top 20 videos and updates `playbook/videos.md`. The free programs that open videos download by themselves the first time.

It only listens on this computer. Don't forward its port to the internet.

## Working while you're away

- They never publish, post or buy anything on their own.
- Settings has four levels for what they can do without asking: Ask every time, Normal, Automatic and Dangerous. Dangerous never asks about anything, so back up first.
- It gets the newest version from GitHub when you open it. You can turn that off in Settings.
- They only change a game if you name it under More options. Use a copy.
- They stop when the time or the amount you picked runs out, or after three jobs fail in a row.
- If your Claude plan hits its limit, they wait and try again.
- Keep the PC on and the app's window open. On Windows the app keeps the PC awake. Closing a laptop lid still stops it.

## From your phone

Claude Code has its own phone control. In this folder, run `claude remote-control`, then open the link or scan the code with the Claude app. Your PC does the work and you can approve things from your phone. It needs a Pro plan or higher, and it's a separate chat from the app's.

Type `/build`, `/ideas` and the other commands there the same way.

## Blender

1. Install Blender 5.2 or newer from blender.org.
2. Test it: `python tools/blender.py blender/example_pizza.py models/pizza`. You should get three FBX files, renders and a smoke flipbook.
3. On Home, press Download next to Get the expert shelf. It fills `data/shelf` with 384 skills and 4,400 notes. `python tools/install_skills.py` lists every one.
4. Optional, to watch it work in an open Blender window: add the official Blender connector from Claude's connector directory and its add-on from lab.blender.org/mcp-server.

To let agents upload models without the Import window, make an Open Cloud key with Assets read and write, then set `ROBLOX_ASSET_KEY` and `ROBLOX_CREATOR` (`user:YOUR_ID` or `group:YOUR_ID`). It still needs `--yes` for each upload.

## Commands

| Command | What it does |
|---|---|
| `/ideas` | Trends, 5 pitches, critic, best 3 for you to pick from |
| `/build <idea>` | Spec, style, playable core, then the full game. Stops for you 3 times |
| `/bare` | Finds out why your game looks empty and fixes it, one finished corner first |
| `/menus <look>` | Rebuilds every menu in the style of today's hits |
| `/match <picture>` | Matches the quality of a picture you like, with your own design |
| `/teardown <game>` | Takes a game apart and remembers how it's made |
| `/restyle <look>` | Gives the open game a whole new look, one corner first |
| `/comeback` | Finds where players quit and gives them a reason to return |
| `/surfaces <place>` | Makes brick, wood, tile, rust, grass and more, real or painted |
| `/launch <game>` | A day by day launch plan with everything written |
| `/polish <focus>` | Finds and fixes the biggest problems in a game you already have |
| `/money <target>` | Picks what should earn next and fills the board |
| `/pack <theme>` | Makes a model pack to sell, from research to listing |
| `/liveops <universe id>` | Reads your live numbers and says what to fix first |

## Making games people keep playing

- `playbook/engagement.md`: is it fun, the first five minutes, reasons to come back
- `playbook/growth.md`: how Home picks games, the kids gate, launch stages, what to fix first
- `roblox/OnboardingFunnel.luau`: put it in every game to see where new players quit

The commands use these already. You can also just ask, like "run the launch check on my pizza game".

## Trend history

Growth needs snapshots over time. Autopilot takes one every 6 hours. You can also press Check again on Market.

## Meshy (optional)

For models that are hard to build in Blender. Studio's built-in AI is turned off in Afterdark, because what it makes isn't good enough. Meshy can work from concept art and hit a triangle target, but needs a paid plan for its API key.

```powershell
npx add-mcp @meshy-ai/meshy-mcp-server --env 'MESHY_API_KEY=${MESHY_API_KEY}'
```

Run `/mcp` after and check its name. If it isn't `meshy`, change that name in `.claude/settings.json` so it still asks before spending credits.

## Live numbers (optional)

Make an API key on the Creator Dashboard for one game, with only `universe-analytics` > `universe.analytics:read`. Put it in the `ROBLOX_ANALYTICS_KEY` environment variable. Don't paste it in chat or save it in this folder.

## Brain

Crew, then Brain. Search everything the crew can look up, and see what they learned. Their own notes are plain linked files in `data/brain`: in Obsidian, pick Open folder as vault and choose that folder. `python tools/skill.py ask "question"` does the same search in Terminal.

## Making it yours

`playbook/` is what the agents read before doing anything. Edit it whenever they do something you don't like. It matters more than anything else in here.

## Credits

The expert shelf is downloaded from its makers, never bundled here. Thank you to RoDesigner, SyphoDev on YouTube, EL4CTEO, Oddblock Studios, LihFolk (LihFolk Vault V2, CC BY 4.0), m4bwav, AshExplained, Likecheese67, cramjah-coder, mvvthw, SalvatoreCampagnese, jestermaxdelta, Frxctured (VFXmith), zriptic, MarkRuiz00, TemporaryLooker22, TabooHarmony, Flowerpotqq, rondorkerin, gamedev-skills, 0CE4NS, rodrigo-guerraa, andrian-syh, Filhao2019, zawarudoovaheaven (gamedev-vault, CC BY 4.0), MintCodes, Matt-Hulme, luisMDev and laSenu. Each pack's license is in its folder. jestermaxdelta's and luisMDev's packs are public on GitHub without a license file.

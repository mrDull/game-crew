# Quality bar

`playbook/look.md` is the bar for how a game looks, with the numbers. `playbook/styles.md` covers every style and theme. The list of hard fails in it beats everything here.

## Art

Make models in Blender first. Read `playbook/blender.md` before making any. It replaces the order of routes in the modeler's own instructions.

- One style sheet per game. Most AI-made games look cheap because every asset comes from a different style. The art-director writes it with `tools/style.py`: palette (5 to 14 named colors), accent, shapes, light, what's never allowed and the anchors. The tools read `style.json`, people read `style.md`. Nobody else changes it.
- Pick 3 anchor models first. Every later model gets screenshotted next to them.
- The silhouette should read from across the map on a phone.
- Put the detail where the player looks. Background props stay simple.
- Lighting before more props. Set time of day, ambient color, atmosphere and one focal light, then judge the map.

### Which tool for which art

Pick one style per game and stay in it. `playbook/skills.md` says where each skill is.

| Job | Skill |
|---|---|
| Studded cube creatures, bosses, weapons, chests | `voxel-creatures`, `voxel-items`, `voxel-objects` |
| Props and machines that look boxy | `roblox-kitbash` |
| Smooth, rounded, toy-like models | `playbook/blender.md` |
| Blocky pets and animals with moves | `blockforge` |
| Pets that evolve | `beastforge` |
| Outlined 2D icons for menus and passes | `roblox-stud-icons` |
| A map that looks flat | `roblox-lighting` |
| An action that feels weak | `juice-principles` |

The voxel skills ask questions in Spanish by default. Tell them the language. Their particle picture ids belong to their author, so upload your own copies, with the owner's yes.

### Triangle budgets

Roblox's hard cap is 20,000 per mesh. These targets are well under it for phones.

| Model | Target |
|---|---|
| Small prop repeated often | 500 |
| Normal prop | 1,500 |
| Interactive or held item | 3,000 |
| Hero object | 8,000 |

Reuse the same mesh instead of making near copies. Use simple collision on anything players don't need to climb.

## Code

- The server decides everything that matters: currency, damage, inventory, purchases, rewards.
- Every remote checks type, range, ownership, distance and rate.
- `ProcessReceipt` grants once and only confirms after the grant is saved.
- Player data uses session locking, retries, autosave and save on shutdown.
- Disconnect events and destroy instances when a player leaves or a round ends.
- `--!strict` in new modules.

## UI

- The style page in `playbook/styles/` says what menus look like in this game. Make the art with `blender/uikit.py kit <folder> --game <slug>`: it draws every button, window, slot and bar in that style and writes the `Theme.luau` that uses it. For bright studded games the `studui` kit on the shelf works too. `base/src/client/Ui.luau` is only a starting frame, plain on purpose: never ship it as it is.
- Design for a phone first. Big tap targets, nothing under the thumbstick or jump button.
- Scale and constraints, not fixed offsets.
- Every press answers with movement and sound within a frame or two.
- One main action per screen.

## Feel

Every core action gets at least three of these: animation, sound, particles, camera movement, number popup, haptics.

## Doesn't look AI-made

Players and buyers skip anything that looks generated. Before showing work:

- Every color, font and shape has a reason from the game's own world, written in `style.md`. If any game could use it, change it.
- No purple gradients, glowing outlines on everything, emoji as icons, or five fonts.
- In-game text sounds like a person in that world. No "Embark on an epic journey".
- Shapes vary. Same-size rounded cards everywhere is the giveaway.
- Run the `unslop` skill on menus, store pages and descriptions. Fix what it finds, but keep anything chosen on purpose.

## Ready to look at

Before the owner sees any place or menu:

- [ ] `roblox/LookCheck.luau` run, and everything it named fixed or explained
- [ ] Four screenshots next to two top games: spawn, main spot, farthest corner, menu on a phone
- [ ] Nothing plain bigger than 12 by 12 studs, no empty third in any picture
- [ ] No default gray, light, font or button
- [ ] Critic gave it 8.5 or more, or the owner is told the real score

## Ready to ship

- [ ] New player reaches the first reward with no help
- [ ] No errors in the server or client output for a full session
- [ ] Leave and rejoin keeps data
- [ ] Works on a phone-sized screen
- [ ] Tested with at least two players
- [ ] Reviewer has no critical issues open
- [ ] A real person who hasn't seen it has played it

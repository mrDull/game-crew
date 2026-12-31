# Cartoon and rounded, done right

It should look like a toy you want to squeeze. It fails when it's just simple instead of simplified on purpose.

**Shapes.** Start from the real thing, keep three features, make one of them far too big. Everything is a bit fatter at the bottom or the top, never straight up and down. Lean things 2 to 5 degrees, curve posts, swell roofs. Bevels are big: 10 to 20% of the thickness, 2 or 3 segments, so edges catch a soft line of light. In `rbx.py` use `segments=2`, a high `bevel`, `taper` on almost every box and `wonk=1.5`.

**Surfaces.** No texture. Color runs light at the top to darker and slightly more colorful at the bottom, about 15 to 20% apart. Where parts touch it's darker. A lighter band on the edges. `finish()` does all three, so model it, don't fake it with plain Parts.

**Color.** Shade is never gray or black: push it toward blue or purple. Pick a warm family and a cool one, one leads. The ground is calmer than what stands on it, so players and items pop. Test it in gray: ground, buildings and items should be three clearly different grays.

**Light.** Soft lighting style, around 10 or 14:30, sun from the side. Sunny: Brightness 2.5, shade tinted blue-purple, saturation up 0.1 to 0.15, light haze the color of the sky. A gentle bloom with a high threshold.

**World.** Big round trees in clumps of three. Paths that curve and widen. Clouds as real shapes. Everything has a face or a personality somewhere: a sign with eyes, a mushroom that bounces when you touch it.

**Menus.** Round, bouncy, thick letters with a colored outline, not black. Icons drawn with the same fat shapes as the world.

**Effects and sound.** Solid shapes that pop and shrink: puffs, stars, rings. Squash and stretch on everything. Boings, pops and wood taps.

**Looks cheap when:** SmoothPlastic with one flat color, thin legs and handles, perfect straight rows, pure red and pure green, noon light, a detailed realistic prop from the store next to it.

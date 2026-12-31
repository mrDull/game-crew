# Voxel, done right

The grid is the style. Break it once and the whole game looks wrong.

**One cube size** for each kind of thing, written in `style.md`: for example 0.25 studs for creatures and items, 1 stud for buildings, 4 for ground. Never rotate cubes off the grid, except a whole object that's thrown or spinning.

**Shapes.** Read as a black shape at 96 pixels. Head a third to half of the body. Every limb at least 2 cubes thick. One feature sticks out: ears, horn, hat, tail. Steps, not slopes. Uneven steps look alive, perfect stairs look like a mistake.

**Color each cube.** One main color with 3 to 5 shades of it spread in clumps, lighter on top, darker below. A few cubes of the neighbor color where two materials meet. Never random noise on every cube.

**Eyes** are 2 by 2 or bigger, dark with one light cube, far apart and low on the face.

**Keep it light.** Join cubes into one mesh and delete the faces inside. A creature stays under about 3,000 triangles. Never build a creature out of hundreds of Parts.

**World.** Ground in layers: grass cap, dirt, stone with ore. Cliffs in steps of 1, 2 and 3. Trees as chunky clouds of cubes with gaps you see light through.

**Light.** Soft, 9 to 11 or 15 to 17. Darken inside corners in the color, since that soft corner shade is what makes voxel look rich.

**Menus.** Pixel font or a square bold one, square corners, borders in whole pixels, icons drawn on a 16 or 32 grid and scaled by whole numbers.

**Effects.** Cubes that burst, fall, bounce once and shrink.

**Looks cheap when:** two cube sizes in one model, smooth meshes mixed in, blurred pixel icons, one flat color, or a tiny face.

More: `data/shelf/voxel/skills/voxel-creatures/SKILL.md`.

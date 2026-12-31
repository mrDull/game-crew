---
description: Update far enemies and projectiles less often so the server breathes
argument-hint: <distance, or leave empty for 90 studs>
---

Read `playbook/lead.md` and `playbook/method.md` first and follow them.

From the owner: $ARGUMENTS

**Scripter.** The place is open in Studio.

1. Count how many times a second the server updates every moving thing: enemies, pets, projectiles. Write it down by type.
2. Anything farther than the distance above from every player drops to about 15 updates a second, sharing one loop, spread out so they don't all land on the same frame.
3. The moment someone shoots it, touches it or comes near, put it at its true spot and back to full speed before the hit is checked.
4. Smooth it on the client so nobody sees a step.
5. Test: hit a far one, walk up to one, watch from the edge of the distance. Count again.

Don't publish. Finish with the before and after, the final values, how to undo it, and one thing for the owner to check.

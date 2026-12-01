# Fidelity (hand fix 2026-11-07: rows for the parts changed)

| object | scene.py names | present | count (video / scene) | shape matched | colour matched | notes |
|---|---|---|---|---|---|---|
| clear lemon-tea cup | tea_cup | Y | 1 / 1 | Y | Y | same pose, rim, frustum glass and lemon wedges; hidden collision walls now octagonal, floor box visual only |
| lemon tea | tea | Y | 1 / 1 | Y | Y | amber liquid (rss.liquid) inside the cup; level lower than the clip (about 5 mm vs about a third of the cup), see below |

## Known differences

- The tea level is far lower than in the clip. A deep MPM column compresses and drifts past the rest bar, and a dynamic cup floor lets Isaac's grain check sink it, so the tea is a thin layer on the tabletop inside the cup's walls.
- The preview / tiled renderer draws the glass opaque white, so the tea is not visible through it in the compares; its colour is set in dressing.py (0.44, 0.21, 0.025).

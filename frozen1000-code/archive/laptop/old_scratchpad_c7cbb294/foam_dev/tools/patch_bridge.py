import sys
p = sys.argv[1]; s = open(p).read()
assert "SOFT_COLLIDER_SMOOTHING_M" not in s, "already patched"
const = '''

SOFT_COLLIDER_SMOOTHING_M = 2.0e-5
"""Cap [m] on ``penalty_smoothing_half_distance`` of a soft body that is a collider (an SDF) (dev/foam, 2026-11-07).

On a deformable SDF collider SuperDex starts the penalty **at the surface**: ``penalty_threshold_default`` and
``penalty_threshold_extra_padding`` have no effect there (measured, 019fe9aa's 74 x 156 x 6 mm foam pads stacked
on the bench: bit-identical pitch for a threshold of -1, 0, 0.2, 1, 2.3 and 4 mm, padding 0-3 mm, a collider-less
upper pad). Only the smoothing moves the contact, and it moves it *inside*: a resting pad sinks into the one below by
about 0.3-0.45 x the smoothing (0.2 mm: 0.05-0.09 mm, pitch 5.92-5.95 mm; 1 mm: 0.19-0.23 mm; 3 mm: 0.45-0.56 mm;
None = the engine's 5 mm: 0.67-0.85 mm, pitch 5.23 mm; 0: 0.0005 mm). So no authored stand-off survives the settle
and every stack packs at or inside the surface. Capped, a stack rests in contact 8-15 um deep (15 pads at 2e-5 m),
as still as before. ``ROBOSIMSTUDIO_SOFT_COLLIDER_SMOOTHING`` overrides the cap; ``off`` keeps the stated value."""

_LOG = logging.getLogger(__name__)
_WARNED_THRESHOLD: set[str] = set()


def _soft_collider_smoothing() -> float | None:
    raw = os.environ.get("ROBOSIMSTUDIO_SOFT_COLLIDER_SMOOTHING", "").strip().lower()
    if raw in ("off", "none"):
        return None
    try:
        return float(raw) if raw else SOFT_COLLIDER_SMOOTHING_M
    except ValueError:
        return SOFT_COLLIDER_SMOOTHING_M


def _note_soft_threshold(name: str, params: dict) -> None:
    """Once per body: a soft body's contact_threshold / contact_padding sets no gap to another deformable."""
    if name in _WARNED_THRESHOLD:
        return
    _WARNED_THRESHOLD.add(name)
    stated = {k: params[k] for k in ("contact_threshold", "contact_padding") if params.get(k) is not None}
    _LOG.info(
        "soft body %r states %s: on SuperDex these set no gap between it and another deformable resting on it (a "
        "soft collider's contact starts at its surface). Stack soft bodies in contact, not apart.", name, stated)
'''
anchor = "\n\nWELD_COINCIDENCE = 1.0e-3"
assert anchor in s
s = s.replace(anchor, const + anchor, 1)
old = '''        experimental.collider_type = {"sdf": physics.ColliderType.SDF, "none": physics.ColliderType.NONE}[collider]
        if collider == "sdf":
'''
new = '''        experimental.collider_type = {"sdf": physics.ColliderType.SDF, "none": physics.ColliderType.NONE}[collider]
        if collider == "sdf":
            # Another deformable rests on this SDF at or inside its surface whatever the threshold says (see
            # SOFT_COLLIDER_SMOOTHING_M): cap the smoothing, the only figure that moves that contact.
            cap = _soft_collider_smoothing()
            stated = params.get("contact_smoothing")
            if cap is not None and float(soft.contact.penalty_smoothing_half_distance) > cap:
                soft.contact.penalty_smoothing_half_distance = float(cap)
                _LOG.info("soft body %r: collider smoothing %s -> %.2g m (a soft collider has no stand-off)",
                          soft.name, "engine default" if stated is None else f"{float(stated):.2g} m", cap)
            if params.get("contact_threshold") is not None:
                _note_soft_threshold(soft.name, params)
'''
assert s.count(old) == 1
s = s.replace(old, new, 1)
open(p, "w").write(s)
print("patched", p)

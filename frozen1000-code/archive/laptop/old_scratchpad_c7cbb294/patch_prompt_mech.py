"""Prompt update for the two new mechanisms (user-approved 2026-11-06): buttons/switches on moving devices,
rss.stick(restick=True). Applies to runner/prompt.md and runner/prompt_mechanisms.md; no braces added (prompt.md
goes through str.format)."""
import re, sys, shutil
for p in sys.argv[1:]:
    t = open(p).read(); o = t
    shutil.copy(p, p + ".bak_mech1106")
    stick_old = ("   or a seal need the sheet or bag on SuperDex: `physics=rss.SEAL_500HZ`.\n")
    stick_new = stick_old + (
        "   A label, sticker or tape piece that starts AWAY from what it goes on (on its backing strip, in a roll, on the\n"
        "   table) and is pressed on in the clip, or one peeled and pressed back: `rss.stick(name, sheet, on=<body>,\n"
        "   break_force=..., state=\"peeled\", restick=True)` keeps the adhesive live -- a sheet node bonds where it is\n"
        "   pressed within ~1 mm of the body (after it has been ~8 mm away since it last let go), so it sticks when carried\n"
        "   over and pressed on, peels bond by bond, and sticks again. The task checks it with the same mechanism_state\n"
        "   measure (value \"stuck\"; the start state is peeled, so the check does not hold at the start). Needs the sheet\n"
        "   on SuperDex (rss.sheet with physics=rss.SEAL_500HZ); VBD rss.tape / rss.paper cannot. A sheet built stuck is\n"
        "   laid where it RESTS on the body, never hovering above it.\n")
    assert t.count(stick_old) == 1, (p, "stick anchor"); t = t.replace(stick_old, stick_new)
    dev_old = re.compile(r"The device must be static \(a machine, a printer, a wall panel; `on=None` is the world\); a button on a phone or\s+any free body is not supported yet \(say so in REPORT\.md and fake nothing\)\.")
    dev_new = ("The device may be static (a machine, a printer, a wall panel; `on=None` is the world) or MOVE: a free body (a\n"
               "   hand-held drill, a phone turned over, a speaker held up, a breaker carried in a batch) or a link of an\n"
               "   articulated asset (`on=\"printer/panel\"`); the cap's slide or the lever's hinge rides the device. The cap or\n"
               "   lever is its own free part built where it rests on the device, never a link inside an asset (an asset's own\n"
               "   key link stays as the asset built it). A moving device must be on MuJoCo.")
    t, n = dev_old.subn(dev_new, t); assert n == 1, (p, "device anchor")
    na_old = re.compile(r"buttons or switches on a moving\s+body \(a phone's side keys, a remote's buttons\); ")
    t, n = na_old.subn("", t); assert n == 1, (p, "moving-body limit")
    st_old = re.compile(r" and sticking a piece that starts away from its target \(rss\.stick bonds a sheet\s+built in place\)")
    t, n = st_old.subn("", t); assert n <= 1, (p, "stick-away limit")
    open(p, "w").write(t)
    print(p, "updated", len(o), "->", len(t))

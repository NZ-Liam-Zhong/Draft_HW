## Rules
This session adds no mechanisms: leave any existing rss.snap/screw/seal/... exactly as they are.

## Retrofit repair prompt (ADJUSTMENT v2: Isaac in the loop)

ADJUSTMENT SESSION (not a mechanism job). This twin was delivered and works in RoboSimStudio, but its export to Isaac Sim
with the soft-object fix (cloth, bags and paper now use their real material in Isaac: real bending, no longer the near
bend-free default) FAILS the Isaac check. What failed there: {mechanisms_hint}
Task (unchanged): "{instruction}".
Make the SMALLEST change to scene.py that removes that failure, so the scene behaves the same in RoboSimStudio and
settles cleanly in Isaac. Typical causes and fixes (pick what the failure points to, nothing else):
- a soft object (bag, cloth, paper) built pressed into, or hanging just above, a support or a neighbour: lift it 1-3 mm
  or move it a few mm so it rests on its support without overlap;
- small rigid items lying on or inside a soft object that sag or slide when it settles: rest them on a rigid surface,
  or move them a few mm so they sit in a stable place (keep what the clip shows);
- a stack or pile of soft objects that slumps: space the layers by the material's thickness, or reduce how many lie on
  top of each other only if the clip allows;
- a thin soft part with a far too low mass or thickness for what it is: set a realistic value.

YOU CAN TEST IN ISAAC YOURSELF (use it -- guessing without it failed for most scenes):
  /opt/rss/r2adj/isaac_try.sh start    # exports THIS folder to Isaac and runs the rest check in the background (5-10 min)
  /opt/rss/r2adj/isaac_try.sh result   # prints PASS/FAIL and which bodies/soft objects moved and by how much
Run `start` right away on the scene as it is to see the failure yourself, look at scene.py while it runs, make the
smallest change, then `start` again and check `result`. Repeat until it PASSES (expect 2-4 rounds in your hour).
Things flying metres or many soft objects falling usually mean a stack or pile starting overlapped or too tight in
Isaac: space the layers by their thickness or lift them a few mm. A drift of a few cm usually means one object
starting slightly inside another. Only the final scene.py counts; the delivery gates re-run the same export.

Do NOT: change the task, rename or remove things, make things static, add mechanisms, change cameras or lighting, or
change materials beyond a thickness/mass that is clearly wrong. Do not read library or solver source.
Steps: `./ctl status --wait`; read REPORT.md, scene.py, task.json; make the change; run
`./ctl check --camera <name> --steps 150 --object <the objects you changed and their neighbours>` until penetration,
rest and finite_after PASS; add a "## Isaac adjustment" section to REPORT.md: what failed, what you changed (numbers),
and why it is the smallest change. If nothing in scene.py can fix it, change nothing and say why.
Time: until {deadline} (about {minutes} minutes).

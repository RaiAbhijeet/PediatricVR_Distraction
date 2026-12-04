# Handoff — current state of the work

Read this first when you pick up the project. It says where the work stands and what comes next; how things work
is in [DEPLOYMENT_GUIDE.md](../DEPLOYMENT_GUIDE.md) and the decisions are in [FEATURE-PLAN.md](../FEATURE-PLAN.md).
Update this page at the end of each working session.

**Last session:** 2026-12-04. Everything below was tested on the Quest 3S by the user and committed.

## Branches
- `main` — last merged state (before the generated creatures). Nothing from the branches below is merged yet.
- `feature/generated-creatures` — step 1: own low-poly creatures from Blender scripts, seabed group, creatures
  stay in front of the seated child. Quest-tested.
- `feature/creature-greetings` — step 2, **stacked on step 1** (contains all of it). This is the branch to work on.
- Merge order when the user says "merge": step 1 branch into `main`, then step 2. Delete `FEATURE-PLAN.md` in a
  commit before the merge into `main`. Nothing is pushed; push only when the user asks.

## What the app does now (as of step 2)
- Reef fish, dolphins, mantas and a friendly whale swim on arcs in front of the child (never behind), on a 15 m
  seabed. No shark (too scary).
- **Greetings** (both profiles): looking at a creature for 1 s → it winks, does its own move, bubbles, soft chime.
- **Visits**: on every pass each school swims one circle in front of the child and smiles (eyes squint) when it
  swims towards them; at least 1 m from the head.
- **Profile B (8–10)**: the sea turtle roams freely like the schools. **Hand petting**: hold a hand (or controller)
  out in front → the turtle comes to just beyond it (≥ 0.6 m from the head), touching it makes it greet.
- Nurse control (phone browser, WebSocket) is unchanged.

## How to rebuild and check
1. Models: `tools/blender/build_creatures.ps1` (optionally `-Only clownfish,sea_turtle`); see the
   `creature-generator` skill.
2. Unity (Editor must be closed — ask the user first):
   `Unity.exe -batchmode -quit -projectPath <repo> -executeMethod PediatricVR.EditorTools.GeneratedCreaturesTool.BatchBuildAndAssign`
   rebuilds prefabs and rewires `Main.unity` from the tables in `GeneratedCreaturesTool.cs`.
3. Tests: `Unity.exe -batchmode -projectPath <repo> -runTests -testPlatform EditMode -testResults <file>` —
   135 tests, all green on 2026-12-04.
4. Quest: **PediatricVR → Build Quest APK**, then **Install APK via ADB**; checklist in DEPLOYMENT_GUIDE § 14.

## Next steps (agreed order)
1. Nurse **Surprise button** on the phone panel (whale pass / dolphin show / glowing bubbles at the painful
   moment). Changes the WebSocket protocol → write a short ADR in `docs/adr/` first.
2. **Ocean Explorer journal** for Profile B (look 1.5 s to "photograph" a creature, cards in a floating journal,
   rare guests). Bigger feature → own branch with a plan.
3. Later ideas: breathing jellyfish, reef that lights up when looked at, turtle pearl hunt, spot-and-count.
Keep interactions calm, gaze or small head turns (hand petting in Profile B is the approved exception), no
failure states, nurse always in control, no personal data.

## Open items and known warnings
- Tuning to watch on the next Quest test: petting distance (0.6 m), visit circle size and speed (15–30 s per circle).
- Warnings that were already there: `BuildHelper.cs(144,13)` and `IdleScreen.cs(91,13)` CS0618 (obsolete APIs);
  Meta XR Project Setup Tool: 3 open "Recommended" fixes (not applied: they change project settings);
  URP Terrain shader "All subshaders removed"; xrGetSystem FormFactorUnavailable on the Standalone platform.
- Junk file `Assets/Scripts/{Core,Network,UI,Profiles,Scene,Input,Audio,Editor}.meta` (and folder) from an old
  mistyped `mkdir`: ask the user before deleting.

## Gotchas learned
- Runtime scripts live in Assembly-CSharp, which tests cannot reference: put testable logic in
  `Assets/Scripts/Motion` (asmdef `PediatricVR.Motion`) and look up scene components by type name in tests.
- A single-mesh FBX root carries a −90° X rotation: compose placement rotations with the prefab's own rotation.
- The tracking origin is eye level; `ViewerFrame` stores the child's head and facing at session start.
- Unity batch runs sometimes change `ProjectSettings` by themselves (`m_MTRendering`, an OpenXR profile):
  check `git status` after each run and revert what you did not intend.

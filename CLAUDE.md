# PediatricVR Distraction — project rules

Private solo project of one developer, kept separate from the developer's other projects.
The global `~/.claude/CLAUDE.md` also loads here. Its rules apply **as adapted below**. Where the two differ,
this file wins.

## Separation from the main project
- Never write anything about this project into `~/.claude` (global settings, skills, agents) or into other repos.
  Project settings go in `.claude/` here, and memory goes in this folder's own memory directory.
  Don't read or use other projects' memories here.
- Git identity is set in this repo only (`git config --local`): `RaiAbhijeet`. The remote is
  `https://RaiAbhijeet@github.com/RaiAbhijeet/PediatricVR_Distraction.git`. Never change the global git config.
- Not used here: global skills and agents written for other projects (Slack relays, repo guards, code-review and
  Quest skills of other repos, and the custom agents `implementer`, `quest-xr-specialist`, `doc-writer`,
  `verifier`, `reviewer`). Only the generic skills listed at the end apply.
- Always talk to the user in English.

## Project facts
- Unity **6000.3.17f1**, URP, Meta XR SDK 203 + OpenXR, target **Meta Quest 3S** (Android, IL2CPP, ARM64).
  Never upgrade the editor, packages or project settings versions without asking.
- Purpose: calm underwater scene that distracts children during hospital procedures. A nurse controls the
  session from a phone browser: WebSocket `ws://<quest-ip>:8080/control`, nurse panel served over HTTP on port 8081
  (`Assets/StreamingAssets/WebUI/nurse-panel.html`).
- Code: `Assets/Scripts/` (namespace `PediatricVR`): Core, Network, Scene, Audio, Motion, Profiles, UI, Editor.
  Main scene: `Assets/Scenes/Main.unity`. Editor menu: **PediatricVR → Build Quest APK / Install APK via ADB**.
- **Start here:** current state, branches and next steps: [docs/HANDOFF.md](docs/HANDOFF.md).
- Setup, Inspector wiring, ADB commands and the manual test checklist: [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md).
- Tests: Unity Test Framework, EditMode, `Assets/Tests/Editor` (asmdef `PediatricVR.Tests.Editor`). Testable
  runtime logic goes in `Assets/Scripts/Motion` (asmdef `PediatricVR.Motion`), because tests cannot reference
  Assembly-CSharp. 3D creatures come from Blender scripts in `tools/blender` (skill
  [creature-generator](.claude/skills/creature-generator/SKILL.md)).
- Headset, comfort, network-contract and build rules: the project skill [quest-vr](.claude/skills/quest-vr/SKILL.md).

## Privacy
- The app runs in hospitals with children. Never log, store, commit or send patient data (names, ages, medical
  details). Use synthetic data in tests and examples. Point out data-protection implications when a change touches
  personal data.

## Warnings are never ignored
- Every warning from the compiler, Unity console, build, linter, test run or tool is either fixed or reported to the
  user in the final message: file, warning text and why it was left.
- A passing check with warnings is not a clean result. Never call work "done" or "green" while hiding warnings.
- Fix warnings that this change introduced or made worse before committing, unless the user agrees otherwise.
- Warnings that were already there, in files this task did not touch, are reported, not silently fixed.
- Subagents report every warning they saw. The main session passes them on to the user.

## Task delegation
- The main session analyses every task first: goal, affected files, risks, and a split into subtasks.
- Small tasks are done directly. Delegate a subtask only when it is independent, clearly specified and bigger than a
  few edits. Use the generic `general-purpose` / `Explore` / `Plan` agents.
- A prompt that starts with "lead" means: organise the task this way (analyse, split, delegate, integrate, report)
  with the generic agents. The global `lead` skill lists agents of another project, so don't load it.
- Keep design decisions, hard bugs, the network contract, security/privacy changes and final integration in the
  main session.
- Each brief states: goal, files in scope, constraints, base revision, how to verify, expected report.
- Parallel subtasks only on disjoint files, otherwise use worktree isolation. The Unity Editor, scenes, asset imports
  and the test runner have one owner at a time.
- Before reporting done, review every agent's diff and run the checks yourself. A delegate's green result does not
  replace validation of the integrated result.

## Development workflow
- **Branches:** one feature per branch, so each can be reverted alone. Project-wide settings (Player, XR, manifest)
  go in their own commit.
- **Plan for bigger features only:** a feature that takes more than about a day starts its branch with a root
  `FEATURE-PLAN.md` (goal, intended changes, verification). Keep it current, and delete it in a commit before the
  merge into `main`. Small changes need no plan file.
- **Merge locally, no PRs:** merge the branch into `main` only when the user says "merge". Push only when the user
  asks.
- **Align before coding:** read the relevant code and docs first, then ask the user one consequential question at a
  time, with a recommendation (`grilling` skill). Write the agreed outcome into the plan, if there is one.
- **Review from three angles** before a merge: code, the real user flow (child in the headset, nurse on the phone)
  and these rules.
- **Decisions:** record big, hard-to-reverse decisions (for example the network protocol) as short ADRs in
  `docs/adr/`, using the format in `~/.claude/skills/domain-modeling/ADR-FORMAT.md`. No ADR for routine changes.
- **Docs reachable from the entry point:** `CLAUDE.md` → `DEPLOYMENT_GUIDE.md` / topic page → source and tests.
  One place per fact. Keep the guide current when behaviour it describes changes.
- **Tests:** no commit hook here. Unity tests are slow, so they run at the end of a task and before a merge into
  `main`.

## Working with the user
- **Device-visible changes** (headset, nurse panel): don't commit until the user has tested them on the Quest. Hand
  over with the Quest test checklist from the quest-vr skill.
- **Unity Editor has one owner:** ask before any run that needs the Editor closed. Never kill it.
- **Before calling something done**, check what the user will see (the field exists in the scene, the button works).
  Say which parts are only covered by tests and which still need a device check.
- **How-to answers:** numbered steps with exact paths, menu items and commands. Explain git concepts plainly when
  asked.
- **End of day:** offer a handoff (`/handoff`) when the user stops, and save open items to this project's memory.

## Git rules
- Commit or push only when the user asks. Stage files by name (no `git add -A` / `.`, no `git commit -a`).
  Never use `--no-verify`. Ask before a force push or a push to `main`.
- If the personal git hook (`Guard-GitCommand.ps1`) reports a problem, fix it or tell the user. Never work around it.
- **Commit message:** short title, then a body with `What:` (files/behaviour changed) and `Why:` (reason, test
  result, decision or bug). No `Co-Authored-By` trailer.

## Useful global skills here
`diagnosing-bugs` (bugs, red tests), `tdd` (test-first work), `codebase-design` (module boundaries), `grilling`
(stress-test a plan), `domain-modeling` (glossary, ADRs), `writing-for-agents` (briefs, CLAUDE.md, skills),
`handoff` (end of session), `coordinating-agents` (when delegating without `lead`; skip its Slack hand-off part).

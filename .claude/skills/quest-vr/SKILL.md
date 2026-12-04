---
name: quest-vr
description: Rules for Meta Quest 3S work in the PediatricVR Distraction project - child comfort, world-space UI placement, nurse panel / WebSocket contract, Android build and ADB deploy, and the Quest test checklist. Use before writing or changing scene, prefab, UI, network, XR or build settings in this repo.
---
Read the repo `CLAUDE.md` and the relevant section of `DEPLOYMENT_GUIDE.md` first. Unity 6000.3.17f1 only.

**Child comfort (the users are sick or anxious children)**
- No forced camera movement, no artificial locomotion, no sudden flashes, loud sounds or fast objects coming at the
  head. Movement in the scene is slow and smooth. Fades are the only way to change scenes.
- Keep a stable frame rate (72 Hz minimum, 90 Hz target). Check the cost of new meshes, particles and audio
  against mobile limits (ASTC textures, Vorbis audio, low-poly models, LODs).
- Creatures stay at least about 1 m from the head. The one exception is hand petting (Profile B): the turtle comes
  closer only when the child holds out a hand, slowly and side-on, and its centre stays at least 0.6 m from the head.

**World-space UI (metric units)**
- Panels the child or nurse must read: 1.5 to 2.5 m in front of the head (the idle canvas is at 2.0 m, 1.8 × 1.0 m),
  centred at eye height. Never at the feet or closer than about 1 m.
- Status indicators: small, at the edge of the view, never in the centre.
- Text must be readable at that distance. Use TextMeshPro.

**Network contract (nurse panel ↔ Quest)**
- `WebSocketServerManager` (port 8080, path `/control`), `SimpleHTTPServer` (port 8081), `CommandProcessor`.
- The command format is a contract between `nurse-panel.html` and `CommandProcessor`. Change both together and keep
  old commands working, or say clearly that the contract breaks.
- Types used by reflection or JSON must stay listed in `Assets/Plugins/link.xml` (IL2CPP stripping).
- Never add patient data to commands or logs.

**Editor, build and deploy**
- Before a batch-mode run or a build, check that no Editor has the project open. If one has, ask the user. Never
  kill it.
- Build: Unity menu **PediatricVR → Build Quest APK**, then **PediatricVR → Install APK via ADB**.
  Logs: `adb logcat -s Unity:V`.
- Changes to Player, XR or `Assets/Plugins/Android/AndroidManifest.xml` go in their own commit.
- Read the build output for warnings and report each one (repo `CLAUDE.md` rule).

**Quest test checklist** (end every headset or nurse-panel change with this. No terminal can see the scene)
```
Quest test checklist
- Branch / commit: <name>     Unity project: C:\Users\Abhijeet\Documents\Privat\git\PediatricVR_Distraction
- Build: PediatricVR -> Build Quest APK, then Install APK via ADB
- Nurse panel: http://<quest-ip>:8081 on a phone in the same WiFi
- On the headset:
  1. <what to open or press>  ->  <what should be visible, where, at what distance>
  2. ...
- Not covered: <what tests could not show>
```
Don't commit device-visible changes before the user has tested them.

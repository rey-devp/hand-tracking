# Test Results — HandFX 3D MVP

Release-candidate evidence for Phase 6. Everything here was produced on the
development machine; camera-dependent checks are marked as pending because the
webcam could not deliver frames inside the agent session (see section 5).

## 1. Environment

| Item | Value |
|---|---|
| OS | Windows (win32), x64 |
| Python | 3.11.16 |
| mediapipe | 1.4.0 |
| opencv-contrib-python | 5.1.0.95 |
| numpy | 2.4.6 |
| panda3d | 1.10.16 |
| pytest | 9.2.0 |
| Model | `hand_landmarker.task`, SHA-256 `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1` |

## 2. Automated suite

Command: `.\.venv\Scripts\python.exe -m pytest -q` → **81 passed**.

| Test file | Coverage |
|---|---|
| `test_config.py` | config sections, model path resolution |
| `test_environment.py` | all core dependencies importable |
| `test_fps.py` | rolling FPS meter (deterministic timestamps) |
| `test_webcam.py` | read before open, idempotent release, unavailable camera → `CameraError` |
| `test_hand_tracker.py` | VIDEO mode with repeated timestamps, frame validation, missing model error |
| `test_landmark_mapper.py` | 21-landmark mapping, handedness normalization/mirroring swap, world landmarks, incomplete results |
| `test_features.py` | palm width, pinch ratio, degenerate palm guard, joint angles, finger extension |
| `test_classifier.py` | all five gestures, precedence, pinch hysteresis, pinch-vs-fist guard |
| `test_stabilizer.py` | consecutive-frame confirmation, noise rejection, UNKNOWN state |
| `test_smoothing.py` | EMA initialization, convergence, pass-through, reset |
| `test_interaction.py` | scene mapping, mirror flip, clamping, two-hand scale, hand-loss fallback, gesture → effect mapping |
| `test_particles.py` | determinism, bounds, attraction/expansion trends, mode validation |
| `test_effects.py` | preset cycling on rising edge only, wrap-around, intensity clamp |
| `test_pipeline.py` | end-to-end synthetic landmarks → features → gesture → controller → effects, hand-loss recovery |

No test requires a camera or a 3D window. `test_hand_tracker.py` needs the model
file and skips those two tests if it is absent.

## 3. Benchmarks

Command: `.\.venv\Scripts\python.exe -m handfx.app --benchmark`

| Measurement | Result |
|---|---|
| Tracking inference, blank 640×480 frames (n=120) | avg **45.75 ms**, p95 **63.32 ms** (≈21.9 FPS) |
| Gesture pipeline (features + classifier + stabilizer) | **21.5 µs/frame** |
| Particle field update, 200 particles | **0.065 ms/frame** |
| Particle system update incl. vertex-buffer write, offscreen, 200 particles | **0.712 ms/frame** |

Interpretation:

- MediaPipe inference dominates the frame budget. The PRD target of 20+
  visible updates/s is marginal on this machine, and blank frames are the
  best case (no hand to detect). If real-world use confirms stutter, the
  bounded latest-result worker from PRD §10.4 is the planned optimization.
- Gesture rules and particle simulation are negligible (well under 1 ms).
- The 200-particle buffer is rewritten in place; no per-frame allocation of
  geometry or particle objects.

## 4. Runtime verification without a camera

- MediaPipe model loads in VIDEO mode with `num_hands=2`.
- Offscreen Panda3D scene smoke test: HUD updates, object scale applied,
  interaction marker shows/hides, color preset cycles exactly once per
  Victory rising edge (holding does not repeat), vertex count stays 200 after
  hundreds of updates, object eases back to center when hands are lost, and
  `destroy()` releases the scene cleanly.

## 5. Camera status in the development environment

Windows reports a `USB2.0 camera` device, but inside the agent shell OpenCV
could open the MSMF device and never deliver a frame (`read()` failed with
MSMF error `-1072875772`), while DirectShow refused capture by index. The
failure was handled gracefully (stream released, no crash), but live tracking
quality could not be verified here.

To verify on your machine:

```powershell
.\.venv\Scripts\python.exe -m handfx.app --preview
.\.venv\Scripts\python.exe -m handfx.app --track
.\.venv\Scripts\python.exe -m handfx.app --scene
```

If frames do not arrive: close other camera apps, check
*Settings > Privacy > Camera*, and try `backend: "dshow"` or `"msmf"` in
`src/handfx/config.py`.

## 6. Manual test matrix (PRD §14.3)

| ID | Scenario | Automated evidence | Live status |
|---|---|---|---|
| MT-01 | No hand visible | controller returns `target_position=None`, idle mode | pending camera |
| MT-02 | Left hand visible | handedness normalization unit-tested | pending camera |
| MT-03 | Right hand visible | handedness normalization unit-tested | pending camera |
| MT-04 | Both hands visible | two-hand controller tests | pending camera |
| MT-05 | Open Palm held | synthetic end-to-end test | pending camera |
| MT-06 | Fist held | synthetic end-to-end test (incl. pinch-vs-fist guard) | pending camera |
| MT-07 | Pinch open/closed | hysteresis sequence test | pending camera |
| MT-08 | Victory held | synthetic end-to-end test, preset cycles once | pending camera |
| MT-09 | Pointing held | classifier test | pending camera |
| MT-10 | Hands closer/farther | scale-direction and clamp tests | pending camera |
| MT-11 | One hand leaves frame | controller single-hand fallback test | pending camera |
| MT-12 | Both hands leave frame | hand-loss recovery test | pending camera |
| MT-13 | Poor lighting / occlusion | — | pending camera |
| MT-14 | Camera unavailable | `CameraError` test | verified in code |
| MT-15 | Missing model file | `FileNotFoundError` test | verified in code |
| MT-16 | Exit while camera active | idempotent release test | pending camera |

## 7. Known limitations

- A single RGB webcam provides no reliable metric depth; scene position uses
  normalized image x/y only.
- Gesture rules are a small deterministic vocabulary, not general gesture
  understanding. Thumb heuristics need per-user calibration.
- Thresholds (`pinch_*`, `finger_straight_angle_deg`, `thumb_extension_ratio`)
  are experimental defaults validated against synthetic geometry, not yet
  against a large set of real hands.
- Smoothing trades responsiveness for stability; tune the `*_alpha` values.
- Inference runs sequentially in the render loop (PRD's initial strategy).
- Particle trails, configurable interaction roles and embedded camera preview
  are P1/post-MVP and not implemented.
- Verified only on Windows x64 with Python 3.11 and the pinned dependency set.

## 8. Calibration guide

All values live in `src/handfx/config.py`.

| Parameter | Effect | Suggested procedure |
|---|---|---|
| `pinch_enter_threshold` / `pinch_exit_threshold` | pinch activation and release | hold a pinch and a relaxed hand; record `dist(4,8)/dist(5,17)`; set enter just above the pinch value and exit above enter |
| `finger_straight_angle_deg` | how straight a finger must be | lower if open hands are missed, raise if folded fingers count as extended |
| `thumb_extension_ratio` | thumb open/closed decision | compare thumb-out and thumb-in samples relative to palm width |
| `position_alpha` / `scale_alpha` / `intensity_alpha` | smoothing | lower for stability, raise for responsiveness |
| `confirmation_frames` | gesture de-flicker | raise if gestures flicker, lower if switching feels sluggish |
| `particle_count` / `particle_bounds` | effect density and volume | profile with `--benchmark` after raising |

## 9. MVP acceptance checklist (PRD §20)

- [x] Application starts from documented setup instructions (automated import/run check).
- [x] Webcam lifecycle and release logic implemented and unit-tested; live check pending camera.
- [x] MediaPipe detects up to two hands (configured and model-verified; real hands pending camera).
- [x] Each detected hand maps to 21 landmarks (unit-tested).
- [x] Landmark skeleton overlay implemented.
- [x] Handedness and mirroring convention documented and unit-tested.
- [x] Five gestures recognized by the rule set (synthetic tests).
- [x] Unknown state prevents ambiguous actions.
- [x] Stabilization and tunable smoothing implemented.
- [x] One-hand interaction works independently (controller tests).
- [x] Two-hand distance controls object scale (controller tests).
- [x] Gestures control distinct particle behaviors (pipeline tests).
- [x] Missing hands and camera errors handled safely (tests).
- [x] Tracking FPS and render FPS inspectable (`--track`, `--scene` HUD, `--benchmark`).
- [x] Unit/integration tests pass (81).
- [x] Privacy behavior and limitations documented (README, this file).
- [x] README covers installation, model setup, run, controls and troubleshooting.

Remaining before calling the MVP fully accepted: the camera-dependent manual
checks (MT-01…MT-13, MT-16) on real hardware.

# HandFX 3D

Real-time hand tracking and gesture-controlled 3D visuals, built from a standard webcam.

Control a real-time 3D scene using natural hand movements captured by an ordinary webcam.
The full product specification lives in [`PRD_HandFX_3D.md`](PRD_HandFX_3D.md).

**Status:** Phase 6 - MVP release candidate. Test evidence and known limitations are
documented in [`docs/TEST_RESULTS.md`](docs/TEST_RESULTS.md); camera-dependent checks
still need to be run on hardware.

## Requirements

- Windows x64 (the verified platform)
- Python 3.11 (`>=3.11,<3.12`)
- A USB or built-in webcam (needed from Phase 1)

## Setup (PowerShell)

```powershell
# from the repository root
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e .
```

`pip install -e .` installs the `handfx` package from `src/` in editable mode, so the
`handfx` command modules can be run with `-m` from anywhere in the repo.

### MediaPipe model

The hand landmarker model is **not** committed to git (see `.gitignore`). Download it
once into the configured path:

```powershell
New-Item -ItemType Directory -Force -Path assets\models | Out-Null
Invoke-WebRequest `
  -Uri "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task" `
  -OutFile "assets\models\hand_landmarker.task"
```

Expected SHA-256 of the verified file:

```text
fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1
```

Verify with `Get-FileHash assets\models\hand_landmarker.task -Algorithm SHA256`.

The model is published by Google as part of MediaPipe (Apache License 2.0). See the
[MediaPipe Hand Landmarker documentation](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker)
for its source and usage terms. The application never downloads the model at startup.

## Run

```powershell
# environment smoke check (configuration + model file)
.\.venv\Scripts\python.exe -m handfx.app

# webcam preview window with resolution, backend and capture FPS overlay
.\.venv\Scripts\python.exe -m handfx.app --preview

# webcam window with hand landmarks, handedness, stabilized gesture,
# tracking FPS and inference time
.\.venv\Scripts\python.exe -m handfx.app --track

# hand-controlled Panda3D scene (object position + two-hand distance scale)
.\.venv\Scripts\python.exe -m handfx.app --scene

# timing for tracking inference, gesture pipeline and particle updates
.\.venv\Scripts\python.exe -m handfx.app --benchmark
```

In the 3D scene:

- the primary hand (left preferred, else right) moves the central object;
- the distance between both hands scales it (closer = smaller, farther = larger,
  clamped to the configured limits);
- gestures drive the particle effect (primary hand):

| Gesture | Effect |
|---|---|
| Open Palm | particles expand away from the interaction point |
| Fist | particles are attracted toward it |
| Pinch | particles focus in, effect intensity rises smoothly |
| Victory | cycles the colour preset once per gesture (hold does not repeat) |
| Pointing | idle orbit around the interaction point |

- the HUD shows hand count, object scale, active effect/preset/intensity and render FPS;
- press **Q** or **ESC** (or close the window) to quit.

In the preview/tracking windows, press **Q** or **ESC** (or close the window) to quit. The
camera is released on exit, and a missing/busy camera produces a logged error instead of
a crash.

### Mirroring and handedness convention

`HandState.side` is always the **user's anatomical side**, regardless of preview
mirroring. MediaPipe labels handedness assuming a selfie-view input, so the tracking
layer swaps labels when it is fed an unmirrored frame. With the default
`mirror_preview: True`, the frame is flipped once after capture and that same frame is
used for both inference and drawing.

Camera settings live in `src/handfx/config.py` (`index`, `width`, `height`,
`mirror_preview`, `backend`). On Windows, `backend: "auto"` tries DirectShow first and
falls back to the default backend; valid values are `auto`, `dshow`, `msmf` and `any`.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Unit tests do not open the camera or a 3D window; camera-dependent checks are manual
(see section 14.3 of the PRD).

## Project layout

```text
assets/                 model, textures, shaders (model downloaded, not committed)
src/handfx/
  app.py                entry point / orchestration
  config.py             central configuration and defaults
  camera/               webcam capture (Phase 1)
  tracking/             MediaPipe hand tracking + landmark mapping (Phase 2)
  gestures/             features, classifier, stabilizer (Phase 3)
  interaction/          hand/gesture -> scene control parameters (Phase 4)
  rendering/            Panda3D scene, particles, effects, HUD (Phases 4-5)
  utils/                logging, smoothing
tests/                  pytest suite
```

## Dependency notes

The verified set is pinned in `requirements.txt`:

| Package | Version | Why |
|---|---|---|
| mediapipe | 1.4.0 | hand landmark detection (Tasks API, VIDEO mode) |
| opencv-contrib-python | 5.1.0.95 | provides `cv2`; mediapipe depends on the contrib build, and installing plain `opencv-python` alongside it causes conflicting `cv2` files |
| numpy | 2.4.6 | numerical operations |
| panda3d | 1.10.16 | 3D scene and rendering |
| pytest | 9.2.0 | automated tests (development only) |

Only this combination has been verified. Do not upgrade packages without re-running the
test suite and a tracking smoke test.

## Troubleshooting

- **`ModuleNotFoundError: handfx`** - run from the repo root after
  `pip install -e .`, or set `$env:PYTHONPATH = "src"`.
- **Model missing error** - follow the model download step above.
- **Wrong Python version picked up** - always call
  `.\.venv\Scripts\python.exe` explicitly instead of the global `python`.
- **Camera opens but no frames arrive** - another application may be using the
  camera, Windows camera privacy settings may block desktop apps, or the driver is
  unhappy with the default format. Close other camera apps, check
  *Settings > Privacy > Camera*, and try another `backend` value in the config.
- **Camera not found** - check the device in Device Manager and try another
  `index` (0, 1, ...) in the config.

## Privacy

Webcam frames are processed locally. Nothing is uploaded, recorded or persisted.

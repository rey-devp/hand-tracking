# Product Requirements Document (PRD)

# HandFX 3D — Real-Time Hand Tracking & Gesture-Controlled 3D Visuals

| Metadata | Detail |
|---|---|
| Product name | HandFX 3D (working title) |
| Document type | Product Requirements Document (PRD) |
| Version | 1.0 |
| Status | Draft — baseline for implementation |
| Date | 17 December 2026 |
| Platform | Desktop application |
| Primary language | Python 3.11 (initial target) |
| Core technologies | OpenCV, MediaPipe Tasks, NumPy, Panda3D |
| Primary input | Laptop/USB webcam |
| Primary users | Developer and people trying the interactive demo |

---

## 1. Product Overview

HandFX 3D is a desktop application that uses a standard webcam to track up to two hands in real time. It detects hand landmarks, interprets selected hand gestures, and maps hand position and gestures to interactive 3D visuals such as particle objects, energy rings, and motion trails.

The product is intended as a practical computer-vision and real-time graphics project. It should demonstrate a complete pipeline from camera input to hand tracking, gesture interpretation, interaction logic, and 3D rendering without requiring a depth camera, wearable controller, or backend service.

### 1.1 Product statement

> Control a real-time 3D visual scene using natural hand movements captured by an ordinary webcam.

### 1.2 Product principles

1. **Responsive:** the scene should react promptly to the latest available hand-tracking result.
2. **Understandable:** users should be able to see which hands and gestures the system currently recognizes.
3. **Graceful degradation:** the application must remain usable when one or both hands leave the camera frame.
4. **Modular:** camera capture, tracking, gesture interpretation, interaction, and rendering must be separated.
5. **Practical:** begin with a stable CPU-based implementation; advanced optimization is optional.

---

## 2. Problem Statement

Hand tracking demos can look impressive, but they combine multiple technical concerns: camera capture, landmark detection, coordinate interpretation, gesture classification, temporal stability, and graphics rendering. Implementing all of these together makes defects difficult to isolate.

HandFX 3D addresses this by defining a staged, modular product. The first milestone proves reliable webcam tracking. Subsequent milestones add gesture recognition, two-hand interaction, and 3D effects on top of the verified tracking foundation.

---

## 3. Goals and Success Metrics

### 3.1 Product goals

- Detect and track up to two hands using a webcam.
- Display the 21 landmarks and skeletal connections for each detected hand.
- Distinguish left and right hands when tracking metadata is available, while handling mirrored-preview conventions consistently.
- Recognize a small, defined set of gestures using landmark-derived features.
- Use hand position and gestures to control a 3D scene.
- Provide clear runtime status, including camera and tracking state.
- Keep the initial application local; no account, backend, or database is required.

### 3.2 Success metrics

The following are **initial acceptance targets**, not guaranteed hardware performance. They must be measured on the development machine and adjusted only when test evidence supports the change.

| Metric | Initial target | Measurement method |
|---|---:|---|
| Hands tracked | Up to 2 | Test one-hand and two-hand scenarios |
| Landmarks per detected hand | 21 | Inspect MediaPipe result and overlay |
| Camera input resolution | 640 × 480 default | Read capture properties / frame shape |
| Tracking/render responsiveness | Aim for 20+ visible updates per second | Measure processing and render FPS separately |
| Gesture stability | No repeated unintended state switching during a 5-second hold | Repeatable gesture-hold test |
| Recovery after hands disappear | UI remains responsive and shows no-hand state | Remove hands from camera view |
| Startup failure handling | Clear message for unavailable camera/model | Test invalid camera index and missing model |
| Local operation | Core features work without network after dependencies/model are installed | Disconnect network after setup |

### 3.3 Non-goals for the initial release

- Accurate absolute 3D hand position in physical space.
- Full-body, face, or skeletal tracking.
- Sign-language translation or general-purpose gesture understanding.
- Replacing a mouse/keyboard or controlling the operating system.
- Multi-user or networked sessions.
- Saving video, biometric identity, or user profiles.
- Machine-learning model training or custom gesture-model training.
- Photorealistic physics simulation or a production-grade game engine.

---

## 4. Target Users and Primary Use Cases

### 4.1 Target users

- The developer building and testing the application.
- Demo viewers who want to interact with a 3D visual using hand movements.

### 4.2 Primary use cases

| ID | Use case | Expected result |
|---|---|---|
| UC-01 | Start the application | Camera and 3D scene initialize, or a clear error is shown |
| UC-02 | Show one hand to the camera | One hand and its landmarks are detected and displayed |
| UC-03 | Show both hands | Up to two hands are detected and displayed independently |
| UC-04 | Open or close a hand | The gesture state changes and triggers the configured visual behavior |
| UC-05 | Pinch with thumb and index finger | Pinch is recognized and can control an object parameter |
| UC-06 | Move one hand | A mapped 3D interaction point follows the hand's normalized image position |
| UC-07 | Move hands closer or farther apart | The main object's scale changes within defined limits |
| UC-08 | Remove a hand from the frame | The corresponding hand state becomes unavailable; the application continues running |
| UC-09 | Exit the application | Camera resources and rendering resources are released cleanly |

---

## 5. Scope and Release Strategy

### 5.1 MVP (required first release)

The MVP must deliver:

1. Webcam preview and camera lifecycle handling.
2. MediaPipe Hand Landmarker integration in video mode.
3. Tracking of up to two hands.
4. Landmark and skeletal overlay for each detected hand.
5. Left/right hand metadata handling.
6. Recognition of five initial gestures: Open Palm, Fist, Pinch, Victory, and Pointing.
7. Gesture stabilization to reduce flicker.
8. A basic Panda3D scene containing a central 3D object and a modest particle effect.
9. Basic one-hand and two-hand controls.
10. Runtime status and clean shutdown.

### 5.2 Post-MVP enhancements

These features are desirable but must not block the MVP:

- Particle trails that respond to hand velocity.
- Additional particle shapes, colors, and animation presets.
- Energy rings, shader effects, and richer visual themes.
- User-adjustable gesture thresholds and sensitivity.
- Configuration file for camera index, resolution, particle count, and smoothing.
- Optional GPU acceleration where supported and verified.
- Packaging as a standalone desktop executable.

### 5.3 Explicitly deferred

- Absolute depth reconstruction or camera calibration for metric 3D coordinates.
- Custom-trained gesture recognition models.
- Gesture recording/replay and analytics.
- Remote control or multiplayer interaction.

---

## 6. Functional Requirements

Priority definitions: **P0** = required for MVP; **P1** = important enhancement; **P2** = optional future work.

### 6.1 Camera and application lifecycle

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-CAM-01 | P0 | The application shall open a configurable webcam device. | The default camera opens successfully when available. |
| FR-CAM-02 | P0 | The application shall request or configure a default capture size of 640 × 480. | The actual frame dimensions are displayed or logged; unsupported sizes fall back safely. |
| FR-CAM-03 | P0 | The application shall report camera initialization failure clearly. | An unavailable or busy camera produces an actionable error, not an unhandled crash. |
| FR-CAM-04 | P0 | The application shall release the camera on exit. | The webcam can be opened by another application after HandFX 3D closes. |
| FR-CAM-05 | P1 | The user shall be able to select another camera index through configuration. | Changing the configured index selects the corresponding available device. |

### 6.2 Hand tracking and landmark visualization

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-TRK-01 | P0 | The system shall detect up to two hands. | One or two visible hands are represented independently in the tracking result. |
| FR-TRK-02 | P0 | The system shall expose 21 landmarks per detected hand. | Each detected hand contains 21 normalized image landmarks. |
| FR-TRK-03 | P0 | The system shall display landmark points and skeletal connections. | The overlay follows the detected hand without requiring manual calibration. |
| FR-TRK-04 | P0 | The system shall retain handedness metadata when supplied by MediaPipe. | Each tracked hand can be associated with the classifier's left/right label. |
| FR-TRK-05 | P0 | The system shall handle a missing hand. | Missing-hand state is represented as unavailable; stale positions are not treated as current input. |
| FR-TRK-06 | P0 | The system shall process video frames with monotonically increasing timestamps. | MediaPipe video-mode calls receive increasing millisecond timestamps. |
| FR-TRK-07 | P1 | The system should provide an option to mirror the camera preview. | Preview mirroring does not silently corrupt the hand-label convention used by interaction logic. |

### 6.3 Feature extraction and gesture recognition

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-GES-01 | P0 | The system shall calculate normalized finger and hand features. | Pinch distance and finger-state features can be computed from landmark data. |
| FR-GES-02 | P0 | The system shall recognize Open Palm. | All five fingers are classified as extended according to the initial rule set. |
| FR-GES-03 | P0 | The system shall recognize Fist. | Fingers are classified as folded according to the initial rule set. |
| FR-GES-04 | P0 | The system shall recognize Pinch. | Normalized thumb-tip/index-tip distance falls below the configured threshold. |
| FR-GES-05 | P0 | The system shall recognize Victory. | Index and middle fingers are extended while the remaining fingers are folded, subject to the rule set. |
| FR-GES-06 | P0 | The system shall recognize Pointing. | Index finger is extended and the other fingers are folded, subject to the rule set. |
| FR-GES-07 | P0 | The system shall stabilize gesture state over time. | Brief one-frame fluctuations do not immediately change the active gesture. |
| FR-GES-08 | P0 | The system shall expose an Unknown/None state. | Unrecognized or ambiguous poses do not trigger a known gesture action. |
| FR-GES-09 | P1 | Gesture thresholds should be configurable. | Thresholds can be adjusted without changing the rendering code. |

### 6.4 Two-hand interaction

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-INT-01 | P0 | The system shall map the primary hand's normalized image position to a 3D interaction point. | The point moves smoothly within the configured scene bounds. |
| FR-INT-02 | P0 | The system shall calculate the normalized distance between the two hands when both are present. | Distance is available only when both hand positions are valid. |
| FR-INT-03 | P0 | The two-hand distance shall control the main object's scale. | Moving hands apart increases scale; moving hands closer decreases scale within safe limits. |
| FR-INT-04 | P0 | Open Palm and Fist shall drive distinct particle behaviors. | Open Palm expands/disperses particles; Fist attracts particles toward a target/center. |
| FR-INT-05 | P0 | Pinch shall control at least one visual parameter. | Pinch distance changes a documented property such as object size or effect intensity. |
| FR-INT-06 | P0 | The application shall continue when only one hand is present. | Single-hand interactions remain available and two-hand-only controls are disabled safely. |
| FR-INT-07 | P1 | The left and right hands should have configurable interaction roles. | The roles can be swapped or changed in configuration without rewriting tracking code. |

### 6.5 3D rendering and visual feedback

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-REN-01 | P0 | The application shall render a Panda3D scene. | A visible 3D scene starts and updates while tracking is active. |
| FR-REN-02 | P0 | The scene shall contain a central object. | The object is visible and reacts to mapped interaction values. |
| FR-REN-03 | P0 | The scene shall contain a basic particle effect. | Particle positions or behavior respond to at least one recognized gesture. |
| FR-REN-04 | P0 | The renderer shall clamp interaction values. | Extreme or noisy input cannot move the object outside configured limits or create invalid scales. |
| FR-REN-05 | P0 | The scene shall display tracking/gesture status. | The user can identify the number of detected hands and current gesture state. |
| FR-REN-06 | P1 | The scene should support particle trails. | Fast hand movement can emit or guide a visible trail. |
| FR-REN-07 | P1 | The scene should support configurable visual themes. | Core colors and effect intensity can be changed through configuration. |

---

## 7. Gesture Specification

The initial gesture classifier should use deterministic geometric rules rather than a custom-trained model. This keeps the first release explainable and easier to test.

### 7.1 Landmark indices

The MediaPipe hand landmark convention uses 21 points:

| Index | Landmark | Usage |
|---:|---|---|
| 0 | Wrist | Hand reference / position |
| 4 | Thumb tip | Pinch and thumb state |
| 5 | Index MCP | Palm reference |
| 8 | Index tip | Pointing, pinch, finger state |
| 12 | Middle tip | Victory, finger state |
| 16 | Ring tip | Finger state |
| 20 | Pinky tip | Finger state |
| 17 | Pinky MCP | Palm-width reference |

### 7.2 Normalized features

Use normalized image coordinates and scale-independent distances where possible. For example:

`pinch_ratio = distance(landmark[4], landmark[8]) / distance(landmark[5], landmark[17])`

The denominator represents a palm-width reference. Guard against a near-zero denominator.

Finger extension can initially be estimated using joint geometry and relative fingertip position. Avoid relying only on raw vertical coordinates because hand rotation and camera orientation can make a simple y-coordinate rule unreliable. The classifier should be tested with different hand rotations and both hands.

### 7.3 Initial gesture behavior

| Gesture | Initial detection concept | Visual action |
|---|---|---|
| Open Palm | Most/all fingers extended | Expand or disperse particles |
| Fist | Most/all fingers folded | Attract particles toward the center |
| Pinch | Normalized thumb/index distance below threshold | Change object size or effect intensity |
| Victory | Index and middle extended; ring and pinky folded | Switch visual mode/preset |
| Pointing | Index extended; other fingers folded | Move an interaction target |
| Unknown/None | No rule confidently matches | No gesture-triggered action |

Threshold values must be configurable and calibrated with real camera samples. An initial pinch threshold around 0.3 may be used as a starting experiment, not as a universal constant.

### 7.4 Gesture stabilization

The classifier must not switch gesture state based on a single noisy frame. The initial implementation should combine:

- A short rolling window or consecutive-frame confirmation.
- Hysteresis for threshold-based gestures (different enter and exit thresholds).
- A neutral/unknown state when the hand is not confidently classified.
- Optional exponential smoothing for continuous values such as hand position and pinch ratio.

Continuous control values and discrete gesture states should be stabilized separately. Excessive smoothing can create noticeable lag, so parameters must be tuned through testing.

---

## 8. Interaction Mapping

### 8.1 Coordinate conventions

MediaPipe normalized image landmarks use x and y values relative to image width and height. These are suitable for mapping a hand's screen position into a 3D scene. MediaPipe world landmarks are relative to the hand's approximate geometric center and should not be treated as absolute room coordinates or reliable metric camera depth.

For initial mapping:

- Use normalized image x/y for the interaction point.
- Use relative landmark geometry for finger pose and gesture features.
- Use the distance between the two normalized hand centers for two-hand scaling.
- Keep scene mapping, mirroring, smoothing, and clamping in a dedicated module.

### 8.2 Suggested mapping rules

| Input | Mapping |
|---|---|
| Left hand center x/y | Main interaction point or object position |
| Right hand pinch ratio | Object scale or energy intensity |
| Distance between hand centers | Main object scale |
| Both hands Open Palm | Particle expansion |
| Both hands Fist | Particle attraction |
| Victory | Change particle pattern or effect preset |
| Index fingertip | Cursor/target point in the 3D scene |

These are initial defaults. The interaction controller should support configurable roles so the user can change which hand controls which parameter.

### 8.3 Missing-hand behavior

- If both hands disappear, stop applying new hand-driven values and transition the UI to a `NO_HANDS` state.
- If one hand disappears, keep the valid hand active and disable controls requiring both hands.
- Do not retain stale hand coordinates indefinitely.
- Return visual parameters to a safe idle state or hold their last stable value according to the specific effect; this behavior must be documented per control.

---

## 9. Non-Functional Requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-01 | Performance | The initial application should aim for at least 20 visible updates per second on the target development machine at 640 × 480; record tracking and render FPS separately. |
| NFR-02 | Responsiveness | Hand movement should feel continuous; smoothing parameters must not introduce excessive visible lag. |
| NFR-03 | Reliability | Failure of camera initialization, model loading, or tracking must not cause an uncontrolled crash. |
| NFR-04 | Resource use | Reuse rendering objects and buffers where practical; avoid recreating all particles every frame. |
| NFR-05 | Maintainability | Keep tracking, gesture classification, interaction mapping, and rendering in separate modules. |
| NFR-06 | Testability | Geometry and gesture rules should be testable without starting a camera or 3D window. |
| NFR-07 | Privacy | Process webcam frames locally; do not record, upload, or persist images by default. |
| NFR-08 | Usability | Show useful states such as camera unavailable, loading model, no hands, one hand, and two hands. |
| NFR-09 | Portability | Keep camera index, model path, thresholds, and rendering parameters configurable. |
| NFR-10 | Shutdown | Release camera and tracking resources and close the rendering application cleanly. |

---

## 10. Technical Architecture

### 10.1 High-level pipeline

```text
Webcam
  |
  v
OpenCV Camera Capture
  |
  v
Frame Preprocessing (color conversion / optional preview mirror)
  |
  v
MediaPipe Hand Landmarker
  |
  v
Tracking Result (handedness + 21 landmarks per hand)
  |
  v
Feature Extraction
  |
  v
Gesture Classification + Temporal Stabilization
  |
  v
Interaction Controller
  |
  v
Panda3D Scene Update
  |
  v
3D Object / Particle System / HUD
```

### 10.2 Module responsibilities

| Module | Responsibility | Must not own |
|---|---|---|
| `camera/webcam.py` | Open/read/release camera frames | Gesture rules or 3D scene state |
| `tracking/hand_tracker.py` | Initialize MediaPipe and return tracking results | Particle behavior |
| `tracking/landmark_mapper.py` | Convert tracking data into application coordinate conventions | Camera device lifecycle |
| `gestures/features.py` | Calculate distances, ratios, and finger features | Rendering calls |
| `gestures/classifier.py` | Map features to gesture labels | Camera capture |
| `gestures/stabilizer.py` | Stabilize gesture and continuous values | 3D object creation |
| `interaction/gesture_controller.py` | Translate hand/gesture state into control parameters | MediaPipe model initialization |
| `rendering/scene.py` | Own Panda3D scene, camera, and update lifecycle | Gesture classification rules |
| `rendering/particle_system.py` | Update particle positions and visual behavior | Webcam access |
| `rendering/effects.py` | Encapsulate effect presets and transitions | Hand landmark detection |
| `config.py` | Central configuration and defaults | Runtime business logic |

### 10.3 Data contract between modules

Use simple Python dataclasses or typed structures to make module boundaries explicit. A conceptual tracking result may look like:

```python
HandState:
    side: str                  # "left" or "right", if available
    landmarks: list[Point3]    # 21 normalized image landmarks
    world_landmarks: list[Point3] | None
    detected_at_ms: int

TrackingFrame:
    timestamp_ms: int
    hands: list[HandState]

GestureState:
    side: str
    gesture: str               # OPEN_PALM, FIST, PINCH, VICTORY, POINTING, UNKNOWN
    confidence_or_score: float | None

InteractionState:
    hand_count: int
    target_position: tuple[float, float, float] | None
    object_scale: float
    effect_mode: str
    effect_intensity: float
```

The above is a logical contract, not a requirement to use these exact class names. Keep the tracking result independent from Panda3D objects so it can be unit-tested and reused.

### 10.4 Frame processing strategy

**Initial implementation:** use a simple sequential loop first. This reduces synchronization complexity while proving camera capture, inference, and rendering.

**Optimization phase:** if inference blocks rendering or causes visible stutter, move capture/inference into a worker thread and publish only the latest result through a bounded queue (for example, `queue.Queue(maxsize=1)`). The render/update thread should consume the newest available result rather than build an unbounded backlog of old frames.

Do not introduce threading before measuring the sequential implementation. If threading is introduced, ensure that Panda3D scene objects are updated on the rendering/main thread unless the chosen Panda3D API explicitly supports the operation from another thread.

---

## 11. Proposed Project Structure

```text
hand-tracking-3d/
|
├── assets/
│   ├── models/
│   │   └── hand_landmarker.task
│   ├── textures/
│   └── shaders/
│
├── src/
│   └── handfx/
│       ├── __init__.py
│       ├── app.py
│       ├── config.py
│       │
│       ├── camera/
│       │   ├── __init__.py
│       │   └── webcam.py
│       │
│       ├── tracking/
│       │   ├── __init__.py
│       │   ├── hand_tracker.py
│       │   └── landmark_mapper.py
│       │
│       ├── gestures/
│       │   ├── __init__.py
│       │   ├── features.py
│       │   ├── classifier.py
│       │   └── stabilizer.py
│       │
│       ├── interaction/
│       │   ├── __init__.py
│       │   └── gesture_controller.py
│       │
│       ├── rendering/
│       │   ├── __init__.py
│       │   ├── scene.py
│       │   ├── particle_system.py
│       │   └── effects.py
│       │
│       └── utils/
│           ├── __init__.py
│           └── smoothing.py
│
├── tests/
│   ├── test_features.py
│   ├── test_classifier.py
│   ├── test_stabilizer.py
│   └── test_interaction.py
│
├── requirements.txt
├── README.md
└── .gitignore
```

### 11.1 Dependency guidance

Initial dependencies:

- `mediapipe` — hand landmark detection.
- `opencv-python` — webcam capture and optional preview/overlay.
- `numpy` — numerical calculations and vector operations.
- `panda3d` — 3D scene and rendering.
- `pytest` — automated tests (development dependency).

Use a virtual environment. Pin exact package versions in a lock file or fully specified requirements after verifying that the combination installs and runs on the target operating system. Do not assume that the latest release of every package is mutually compatible without testing.

The MediaPipe `.task` model file should be stored at the configured model path. Document its source and license/usage terms in the README; do not silently download a model at application startup.

---

## 12. User Experience and UI States

The initial application can use a single main window. It should prioritize the 3D scene and provide a compact diagnostic HUD.

### 12.1 Suggested layout

- **Main viewport:** Panda3D 3D scene.
- **Tracking status:** number of hands detected.
- **Hand labels:** Left/Right and current gesture.
- **Performance status:** tracking FPS and render FPS.
- **Help hint:** short list of supported gestures.
- **Camera status:** camera ready or camera error.

A camera preview with landmark overlay may be shown as a diagnostic view. It can be rendered in the same window later; for the MVP, a separate OpenCV preview window is acceptable if it simplifies implementation.

### 12.2 Application states

| State | Description | Expected behavior |
|---|---|---|
| INITIALIZING | Loading configuration, model, camera, and scene | Show initialization status |
| READY_NO_HANDS | Camera is active but no hand is detected | Render idle scene and show no-hand status |
| TRACKING_ONE_HAND | One hand is detected | Enable single-hand controls |
| TRACKING_TWO_HANDS | Two hands are detected | Enable two-hand controls |
| CAMERA_ERROR | Camera could not be opened or stopped unexpectedly | Show actionable error; avoid invalid frame processing |
| MODEL_ERROR | Model file cannot be loaded | Show model path/error details |
| SHUTTING_DOWN | Application is closing | Stop tasks and release resources |

---

## 13. Development Roadmap and Deliverables

The roadmap is milestone-based. A phase is complete when its deliverables and acceptance checks pass; calendar estimates are intentionally omitted until the development environment and availability are confirmed.

### Phase 0 — Project setup

**Tasks**
- Create repository and Python virtual environment.
- Confirm supported Python version and install dependencies.
- Download and verify the MediaPipe task model.
- Add configuration and logging basics.

**Deliverables**
- Working project skeleton.
- `requirements.txt` or dependency lock.
- README with setup instructions.

**Exit criteria**
- Application imports required packages.
- Model can be loaded from the local configured path.

### Phase 1 — Webcam foundation

**Tasks**
- Implement camera open/read/release.
- Display frames or a minimal preview.
- Handle unavailable camera and failed reads.
- Record frame dimensions and capture FPS.

**Deliverables**
- `camera/webcam.py`.
- Minimal camera test application.

**Exit criteria**
- Camera preview runs and closes cleanly.
- Camera errors are handled without an unhandled exception.

### Phase 2 — Hand landmark tracking

**Tasks**
- Integrate MediaPipe Hand Landmarker in VIDEO mode.
- Pass monotonically increasing timestamps.
- Set maximum hands to two.
- Extract handedness, image landmarks, and optional world landmarks.
- Draw landmark points and skeletal connections.

**Deliverables**
- `tracking/hand_tracker.py`.
- `tracking/landmark_mapper.py`.
- One-hand/two-hand tracking demo.

**Exit criteria**
- 21 landmarks are available for each detected hand.
- One- and two-hand scenarios work in ordinary lighting.
- The app handles hands entering and leaving the frame.

### Phase 3 — Gesture recognition

**Tasks**
- Implement normalized distance and finger-pose features.
- Implement the five gesture rules.
- Add Unknown/None state.
- Add temporal stabilization and configurable thresholds.
- Unit-test feature and classifier logic with synthetic landmark data.

**Deliverables**
- `gestures/features.py`.
- `gestures/classifier.py`.
- `gestures/stabilizer.py`.
- Gesture test suite.

**Exit criteria**
- All five target gestures can be recognized in repeatable test conditions.
- Gesture state does not flicker during a stable hold.
- Ambiguous poses resolve to Unknown/None rather than triggering arbitrary actions.

### Phase 4 — Basic 3D integration

**Tasks**
- Initialize Panda3D scene and camera.
- Add a central object and interaction point.
- Map normalized hand position into scene coordinates.
- Add scale control from two-hand distance.
- Clamp and smooth values.

**Deliverables**
- `rendering/scene.py`.
- `interaction/gesture_controller.py`.
- A hand-controlled 3D object demo.

**Exit criteria**
- Object follows the mapped hand position smoothly.
- Two-hand distance controls scale within safe bounds.
- Missing-hand states do not cause crashes or invalid values.

### Phase 5 — Particle and gesture effects

**Tasks**
- Add a reusable particle system.
- Implement expansion and attraction modes.
- Connect Pinch to a visual parameter.
- Connect Victory to a mode/preset switch.
- Add a basic trail effect if performance allows.

**Deliverables**
- `rendering/particle_system.py`.
- `rendering/effects.py`.
- Complete interaction demo.

**Exit criteria**
- Each required gesture has a distinct, observable effect.
- Particle objects are reused and updated rather than recreated wholesale every frame.
- Performance is measured at the chosen particle count.

### Phase 6 — Stabilization, testing, and release preparation

**Tasks**
- Test different lighting, backgrounds, distances, and hand orientations.
- Test camera failure and hand-loss recovery.
- Measure tracking FPS and render FPS separately.
- Tune smoothing and thresholds.
- Complete README and known-limitations documentation.

**Deliverables**
- Test results.
- Setup and usage documentation.
- MVP release candidate.

**Exit criteria**
- P0 functional requirements pass.
- No known critical crash in the defined test scenarios.
- Performance limitations and supported environment are documented.

---

## 14. Testing Strategy

### 14.1 Unit tests

Unit-test logic that does not require a camera or graphics window:

- Euclidean distance and normalized distance calculations.
- Palm-width denominator handling.
- Finger extension/fold classification.
- Pinch threshold and hysteresis behavior.
- Gesture stabilization across a frame sequence.
- Hand-to-scene coordinate mapping and clamping.
- Two-hand distance-to-scale mapping.
- Missing-hand fallback behavior.

Use synthetic landmark fixtures for deterministic tests. Keep representative recorded landmark samples only if they are collected with consent and do not contain unnecessary personal imagery.

### 14.2 Integration tests

- OpenCV camera frame can be passed to MediaPipe.
- MediaPipe result can be converted into the internal tracking data structure.
- Tracking data can be passed to gesture classification.
- Interaction state can update the Panda3D scene.
- Closing the application releases camera and tracking resources.

### 14.3 Manual test matrix

| Test ID | Scenario | Expected result |
|---|---|---|
| MT-01 | No hand visible | Idle scene; status says no hands |
| MT-02 | Left hand visible | One hand tracked and labeled consistently |
| MT-03 | Right hand visible | One hand tracked and labeled consistently |
| MT-04 | Both hands visible | Two independent hand states are available |
| MT-05 | Open Palm held | Open Palm is recognized without flicker |
| MT-06 | Fist held | Fist is recognized without flicker |
| MT-07 | Pinch repeatedly opened/closed | Pinch enters/exits around configured thresholds |
| MT-08 | Victory held | Victory mode is recognized |
| MT-09 | Pointing held | Pointing is recognized |
| MT-10 | Hands move closer/farther | Main object scale changes in the correct direction |
| MT-11 | One hand leaves frame | Single-hand mode continues safely |
| MT-12 | Both hands leave frame | Controls stop using stale coordinates |
| MT-13 | Poor lighting / partial occlusion | Tracking may degrade gracefully; app remains responsive |
| MT-14 | Camera unavailable | Clear camera error is shown |
| MT-15 | Missing model file | Clear model-loading error is shown |
| MT-16 | Exit while camera active | Camera and app resources close cleanly |

### 14.4 Definition of Done

A feature is complete when:

- Its acceptance criteria pass.
- Relevant unit or integration tests are added or updated.
- The code is placed in the correct module.
- Errors and edge cases are handled.
- Configuration values are not unnecessarily hard-coded.
- README or technical notes are updated when behavior or setup changes.

---

## 15. Risks, Assumptions, and Mitigations

| Risk / assumption | Impact | Mitigation |
|---|---|---|
| Webcam lighting and background affect tracking quality | Landmark loss or noisy gesture classification | Test in varied conditions; show tracking status; avoid triggering actions on uncertain poses |
| Handedness may appear reversed in a mirrored preview | Left/right controls may feel incorrect | Define one coordinate/mirroring convention and test it end-to-end |
| Landmark coordinates are not absolute room coordinates | Incorrect expectations about 3D depth | Use normalized image x/y for scene position; document limitations of relative world landmarks |
| Gesture rules may fail under hand rotation or occlusion | Incorrect gestures | Use normalized geometric features, Unknown state, configurable thresholds, and real-camera tests |
| Inference can block rendering | Stuttering or latency | Start sequentially, measure, then use a latest-result bounded queue if needed |
| Excessive particle count can reduce FPS | Poor responsiveness | Start with 100–300 particles; profile before increasing |
| Package compatibility can change | Installation failure | Verify a known-good dependency set and pin versions for reproducible setup |
| Camera may be busy or unavailable | Application cannot start tracking | Provide actionable camera status and clean fallback behavior |
| Smoothing can make controls feel delayed | Poor interaction quality | Tune smoothing separately for position, pinch, and discrete gesture states |

### 15.1 Key technical limitations

- A standard RGB webcam does not provide reliable metric depth by itself.
- MediaPipe world landmarks describe hand-relative geometry; they are not a full room-coordinate tracking system.
- Hand tracking confidence can decrease with occlusion, motion blur, poor lighting, or hands outside the frame.
- Gesture classification based on geometric rules is intended for a small controlled gesture vocabulary, not general gesture understanding.
- Performance depends on CPU/GPU, camera driver, resolution, MediaPipe package/model, and rendering complexity.

---

## 16. Privacy and Data Handling

- Webcam frames are processed locally in the application.
- The application must not upload frames or landmarks to a remote service.
- The MVP must not record or save webcam video by default.
- If diagnostic recording is added in the future, it must be opt-in and clearly indicated.
- The README must explain that camera access is required and how to stop the application.

---

## 17. Configuration Proposal

Keep important runtime values in one configuration module or file. Suggested initial values:

```python
APP_CONFIG = {
    "camera": {
        "index": 0,
        "width": 640,
        "height": 480,
        "mirror_preview": True,
    },
    "tracking": {
        "model_path": "assets/models/hand_landmarker.task",
        "max_hands": 2,
        "detection_confidence": 0.5,
        "presence_confidence": 0.5,
        "tracking_confidence": 0.5,
    },
    "gesture": {
        "pinch_enter_threshold": 0.30,
        "pinch_exit_threshold": 0.38,
        "confirmation_frames": 3,
    },
    "rendering": {
        "target_fps": 60,
        "particle_count": 200,
        "min_object_scale": 0.5,
        "max_object_scale": 2.5,
    },
}
```

These values are experimental defaults. Validate them on the actual camera and machine. In particular, the pinch enter/exit thresholds should use hysteresis and be calibrated using normalized distances from real samples.

---

## 18. Open Technical Decisions

The following decisions can remain open during the first milestones, but must be resolved before the relevant feature is implemented:

1. **Window layout:** one Panda3D window with an embedded camera preview, or a separate OpenCV preview window for MVP simplicity.
2. **Hand interaction roles:** fixed left/right roles or configurable roles.
3. **Visual theme:** cyan/blue holographic theme as the default, or a selectable theme system.
4. **Particle implementation:** Panda3D particle facilities versus a custom batched point/instancing approach; choose based on the desired look and measured performance.
5. **Threading:** retain sequential processing unless profiling shows that inference blocks rendering.
6. **Packaging:** run from source for MVP; evaluate PyInstaller or another packager only after the dependency set is stable.

---

## 19. Reference Documentation

Use official documentation as the primary source for APIs and setup details. Confirm current installation commands and API signatures when implementing because package versions may change.

- MediaPipe Hand Landmarker — Python: https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker/python
- MediaPipe Gesture Recognizer — Python: https://developers.google.com/edge/mediapipe/solutions/vision/gesture_recognizer/python
- MediaPipe Tasks overview: https://ai.google.dev/edge/mediapipe/solutions/guide
- OpenCV documentation: https://docs.opencv.org/
- Panda3D documentation: https://docs.panda3d.org/
- Panda3D task system: https://docs.panda3d.org/1.10/python/programming/tasks-and-events/tasks
- NumPy documentation: https://numpy.org/doc/
- pytest documentation: https://docs.pytest.org/

---

## 20. Final Product Acceptance Checklist

The MVP can be considered ready when all required items below are satisfied:

- [ ] Application starts from documented setup instructions.
- [ ] Webcam initializes and releases cleanly.
- [ ] MediaPipe detects up to two hands.
- [ ] Each detected hand provides 21 landmarks.
- [ ] Landmark skeleton visualization follows the hands.
- [ ] Handedness and preview mirroring are handled consistently.
- [ ] Open Palm, Fist, Pinch, Victory, and Pointing are recognized.
- [ ] Unknown/None state prevents ambiguous poses from triggering actions.
- [ ] Gesture and continuous-value smoothing are implemented and tunable.
- [ ] One-hand interaction works independently.
- [ ] Two-hand distance controls object scale.
- [ ] Gesture states control distinct particle behaviors.
- [ ] Missing hands and camera errors are handled safely.
- [ ] Tracking FPS and render FPS can be inspected.
- [ ] Relevant unit/integration tests pass.
- [ ] Privacy behavior and known limitations are documented.
- [ ] README includes installation, model setup, run, controls, and troubleshooting instructions.

---

**Document end — HandFX 3D PRD v1.0**

"""HandFX 3D entry point.

Phase 5 adds particle and gesture-driven effects to the 3D scene.

    python -m handfx.app            # environment smoke check
    python -m handfx.app --preview  # webcam preview window
    python -m handfx.app --track    # webcam + hand landmarks + gestures
    python -m handfx.app --scene    # hand-controlled 3D scene
    python -m handfx.app --benchmark  # tracking/gesture/particle timing
"""

from __future__ import annotations

import argparse
import logging
import sys
import time

import cv2
import numpy as np

from handfx.camera.webcam import CameraError, Webcam
from handfx.config import APP_CONFIG, get_model_path
from handfx.gestures.classifier import GestureClassifier
from handfx.gestures.features import extract_features
from handfx.gestures.stabilizer import GestureStabilizer
from handfx.interaction.gesture_controller import InteractionController
from handfx.rendering.scene import HandFXScene
from handfx.tracking.hand_tracker import HandTracker
from handfx.tracking.overlay import draw_tracking_overlay
from handfx.types import HandState, Point3, TrackingFrame
from handfx.utils.fps import FpsMeter
from handfx.utils.logging import setup_logging

log = logging.getLogger(__name__)

PREVIEW_WINDOW = "HandFX 3D - Camera Preview"
TRACKING_WINDOW = "HandFX 3D - Hand Tracking"
QUIT_KEYS = (ord("q"), 27)  # Q or ESC


class _HandGestureState:
    """Per-hand classifier + stabilizer chain."""

    def __init__(self) -> None:
        self._classifier = GestureClassifier()
        self._stabilizer = GestureStabilizer(
            confirmation_frames=APP_CONFIG["gesture"]["confirmation_frames"]
        )

    def update(self, hand: HandState) -> str:
        candidate = self._classifier.classify(extract_features(hand.landmarks))
        return self._stabilizer.update(candidate)


def _update_gestures(
    states: dict[str, _HandGestureState],
    tracking: TrackingFrame,
) -> list[str]:
    """Stabilized gesture per detected hand, aligned with ``tracking.hands``.

    Per-hand state is keyed by anatomical side and dropped when the hand
    leaves the frame, so a returning hand never reuses a stale gesture.
    """
    labels: list[str] = []
    seen: set[str] = set()
    for index, hand in enumerate(tracking.hands):
        key = hand.side if hand.side != "unknown" else f"hand-{index}"
        seen.add(key)
        labels.append(states.setdefault(key, _HandGestureState()).update(hand))
    for key in set(states) - seen:
        del states[key]
    return labels


def check_environment() -> bool:
    """Validate the pieces every later phase depends on."""
    model_path = get_model_path()
    if model_path.is_file():
        log.info("Hand landmarker model found: %s", model_path)
        return True
    log.error(
        "Hand landmarker model missing at %s - see README for the download step",
        model_path,
    )
    return False


def _draw_overlay(frame: np.ndarray, lines: list[str]) -> None:
    """Draw a readable status block in the top-left corner of the frame."""
    x, y0, line_height = 10, 26, 24
    for i, line in enumerate(lines):
        y = y0 + i * line_height
        # Black outline first so the text stays readable on any background.
        cv2.putText(frame, line, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(frame, line, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 1, cv2.LINE_AA)


def _show_frame(frame: np.ndarray, lines: list[str], window_name: str) -> bool:
    """Draw status lines and show the frame; returns False when the user quits."""
    _draw_overlay(frame, lines)
    cv2.imshow(window_name, frame)
    if (cv2.waitKey(1) & 0xFF) in QUIT_KEYS:
        return False
    return cv2.getWindowProperty(window_name, cv2.WND_PROP_VISIBLE) >= 1


def run_camera_preview() -> int:
    """Show the webcam feed with a status overlay until Q/ESC is pressed."""
    mirror = APP_CONFIG["camera"]["mirror_preview"]
    try:
        with Webcam() as webcam:
            while True:
                ok, frame = webcam.read()
                if not ok:
                    if not webcam.is_open:
                        log.error("Camera stream lost; closing preview")
                        return 1
                    continue
                if mirror:
                    frame = cv2.flip(frame, 1)
                lines = [
                    f"Camera {webcam.index} | {webcam.width}x{webcam.height} | {webcam.backend_name}",
                    f"Capture FPS: {webcam.fps:5.1f}",
                    "Q or ESC: quit",
                ]
                if not _show_frame(frame, lines, PREVIEW_WINDOW):
                    return 0
    except CameraError as exc:
        log.error("%s", exc)
        return 1
    finally:
        cv2.destroyAllWindows()


def run_tracking_demo() -> int:
    """Show the webcam feed with hand landmarks and gestures until Q/ESC."""
    mirror = APP_CONFIG["camera"]["mirror_preview"]
    tracking_fps = FpsMeter()
    gesture_states: dict[str, _HandGestureState] = {}
    try:
        with Webcam() as webcam, HandTracker(mirrored_input=mirror) as tracker:
            while True:
                ok, frame = webcam.read()
                if not ok:
                    if not webcam.is_open:
                        log.error("Camera stream lost; closing tracking demo")
                        return 1
                    continue
                if mirror:
                    frame = cv2.flip(frame, 1)
                started = time.perf_counter()
                tracking = tracker.process(frame, int(time.monotonic() * 1000))
                inference_ms = (time.perf_counter() - started) * 1000
                tracking_fps.tick()
                draw_tracking_overlay(frame, tracking)
                gestures = _update_gestures(gesture_states, tracking)
                hand_labels = " | ".join(
                    f"{hand.side}: {gesture}"
                    for hand, gesture in zip(tracking.hands, gestures)
                )
                lines = [
                    f"Hands: {len(tracking.hands)} | Tracking FPS: {tracking_fps.fps:5.1f} | {inference_ms:5.1f} ms",
                    hand_labels or "No hands detected",
                    "Q or ESC: quit",
                ]
                if not _show_frame(frame, lines, TRACKING_WINDOW):
                    return 0
    except (CameraError, FileNotFoundError) as exc:
        log.error("%s", exc)
        return 1
    finally:
        cv2.destroyAllWindows()


def run_scene_demo() -> int:
    """Run the hand-controlled Panda3D scene until the window is closed."""
    mirror = APP_CONFIG["camera"]["mirror_preview"]
    webcam = Webcam()
    tracker: HandTracker | None = None
    scene: HandFXScene | None = None
    gesture_states: dict[str, _HandGestureState] = {}
    try:
        webcam.open()
        tracker = HandTracker(mirrored_input=mirror)
        controller = InteractionController(mirrored_input=mirror)
        scene = HandFXScene()

        def update_task(task):
            ok, frame = webcam.read()
            if not ok:
                if not webcam.is_open:
                    log.error("Camera stream lost; closing scene")
                    return task.done
                return task.cont
            if mirror:
                frame = cv2.flip(frame, 1)
            tracking = tracker.process(frame, int(time.monotonic() * 1000))
            gestures = _update_gestures(gesture_states, tracking)
            scene.apply(controller.update(tracking, gestures))
            return task.cont

        scene.taskMgr.add(update_task, "handfx-update")
        try:
            scene.run()
        except SystemExit:
            pass  # userExit() finalizes the window through sys.exit()
    except (CameraError, FileNotFoundError) as exc:
        log.error("%s", exc)
        return 1
    finally:
        if scene is not None:
            scene.destroy()
        if tracker is not None:
            tracker.close()
        webcam.release()
    return 0


def run_benchmark(frames: int = 120) -> int:
    """Measure tracking, gesture and particle throughput without camera or window.

    Inference is measured on blank frames, so it reflects the pipeline
    overhead rather than worst-case detection cost with a hand in view.
    """
    from handfx.gestures.classifier import GestureClassifier
    from handfx.gestures.features import extract_features
    from handfx.gestures.stabilizer import GestureStabilizer
    from handfx.rendering.particle_system import ParticleField

    log.info("Benchmark: tracking inference on %d blank 640x480 frames", frames)
    blank = np.zeros((480, 640, 3), dtype=np.uint8)
    with HandTracker(max_hands=2) as tracker:
        tracker.process(blank, 0)  # warm-up
        timings: list[float] = []
        for index in range(frames):
            started = time.perf_counter()
            tracker.process(blank, index + 1)
            timings.append((time.perf_counter() - started) * 1000.0)
    timings.sort()
    average = sum(timings) / len(timings)
    p95 = timings[min(len(timings) - 1, int(0.95 * len(timings)))]
    log.info(
        "Tracking inference (blank frames): avg %.2f ms | p95 %.2f ms | %.1f FPS",
        average,
        p95,
        1000.0 / average,
    )

    landmarks = [Point3(0.5 + 0.01 * i, 0.8 - 0.02 * i, 0.0) for i in range(21)]
    classifier = GestureClassifier()
    stabilizer = GestureStabilizer()
    iterations = 2000
    started = time.perf_counter()
    for _ in range(iterations):
        stabilizer.update(classifier.classify(extract_features(landmarks)))
    per_frame = (time.perf_counter() - started) / iterations * 1e6
    log.info("Gesture pipeline (features+classifier+stabilizer): %.1f us/frame", per_frame)

    rendering = APP_CONFIG["rendering"]
    field = ParticleField(
        count=rendering["particle_count"], bounds=rendering["particle_bounds"]
    )
    steps = 600
    started = time.perf_counter()
    for _ in range(steps):
        field.update(1 / 60, (0.3, 0.0, 0.2), "expand", 0.5)
    per_step = (time.perf_counter() - started) / steps * 1000
    log.info("Particle field (%d particles): %.3f ms/frame", field.count, per_step)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="handfx", description="HandFX 3D")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--preview",
        action="store_true",
        help="open the webcam preview window",
    )
    mode.add_argument(
        "--track",
        action="store_true",
        help="open the webcam window with hand landmark tracking",
    )
    mode.add_argument(
        "--scene",
        action="store_true",
        help="open the hand-controlled 3D scene",
    )
    mode.add_argument(
        "--benchmark",
        action="store_true",
        help="measure tracking, gesture and particle throughput (no camera)",
    )
    args = parser.parse_args(argv)
    setup_logging()
    if args.preview:
        return run_camera_preview()
    if args.track:
        return run_tracking_demo()
    if args.scene:
        return run_scene_demo()
    if args.benchmark:
        return run_benchmark()
    camera = APP_CONFIG["camera"]
    log.info("HandFX 3D starting (Phase 5)")
    log.info(
        "Camera config: index=%s, %sx%s",
        camera["index"],
        camera["width"],
        camera["height"],
    )
    return 0 if check_environment() else 1


if __name__ == "__main__":
    sys.exit(main())

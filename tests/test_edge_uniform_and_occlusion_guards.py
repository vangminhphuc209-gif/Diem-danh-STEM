"""Unit tests for K1/K2 uniform false-alert guards and blur occlusion detection."""

import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
EDGE = ROOT / "edge"
if str(EDGE) not in sys.path:
    sys.path.insert(0, str(EDGE))

from occlusion_detector import CameraOcclusionDetector
from uniform_checker import UniformChecker


@pytest.fixture(scope="module")
def checker():
    return UniformChecker(use_person_detector=False)


def _make_textured_wall(h: int = 720, w: int = 1280, seed: int = 42) -> np.ndarray:
    """Create a realistic textured wall/gate background with NO human present."""
    rng = np.random.default_rng(seed)
    img = rng.integers(90, 170, size=(h, w, 3), dtype=np.uint8)
    # Add sharp geometric gate bars so Laplacian variance is high (not blurry, not dark)
    for x in range(80, w, 120):
        cv2.rectangle(img, (x, 100), (x + 14, h - 80), (45, 55, 65), -1)
    cv2.rectangle(img, (60, 180), (w - 60, 205), (180, 190, 195), -1)
    return img


def test_blur_occlusion_detected_while_sharp_scene_is_clear():
    det = CameraOcclusionDetector(threshold_percent=60.0)
    sharp_scene = _make_textured_wall()
    assert det.analyze_frame(sharp_scene) < 20.0

    blurred_tape = cv2.GaussianBlur(sharp_scene, (151, 151), 60)
    assert det.analyze_frame(blurred_tape) >= 60.0


@pytest.mark.parametrize("weekday", [0, 1, 2, 4])
def test_k1_dark_frame_with_stale_body_box_is_skipped(checker, weekday):
    dark_frame = np.full((720, 1280, 3), 8, dtype=np.uint8)
    res = checker.predict(
        dark_frame,
        body_box=(320, 120, 300, 480),
        weekday_override=weekday,
        hour_override=8,
    )
    assert res["status"] == "SKIP"


@pytest.mark.parametrize("weekday", [0, 1, 2, 4])
def test_k1_empty_wall_with_stale_body_box_is_skipped_when_pose_available(checker, weekday):
    if checker.pose_estimator is None or not checker.pose_estimator.available:
        pytest.skip("YOLOv8-Pose not available in this environment")
    wall = _make_textured_wall()
    res = checker.predict(
        wall,
        body_box=(340, 110, 340, 500),
        weekday_override=weekday,
        hour_override=8,
    )
    assert res["status"] == "SKIP"


def test_k2_closeup_face_dominating_box_is_skipped(checker):
    wall = _make_textured_wall()
    # Body box (x=300, y=100, w=320, h=260), face_box=(top=115, right=560, bottom=335, left=350)
    # Below chin has < 42 px remaining -> must SKIP rather than scoring neck/collar
    res = checker.predict(
        wall,
        body_box=(300, 100, 320, 260),
        face_box=(115, 560, 335, 350),
        weekday_override=1,
        hour_override=8,
    )
    assert res["status"] == "SKIP"


def test_k2_edge_clipped_body_box_is_skipped(checker):
    wall = _make_textured_wall()
    res = checker.predict(
        wall,
        body_box=(2, 120, 260, 440),
        weekday_override=1,
        hour_override=8,
    )
    assert res["status"] == "SKIP"


def test_predict_tracks_supports_async_snapshot_dicts(checker):
    wall = _make_textured_wall()
    snap_tracks = {
        7: {
            "id": 7,
            "body_box": (340, 110, 340, 500),
            "face_location": (140, 540, 260, 420),
            "student_id": None,
            "uniform_status": None,
            "_last_uniform_body_area": 0,
        }
    }
    out = checker.predict_tracks(wall, snap_tracks, frame_count=0, check_interval=6, weekday_override=1)
    assert 7 in out
    assert out[7]["status"] == "SKIP"

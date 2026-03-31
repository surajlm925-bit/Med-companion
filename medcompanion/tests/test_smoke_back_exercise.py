"""
Smoke tests for the back exercise pipeline.
Verifies MediaPipe, OpenCV, angle calculation, pose extraction,
analyze_back_exercise() entry point, and template functions.

Run from repo root: pytest tests/test_smoke_back_exercise.py -v
"""
import sys
import os
import math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import pytest
import cv2
import numpy as np

from analysis.pose_estimator import (
    calculate_angle,
    extract_pose_data,
    ensure_model,
    MODEL_PATH,
)
from analysis.back_exercise_analyzer import (
    _smooth,
    _count_reps_back,
    _detect_holds,
    _compute_scores,
    _analyze_rep_exercise,
    _analyze_hold_exercise,
    _analyze_prone_fallback,
    analyze_back_exercise,
    BACK_EXERCISE_PROFILES,
    BACK_PROFILE_KEYS,
    FORM_ERROR_MESSAGES,
)
from analysis.frames import extract_n_frames
from bot.templates import (
    back_exercise_patient_feedback,
    back_exercise_doctor_alert,
)


# ──────────────────────────────────────────────────────────
# Helper: create a synthetic test video
# ──────────────────────────────────────────────────────────

def _create_black_video(path: str, frames: int = 30, fps: int = 30, w: int = 320, h: int = 240):
    """Create a blank black video (no person)."""
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(path, fourcc, fps, (w, h))
    for _ in range(frames):
        writer.write(np.zeros((h, w, 3), dtype=np.uint8))
    writer.release()


def _create_white_silhouette_video(path: str, frames: int = 30, fps: int = 30):
    """
    Create a video with a crude white stick-figure-like shape on black.
    Not a real person, but enough to test that MediaPipe + OpenCV pipeline
    doesn't crash on non-empty frames.
    """
    h, w = 480, 640
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(path, fourcc, fps, (w, h))
    for i in range(frames):
        frame = np.zeros((h, w, 3), dtype=np.uint8)
        # Draw a simple vertical white line (torso-like)
        cx = w // 2 + int(10 * math.sin(i * 0.2))
        cv2.line(frame, (cx, 100), (cx, 350), (255, 255, 255), 8)
        # Head
        cv2.circle(frame, (cx, 80), 30, (255, 255, 255), -1)
        # Arms
        cv2.line(frame, (cx - 60, 180), (cx + 60, 180), (255, 255, 255), 6)
        # Legs
        cv2.line(frame, (cx, 350), (cx - 50, 460), (255, 255, 255), 6)
        cv2.line(frame, (cx, 350), (cx + 50, 460), (255, 255, 255), 6)
        writer.write(frame)
    writer.release()


def _tmp_video(name: str) -> str:
    return os.path.join(os.path.dirname(__file__), f"_smoke_{name}.mp4")


# ──────────────────────────────────────────────────────────
# 1. MediaPipe model + imports
# ──────────────────────────────────────────────────────────

def test_mediapipe_importable():
    """Smoke: mediapipe and its tasks module import without error."""
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision
    assert hasattr(mp, "Image")
    assert hasattr(vision, "PoseLandmarker")


def test_ensure_model_downloads():
    """Smoke: ensure_model() returns a valid path to the .task file."""
    path = ensure_model()
    assert os.path.exists(path)
    assert path.endswith(".task")


# ──────────────────────────────────────────────────────────
# 2. calculate_angle()
# ──────────────────────────────────────────────────────────

class _Pt:
    def __init__(self, x, y):
        self.x = x
        self.y = y


def test_calculate_angle_right_angle():
    """90-degree angle at vertex."""
    a = _Pt(0, 0)
    b = _Pt(0, 1)
    c = _Pt(1, 1)
    angle = calculate_angle(a, b, c)
    assert 89.0 <= angle <= 91.0


def test_calculate_angle_straight_line():
    """180-degree angle (straight line)."""
    a = _Pt(0, 0)
    b = _Pt(1, 0)
    c = _Pt(2, 0)
    angle = calculate_angle(a, b, c)
    assert angle >= 179.0


# ──────────────────────────────────────────────────────────
# 3. extract_pose_data() with synthetic video
# ──────────────────────────────────────────────────────────

def test_extract_pose_data_black_video_no_person():
    """Smoke: blank video returns person_detected=False, no crash."""
    vid = _tmp_video("black")
    try:
        _create_black_video(vid, frames=15)
        result = extract_pose_data(vid)
        assert result["person_detected"] is False
        assert result["total_frames_processed"] > 0
        assert isinstance(result["angles"], dict)
    finally:
        os.remove(vid)


def test_extract_pose_data_silhouette_video():
    """Smoke: video with shapes processes without crashing (person may or may not be detected)."""
    vid = _tmp_video("silhouette")
    try:
        _create_white_silhouette_video(vid, frames=15)
        result = extract_pose_data(vid)
        # Don't assert person_detected — MediaPipe may or may not see the crude shapes
        assert "person_detected" in result
        assert result["total_frames_processed"] > 0
        assert "left_hip" in result["angles"]
    finally:
        os.remove(vid)


def test_extract_pose_data_nonexistent_file():
    """Smoke: missing file returns safe defaults."""
    result = extract_pose_data("/nonexistent/video.mp4")
    assert result["person_detected"] is False
    assert result["total_frames_processed"] == 0


# ──────────────────────────────────────────────────────────
# 4. extract_n_frames() with synthetic video
# ──────────────────────────────────────────────────────────

def test_extract_n_frames_black_video():
    """Smoke: frame extraction from synthetic video returns base64 strings."""
    vid = _tmp_video("frames")
    try:
        _create_black_video(vid, frames=30)
        frames = extract_n_frames(vid, n=3)
        assert len(frames) == 3
        assert all(isinstance(f, str) for f in frames)
        assert all(len(f) > 100 for f in frames)  # base64 is long
    finally:
        os.remove(vid)


# ──────────────────────────────────────────────────────────
# 5. analyze_back_exercise() — full pipeline, no person
# ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_analyze_back_exercise_no_person():
    """Smoke: blank video → no person → early return, no GPT call."""
    vid = _tmp_video("no_person")
    try:
        _create_black_video(vid, frames=15)
        result = await analyze_back_exercise(vid, "glute_bridge", target_reps=10)
        assert result["compliant"] is False
        assert result["status"] == "not_completed"
        assert result["exercise_type"] == "glute_bridge"
        assert result["api_calls"] == 0
        assert "No person detected" in result["notes"]
    finally:
        os.remove(vid)


@pytest.mark.asyncio
async def test_analyze_back_exercise_unknown_type():
    """Smoke: unknown exercise type returns error dict, no crash."""
    result = await analyze_back_exercise("/fake.mp4", "nonexistent_exercise")
    assert result["compliant"] is False
    assert "not in back exercise profiles" in result["notes"]
    assert result["api_calls"] == 0


# ──────────────────────────────────────────────────────────
# 6. Pipeline functions (local, no GPT)
# ──────────────────────────────────────────────────────────

def test_smooth_integration():
    """Smoke: _smooth works with real-ish angle data."""
    angles = [90.0, 92.0, 88.0, 95.0, 91.0, 89.0, 93.0, 87.0, 94.0, 90.0]
    result = _smooth(angles)
    assert len(result) == len(angles)
    # Smoothed values should be less extreme
    assert max(result) <= max(angles)
    assert min(result) >= min(angles)


def test_count_reps_back_full_cycle():
    """Smoke: rep counting with a realistic glute bridge cycle."""
    # Simulate 3 glute bridge reps: rest(100) -> peak(162) -> rest(100)
    cycle = [100, 105, 120, 140, 158, 162, 160, 145, 125, 108, 100]
    angles = cycle * 3 + [100] * 5
    result = _count_reps_back(angles, contracted_angle=160, extended_angle=110)
    assert result["reps"] >= 2  # Should detect at least 2 reps


def test_detect_holds_with_movement():
    """Smoke: hold detection with pelvic-tilt-like data."""
    cycle = [100.0] * 5 + [115.0, 118.0, 120.0, 117.0, 112.0] + [100.0] * 5
    angles = cycle * 3
    result = _detect_holds(angles, min_angle_change=15)
    assert result >= 2


def test_compute_scores_smoke():
    """Smoke: scoring produces valid 0-100 range."""
    scores = _compute_scores(7, 10, ["early_descent"], num_error_types=5)
    assert 0 <= scores["form_score"] <= 100
    assert 0 <= scores["completion_score"] <= 100
    assert 0 <= scores["overall_score"] <= 100
    assert scores["completion_score"] == 70


def test_analyze_rep_exercise_glute_bridge():
    """Smoke: _analyze_rep_exercise with synthetic glute bridge data."""
    cycle = [100.0] * 5 + [120.0, 140.0, 158.0, 163.0, 163.0] + [155.0, 140.0, 120.0, 105.0, 100.0]
    pose_data = {
        "angles": {"left_hip": cycle * 2 + [100.0] * 5, "right_hip": cycle * 2 + [100.0] * 5},
        "total_frames_processed": 30,
        "fps": 30.0,
        "duration_seconds": 1.0,
        "person_detected": True,
    }
    profile = BACK_EXERCISE_PROFILES["glute_bridge"]
    result = _analyze_rep_exercise(pose_data, profile, target_reps=3)
    assert "reps_detected" in result
    assert "form_errors" in result
    assert isinstance(result["form_errors"], list)


def test_analyze_hold_exercise_pelvic_tilt():
    """Smoke: _analyze_hold_exercise with synthetic pelvic tilt data."""
    cycle = [100.0] * 5 + [115.0, 118.0, 116.0, 114.0] + [100.0] * 5
    pose_data = {
        "angles": {"left_hip": cycle * 3 + [100.0] * 3},
        "total_frames_processed": 30,
        "fps": 30.0,
        "duration_seconds": 1.0,
        "person_detected": True,
    }
    profile = BACK_EXERCISE_PROFILES["pelvic_tilt"]
    result = _analyze_hold_exercise(pose_data, profile, target_reps=3)
    assert "holds_detected" in result
    assert isinstance(result["form_errors"], list)


def test_analyze_prone_fallback_no_person():
    """Smoke: prone fallback with no detection, needs vision."""
    pose_data = {
        "angles": {"left_hip": []},
        "total_frames_processed": 10,
        "person_detected": False,
    }
    profile = BACK_EXERCISE_PROFILES["childs_pose"]
    result = _analyze_prone_fallback(pose_data, profile, target_reps=3)
    assert result["needs_vision_fallback"] is True
    assert result["confidence"] == "low"


# ──────────────────────────────────────────────────────────
# 7. Template functions
# ──────────────────────────────────────────────────────────

def test_back_exercise_patient_feedback_good():
    """Patient message for high-scoring exercise."""
    msg = back_exercise_patient_feedback(
        task_name="Glute Bridges",
        reps_or_holds=10,
        target=10,
        form_score=90,
        overall_score=95,
    )
    assert "Glute Bridges" in msg
    assert "10/10" in msg
    assert "90/100" in msg
    assert "great session" in msg.lower() or "💪" in msg


def test_back_exercise_patient_feedback_with_tips():
    """Patient message includes error tips."""
    msg = back_exercise_patient_feedback(
        task_name="Glute Bridges",
        reps_or_holds=5,
        target=10,
        form_score=40,
        overall_score=50,
        error_tips=["keep your hips level", "hold the top position"],
    )
    assert "keep your hips level" in msg
    assert "hold the top position" in msg


def test_back_exercise_doctor_alert():
    """Doctor alert message format."""
    msg = back_exercise_doctor_alert(
        patient_name="John",
        task_name="Cat-Cow Stretch",
        reps_or_holds=8,
        target=10,
        form_score=70,
        overall_score=75,
        form_errors=["limited range of motion"],
    )
    assert "John" in msg
    assert "Cat-Cow Stretch" in msg
    assert "8/10" in msg
    assert "70/100" in msg
    assert "limited range of motion" in msg


# ──────────────────────────────────────────────────────────
# 8. Profile registry completeness
# ──────────────────────────────────────────────────────────

def test_all_10_profiles_exist():
    """All 10 back exercise profiles are registered."""
    expected = {
        "pelvic_tilt", "cat_cow", "knee_to_chest", "glute_bridge",
        "bird_dog", "dead_bug", "childs_pose", "mckenzie_press_up",
        "hamstring_stretch", "clamshell",
    }
    assert BACK_PROFILE_KEYS == expected


def test_all_profile_errors_have_messages():
    """Every error key in profiles has a plain-English message."""
    for profile in BACK_EXERCISE_PROFILES.values():
        for err in profile.get("key_errors", []):
            assert err in FORM_ERROR_MESSAGES, f"Missing message for: {err}"


def test_profiles_have_required_fields():
    """Every profile has mode, primary_joint, key_errors, bilateral."""
    for name, profile in BACK_EXERCISE_PROFILES.items():
        assert "mode" in profile, f"{name} missing 'mode'"
        assert "primary_joint" in profile, f"{name} missing 'primary_joint'"
        assert "key_errors" in profile, f"{name} missing 'key_errors'"
        assert "bilateral" in profile, f"{name} missing 'bilateral'"
        assert profile["mode"] in ("hold", "rep", "prone_fallback"), f"{name} has invalid mode"

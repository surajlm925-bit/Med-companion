"""
Tests for BackExerciseAnalyzer analysis functions.
Run from repo root: pytest tests/test_back_exercise_analyzer.py -v
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import pytest
from analysis.back_exercise_analyzer import (
    _smooth,
    _count_reps_back,
    _detect_holds,
    _compute_scores,
    _analyze_rep_exercise,
    _analyze_hold_exercise,
    _analyze_prone_fallback,
    BACK_EXERCISE_PROFILES,
    BACK_PROFILE_KEYS,
    FORM_ERROR_MESSAGES,
)


# ──────────────────────────────────────────────────────────
# _smooth
# ──────────────────────────────────────────────────────────

def test_smooth_returns_same_length():
    angles = [100.0, 110.0, 120.0, 115.0, 105.0]
    result = _smooth(angles)
    assert len(result) == len(angles)


def test_smooth_reduces_noise():
    noisy = [100.0, 200.0, 100.0, 200.0, 100.0]
    smoothed = _smooth(noisy)
    assert smoothed[2] > 100.0


def test_smooth_short_list_unchanged():
    short = [100.0, 110.0]
    assert _smooth(short) == short


# ──────────────────────────────────────────────────────────
# _count_reps_back
# ──────────────────────────────────────────────────────────

def test_count_reps_back_detects_two_reps():
    angles = [
        100, 100, 105, 110,
        120, 135, 150, 162, 165,
        162, 150, 135, 120, 108,
        105, 100, 100,
        120, 140, 158, 163, 165,
        160, 145, 130, 112, 105,
        100, 100,
    ]
    result = _count_reps_back(angles, contracted_angle=160, extended_angle=110)
    assert result["reps"] == 2
    assert len(result["per_rep"]) == 2
    assert result["per_rep"][0]["peak_angle"] >= 160


def test_count_reps_back_no_reps_when_flat():
    angles = [110.0] * 20
    result = _count_reps_back(angles, contracted_angle=160, extended_angle=110)
    assert result["reps"] == 0


def test_count_reps_back_returns_empty_for_short_input():
    result = _count_reps_back([100, 110], contracted_angle=160, extended_angle=110)
    assert result["reps"] == 0


# ──────────────────────────────────────────────────────────
# _detect_holds
# ──────────────────────────────────────────────────────────

def test_detect_holds_counts_two_holds():
    angles = (
        [100.0] * 5 +
        [115.0, 125.0, 128.0, 126.0, 115.0] +
        [105.0] * 5 +
        [112.0, 122.0, 127.0, 125.0, 110.0] +
        [100.0] * 5
    )
    result = _detect_holds(angles, min_angle_change=15)
    assert result == 2


def test_detect_holds_returns_zero_for_no_movement():
    angles = [100.0] * 20
    assert _detect_holds(angles, min_angle_change=15) == 0


def test_detect_holds_short_input():
    assert _detect_holds([100.0, 110.0], min_angle_change=15) == 0


# ──────────────────────────────────────────────────────────
# _compute_scores
# ──────────────────────────────────────────────────────────

def test_compute_scores_perfect():
    scores = _compute_scores(reps_or_holds_detected=10, target_reps_or_holds=10, form_errors=[])
    assert scores["completion_score"] == 100
    assert scores["form_score"] == 100
    assert scores["overall_score"] == 100


def test_compute_scores_partial_completion():
    scores = _compute_scores(reps_or_holds_detected=5, target_reps_or_holds=10, form_errors=[])
    assert scores["completion_score"] == 50
    assert scores["form_score"] == 100
    assert scores["overall_score"] == 70


def test_compute_scores_form_errors_penalize():
    scores = _compute_scores(
        reps_or_holds_detected=10,
        target_reps_or_holds=10,
        form_errors=["early_descent", "hip_drop"],
        num_error_types=5,
    )
    assert scores["form_score"] == 60
    assert scores["completion_score"] == 100
    assert scores["overall_score"] == 84


def test_compute_scores_no_divide_by_zero():
    scores = _compute_scores(reps_or_holds_detected=0, target_reps_or_holds=0, form_errors=[])
    assert "overall_score" in scores


# ──────────────────────────────────────────────────────────
# _analyze_rep_exercise
# ──────────────────────────────────────────────────────────

def _make_glute_bridge_pose_data(reps: int = 2, peak_angle: float = 163.0) -> dict:
    cycle = (
        [100.0] * 5 +
        [120.0, 140.0, 155.0, peak_angle, peak_angle] +
        [155.0, 140.0, 120.0, 105.0, 100.0]
    )
    angles = cycle * reps + [100.0] * 5
    return {
        "angles": {
            "left_hip": angles,
            "right_hip": angles,
        },
        "total_frames_processed": len(angles),
        "fps": 30.0,
        "duration_seconds": len(angles) / 30.0,
        "person_detected": True,
    }


def test_analyze_rep_exercise_counts_reps():
    pose_data = _make_glute_bridge_pose_data(reps=3)
    profile = BACK_EXERCISE_PROFILES["glute_bridge"]
    result = _analyze_rep_exercise(pose_data, profile, target_reps=3)
    assert result["reps_detected"] == 3


def test_analyze_rep_exercise_good_form_no_errors():
    pose_data = _make_glute_bridge_pose_data(reps=2, peak_angle=165.0)
    profile = BACK_EXERCISE_PROFILES["glute_bridge"]
    result = _analyze_rep_exercise(pose_data, profile, target_reps=2)
    assert "early_descent" not in result["form_errors"]


def test_analyze_rep_exercise_detects_early_descent():
    pose_data = _make_glute_bridge_pose_data(reps=3, peak_angle=145.0)
    profile = BACK_EXERCISE_PROFILES["glute_bridge"]
    result = _analyze_rep_exercise(pose_data, profile, target_reps=3)
    assert "early_descent" in result["form_errors"]


def test_analyze_rep_exercise_symmetry_score_for_bilateral():
    pose_data = _make_glute_bridge_pose_data(reps=2)
    profile = BACK_EXERCISE_PROFILES["glute_bridge"]
    result = _analyze_rep_exercise(pose_data, profile, target_reps=2)
    assert result["symmetry_score"] == 1.0


# ──────────────────────────────────────────────────────────
# _analyze_hold_exercise
# ──────────────────────────────────────────────────────────

def _make_pelvic_tilt_pose_data(holds: int = 3) -> dict:
    cycle = [100.0] * 5 + [115.0, 118.0, 116.0, 114.0] + [100.0] * 5
    angles = cycle * holds + [100.0] * 3
    return {
        "angles": {"left_hip": angles},
        "total_frames_processed": len(angles),
        "fps": 30.0,
        "duration_seconds": len(angles) / 30.0,
        "person_detected": True,
    }


def test_analyze_hold_exercise_counts_holds():
    pose_data = _make_pelvic_tilt_pose_data(holds=3)
    profile = BACK_EXERCISE_PROFILES["pelvic_tilt"]
    result = _analyze_hold_exercise(pose_data, profile, target_reps=3)
    assert result["holds_detected"] == 3


def test_analyze_hold_exercise_no_movement_flags_error():
    pose_data = {
        "angles": {"left_hip": [100.0] * 30},
        "total_frames_processed": 30,
        "fps": 30.0,
        "duration_seconds": 1.0,
        "person_detected": True,
    }
    profile = BACK_EXERCISE_PROFILES["pelvic_tilt"]
    result = _analyze_hold_exercise(pose_data, profile, target_reps=10)
    assert len(result["form_errors"]) > 0
    assert result["form_errors"][0] == "insufficient_tilt"


# ──────────────────────────────────────────────────────────
# _analyze_prone_fallback
# ──────────────────────────────────────────────────────────

def test_prone_fallback_no_person_needs_vision():
    pose_data = {
        "angles": {"left_hip": []},
        "total_frames_processed": 10,
        "fps": 30.0,
        "duration_seconds": 5.0,
        "person_detected": False,
    }
    profile = BACK_EXERCISE_PROFILES["childs_pose"]
    result = _analyze_prone_fallback(pose_data, profile, target_reps=3)
    assert result["needs_vision_fallback"] is True
    assert result["confidence"] == "low"


def test_prone_fallback_person_detected_medium_confidence():
    angles = [90.0, 92.0, 85.0, 88.0, 91.0] * 5
    pose_data = {
        "angles": {"left_hip": angles},
        "total_frames_processed": 25,
        "fps": 30.0,
        "duration_seconds": 5.0,
        "person_detected": True,
    }
    profile = BACK_EXERCISE_PROFILES["mckenzie_press_up"]
    result = _analyze_prone_fallback(pose_data, profile, target_reps=10)
    assert result["confidence"] in ("medium", "low")
    assert result["needs_vision_fallback"] is False


# ──────────────────────────────────────────────────────────
# Profile registry completeness
# ──────────────────────────────────────────────────────────

def test_all_10_profiles_registered():
    expected = {
        "pelvic_tilt", "cat_cow", "knee_to_chest", "glute_bridge",
        "bird_dog", "dead_bug", "childs_pose", "mckenzie_press_up",
        "hamstring_stretch", "clamshell",
    }
    assert expected == BACK_PROFILE_KEYS


def test_all_form_errors_have_plain_english():
    for profile in BACK_EXERCISE_PROFILES.values():
        for err in profile.get("key_errors", []):
            assert err in FORM_ERROR_MESSAGES, f"Missing plain English for error: {err}"


# ──────────────────────────────────────────────────────────
# Routing helper
# ──────────────────────────────────────────────────────────

def test_back_profile_keys_match_profiles():
    assert BACK_PROFILE_KEYS == set(BACK_EXERCISE_PROFILES.keys())


def test_back_profile_keys_has_10_entries():
    assert len(BACK_PROFILE_KEYS) == 10

import numpy as np
from typing import List, Dict, Any


EXERCISE_PROFILES = {
    "squat": {
        "primary_joint": "left_knee",
        "secondary_joint": "right_knee",
        "contracted_angle": 110,
        "extended_angle": 160,
        "ideal_depth_angle": 105,
    },
    "arm_raise": {
        "primary_joint": "left_shoulder",
        "secondary_joint": "right_shoulder",
        "contracted_angle": 150,
        "extended_angle": 40,
        "ideal_depth_angle": 160,
    },
    "bicep_curl": {
        "primary_joint": "left_elbow",
        "secondary_joint": "right_elbow",
        "contracted_angle": 60,
        "extended_angle": 140,
        "ideal_depth_angle": 50,
    },
    "knee_extension": {
        "primary_joint": "left_knee",
        "secondary_joint": "right_knee",
        "contracted_angle": 110,
        "extended_angle": 160,
        "ideal_depth_angle": 100,
    },
    "hip_flexion": {
        "primary_joint": "left_hip",
        "secondary_joint": "right_hip",
        "contracted_angle": 100,
        "extended_angle": 160,
        "ideal_depth_angle": 90,
    },
    "shoulder_press": {
        "primary_joint": "left_elbow",
        "secondary_joint": "right_elbow",
        "contracted_angle": 80,
        "extended_angle": 160,
        "ideal_depth_angle": 170,
    },
    "leg_raise": {
        "primary_joint": "left_hip",
        "secondary_joint": "right_hip",
        "contracted_angle": 80,
        "extended_angle": 160,
        "ideal_depth_angle": 70,
    },
}


def count_reps(
    angles: List[float],
    contracted_threshold: float,
    extended_threshold: float,
) -> Dict[str, Any]:
    """Count reps by detecting state transitions in joint angle data."""
    if len(angles) < 5:
        return {"reps": 0, "per_rep": [], "note": "Not enough data points"}

    arr = np.array(angles, dtype=float)
    kernel_size = max(3, len(arr) // 20)
    if kernel_size % 2 == 0:
        kernel_size += 1
    smoothed = np.convolve(arr, np.ones(kernel_size) / kernel_size, mode="valid")

    is_flexion = contracted_threshold < extended_threshold

    reps = []
    state = "unknown"
    current_rep_min = None
    current_rep_max = None
    rep_start_idx = None

    for i, angle in enumerate(smoothed):
        if is_flexion:
            in_contracted = angle < contracted_threshold
            in_extended = angle > extended_threshold
        else:
            in_contracted = angle > contracted_threshold
            in_extended = angle < extended_threshold

        if state == "unknown":
            if in_extended:
                state = "extended"
            elif in_contracted:
                state = "contracted"
                current_rep_min = angle
                current_rep_max = angle
                rep_start_idx = i

        elif state == "extended":
            if in_contracted:
                state = "contracted"
                current_rep_min = angle
                current_rep_max = angle
                rep_start_idx = i

        elif state == "contracted":
            if current_rep_min is not None:
                current_rep_min = min(current_rep_min, angle) if is_flexion else current_rep_min
                current_rep_max = max(current_rep_max, angle) if not is_flexion else current_rep_max

            if in_extended:
                depth = current_rep_min if is_flexion else current_rep_max
                reps.append({
                    "rep_number": len(reps) + 1,
                    "depth_angle": round(float(depth), 1),
                    "frame_span": i - (rep_start_idx or 0),
                })
                state = "extended"
                current_rep_min = None
                current_rep_max = None
                rep_start_idx = None

    return {"reps": len(reps), "per_rep": reps}


def analyze_exercise(
    pose_data: Dict[str, Any],
    exercise_type: str,
    target_reps: int,
) -> Dict[str, Any]:
    """Full exercise analysis from pose data. No API calls."""
    exercise_lower = exercise_type.lower().replace(" ", "_").replace("-", "_")
    profile = EXERCISE_PROFILES.get(exercise_lower)

    if not profile:
        return {
            "compliant": False,
            "exercise_type": exercise_type,
            "reps_completed": 0,
            "target_reps": target_reps,
            "completion_percentage": 0,
            "error": f"Unknown exercise: {exercise_type}",
            "supported_exercises": list(EXERCISE_PROFILES.keys()),
        }

    if not pose_data.get("person_detected", False):
        return {
            "compliant": False,
            "exercise_type": exercise_type,
            "reps_completed": 0,
            "target_reps": target_reps,
            "completion_percentage": 0,
            "notes": "No person detected in video",
        }

    primary_angles = pose_data["angles"].get(profile["primary_joint"], [])
    secondary_angles = pose_data["angles"].get(profile["secondary_joint"], [])

    primary_result = count_reps(
        primary_angles,
        profile["contracted_angle"],
        profile["extended_angle"],
    )

    secondary_result = count_reps(
        secondary_angles,
        profile["contracted_angle"],
        profile["extended_angle"],
    )

    reps_completed = primary_result["reps"]

    good_reps = 0
    form_issues = []
    ideal = profile["ideal_depth_angle"]
    is_flexion = profile["contracted_angle"] < profile["extended_angle"]

    for rep in primary_result["per_rep"]:
        depth = rep["depth_angle"]
        if is_flexion:
            is_good = depth <= ideal + 15
        else:
            is_good = depth >= ideal - 15

        if is_good:
            good_reps += 1
        else:
            form_issues.append(
                f"Rep {rep['rep_number']}: depth {depth} degrees "
                f"(target: {'<' if is_flexion else '>'}{ideal + 15 if is_flexion else ideal - 15} degrees)"
            )

    symmetry_score = None
    if primary_result["reps"] > 0 and secondary_result["reps"] > 0:
        max_reps = max(primary_result["reps"], secondary_result["reps"])
        min_reps = min(primary_result["reps"], secondary_result["reps"])
        symmetry_score = round(min_reps / max_reps, 2)

    completion_pct = round((reps_completed / target_reps * 100) if target_reps > 0 else 0, 1)
    compliant = reps_completed >= (target_reps * 0.7)

    return {
        "compliant": compliant,
        "exercise_type": exercise_type,
        "reps_completed": reps_completed,
        "target_reps": target_reps,
        "completion_percentage": completion_pct,
        "good_form_reps": good_reps,
        "form_issues": form_issues,
        "symmetry_score": symmetry_score,
        "duration_seconds": pose_data.get("duration_seconds", 0),
        "per_rep_data": primary_result["per_rep"],
        "primary_joint": profile["primary_joint"],
    }

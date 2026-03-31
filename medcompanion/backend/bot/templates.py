"""
bot/templates.py — Telegram message templates.
"""


def reminder_medicine(task_name: str, dosage: str = "", instructions: str = "") -> str:
    msg = f"💊 *Time for your medicine!*\n\n*{task_name}*"
    if dosage:
        msg += f"\nDosage: {dosage}"
    if instructions:
        msg += f"\n_{instructions}_"
    msg += "\n\nPlease take it now and send me a short video clip so I can record your dose ✅"
    return msg


def reminder_exercise(task_name: str, sets: int = 0, reps: int = 0, instructions: str = "") -> str:
    msg = f"🏃 *Time for your exercise!*\n\n*{task_name}*"
    if sets and reps:
        msg += f"\nTarget: {sets} sets × {reps} reps"
    if instructions:
        msg += f"\n_{instructions}_"
    msg += "\n\nComplete your session and send me a short video when you're done 🎥"
    return msg


def followup_message(task_name: str) -> str:
    return (
        f"👋 Just checking in — did you complete *{task_name}*?\n"
        "If yes, please send me the video when you can 😊"
    )


def analysis_confirmed(task_name: str) -> str:
    return f"✅ Great job! I've recorded your *{task_name}* as completed. Keep it up! 💪"


def analysis_late(task_name: str, delay: int) -> str:
    return (
        f"✅ Got it! Recorded *{task_name}* as completed ({delay} min late).\n"
        "Try to keep to the schedule when you can 😊"
    )


def analysis_partial(task_name: str, reps: int, target: int, feedback: str) -> str:
    return (
        f"👍 Good effort on *{task_name}*!\n"
        f"I counted *{reps}/{target} reps*.\n"
        f"_{feedback}_\n\n"
        "Recorded as partial completion."
    )


def analysis_unclear() -> str:
    return (
        "🤔 I couldn't clearly see you completing the task in that video.\n"
        "Could you resend it with better lighting or a wider angle? 🎥"
    )


def rejection_no_person(task_name: str) -> str:
    return (
        f"🎥 I couldn't detect anyone in your *{task_name}* video.\n\n"
        "Please make sure your full body is visible in the frame and try again. "
        "Good lighting helps a lot! 💡"
    )


def rejection_no_movement(task_name: str) -> str:
    return (
        f"🎥 I detected you in the video, but I couldn't see any *{task_name}* movement.\n\n"
        "Tips:\n"
        "• Make sure your whole body is in frame\n"
        "• Face the camera clearly\n"
        "• Perform the full range of motion\n\n"
        "Please try again! 💪"
    )


def rejection_wrong_exercise(task_name: str, detected: str) -> str:
    detected_clean = detected.replace("_", " ") if detected != "unknown" else "something else"
    return (
        f"🎥 It looks like you were doing *{detected_clean}* instead of *{task_name}*.\n\n"
        "Please record yourself performing the correct exercise and send again. 💪"
    )


def rejection_system_error(task_name: str) -> str:
    return (
        f"⚠️ Sorry, I had trouble analyzing your *{task_name}* video.\n\n"
        "Your doctor has been notified and will review it manually. "
        "You can try sending the video again if you'd like."
    )


def analysis_exercise_result(
    task_name: str, reps: int, form_score: float, feedback: str
) -> str:
    return (
        f"✅ *{task_name}* recorded!\n"
        f"Reps counted: *{reps}*\n"
        f"Form score: *{form_score:.0f}/100*\n"
        f"_{feedback}_"
    )


def side_effect_received() -> str:
    return (
        "Thank you for letting me know. I've flagged this for your doctor to review. "
        "Please contact them directly if you feel unwell 🏥"
    )


def welcome_message(patient_name: str) -> str:
    return (
        f"👋 Hello {patient_name}! Welcome to *MedCompanion*.\n\n"
        "I'm your health companion. I'll send you reminders for your medicines and exercises.\n\n"
        "When it's time for a task, I'll message you here. "
        "Just send me a short video after completing it and I'll take care of the rest!\n\n"
        "Type /help anytime to see available commands."
    )


def unknown_message() -> str:
    return (
        "I'm not sure what you mean. You can:\n"
        "• Send a *video* after completing a task\n"
        "• Tell me about any side effects you experience\n"
        "• Type /status to see your schedule\n"
        "• Type /help for more info"
    )


# ---------------------------------------------------------------------------
# Back-exercise dual feedback templates
# ---------------------------------------------------------------------------

def back_exercise_patient_feedback(
    task_name: str,
    reps_or_holds: int,
    target: int,
    form_score: int,
    overall_score: int,
    patient_feedback: str = "",
    error_tips: list[str] | None = None,
) -> str:
    """Patient-facing Telegram message after back exercise analysis."""
    msg = f"✅ Great effort on your *{task_name}*!\n\n"
    msg += f"📊 Your score: *{overall_score}/100*\n"
    if patient_feedback:
        msg += f"💪 {patient_feedback}\n"
    if error_tips:
        msg += f"\n🔧 One thing to focus on next time: {error_tips[0]}"
    return msg


def back_exercise_doctor_alert(
    patient_name: str,
    task_name: str,
    reps_or_holds: int,
    target: int,
    form_score: int,
    overall_score: int,
    form_errors: list[str] | None = None,
) -> str:
    """Doctor-facing alert message for back exercise compliance."""
    msg = (
        f"🏋️ Back exercise completed: *{task_name}*\n"
        f"Patient: {patient_name}\n"
        f"Reps/holds: {reps_or_holds}/{target}\n"
        f"Form: {form_score}/100 | Overall: {overall_score}/100"
    )
    if form_errors:
        msg += f"\nForm issues: {', '.join(form_errors)}"
    return msg

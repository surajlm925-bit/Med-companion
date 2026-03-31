import sys
import os
from sqlalchemy import text
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(os.path.dirname(__file__), "medcompanion", ".env"))

from db.database import SessionLocal
from db.models import TaskTemplate

new_data = {
    "Pelvic Tilts": {
        "url": "https://www.youtube.com/watch?v=bpA7mnxH5Ss",
        "desc": "1. Lie flat on your back with your knees bent and feet flat on the floor.\n2. Gently flatten your lower back against the floor by tightening your abdominal muscles and slightly tilting your pelvis upward.\n3. Hold this position for 5 seconds, breathing normally.\n4. Relax and return to the starting position.\n5. Repeat for the prescribed number of reps.\n\nYouTube Reference: https://www.youtube.com/watch?v=bpA7mnxH5Ss"
    },
    "Cat-Cow Stretch": {
        "url": "https://www.youtube.com/watch?v=kqnua4rHVVA",
        "desc": "1. Start on your hands and knees in a tabletop position.\n2. Arch your back upward toward the ceiling like a cat, tucking your chin toward your chest.\n3. Slowly reverse the motion by dipping your belly down toward the floor and lifting your head upward (cow pose).\n4. Move smoothly and rhythmically between these two positions.\n5. Breathe out as you arch, breathe in as you lower your belly.\n\nYouTube Reference: https://www.youtube.com/watch?v=kqnua4rHVVA"
    },
    "Knee-to-Chest Stretch": {
        "url": "https://www.youtube.com/watch?v=4O9znxMNMeE",
        "desc": "1. Lie on your back with your legs extended or knees bent.\n2. Slowly pull one or both knees toward your chest using your hands.\n3. Wrap your arms gently around your knees or shins.\n4. Hold the stretch for 20-30 seconds, feeling the release in your lower back.\n5. Gently release your legs back to the starting position.\n\nYouTube Reference: https://www.youtube.com/watch?v=4O9znxMNMeE"
    },
    "Glute Bridges": {
        "url": "https://www.youtube.com/watch?v=OUgsJ8-Vi0E",
        "desc": "1. Lie on your back with your knees bent and feet flat on the floor, about hip-width apart.\n2. Keeping your arms flat on the floor, push through your heels and lift your hips toward the ceiling.\n3. Form a straight line from your shoulders to your knees.\n4. Squeeze your glutes tightly at the top and hold for a second.\n5. Slowly lower your hips back down to the floor.\n\nYouTube Reference: https://www.youtube.com/watch?v=OUgsJ8-Vi0E"
    },
    "Bird-Dog": {
        "url": "https://www.youtube.com/watch?v=wiFNA3sqjCA",
        "desc": "1. Begin on your hands and knees in a tabletop position.\n2. Keep your back straight, core braced, and neck in a neutral alignment.\n3. Simultaneously extend your right arm forward and your left leg backward until both are parallel to the floor.\n4. Hold for 5 seconds without letting your hips tilt or rotate.\n5. Return to the starting position and repeat on the opposite side.\n\nYouTube Reference: https://www.youtube.com/watch?v=wiFNA3sqjCA"
    },
    "Dead Bug": {
        "url": "https://www.youtube.com/watch?v=qlrGZsOaVRw",
        "desc": "1. Lie flat on your back with your arms extended toward the ceiling and knees bent at 90 degrees (tabletop position).\n2. Press your lower back firmly into the floor.\n3. Slowly lower your right arm and left leg toward the floor simultaneously.\n4. Go as low as you can WITHOUT letting your lower back lift off the floor.\n5. Return to the starting position and alternate sides.\n\nYouTube Reference: https://www.youtube.com/watch?v=qlrGZsOaVRw"
    },
    "Child's Pose": {
        "url": "https://www.youtube.com/watch?v=qKM-w4_-9c0",
        "desc": "1. Start by kneeling on the floor.\n2. Sit back on your heels and slowly lean your upper body forward, resting your chest on your thighs (or as close as comfortable).\n3. Stretch your arms straight out in front of you, resting your hands flat on the floor.\n4. Relax your neck and let your forehead rest on the mat.\n5. Hold this gentle spinal decompression stretch for 30-60 seconds, taking deep, slow breaths.\n\nYouTube Reference: https://www.youtube.com/watch?v=qKM-w4_-9c0"
    },
    "McKenzie Press-Up": {
        "url": "https://www.youtube.com/watch?v=kyEF16tBBxo",
        "desc": "1. Lie face down on the floor with your palms flat near your shoulders, as if preparing for a push-up.\n2. Keep your hips, pelvis, and legs completely relaxed on the floor.\n3. Use your arm strength to press your upper body off the floor, straightening your elbows as much as you comfortably can.\n4. Hold the extended position for 5-10 seconds.\n5. Slowly lower your upper body back down to the floor.\n\nYouTube Reference: https://www.youtube.com/watch?v=kyEF16tBBxo"
    },
    "Supine Hamstring Stretch": {
        "url": "https://www.youtube.com/watch?v=KNvJyfrSqW4",
        "desc": "1. Lie flat on your back. Keep one leg straight on the floor or slightly bent.\n2. Lift the other leg toward the ceiling.\n3. Grasp the back of your lifted thigh or calf with both hands.\n4. Gently straighten the lifted knee until you feel a comfortable stretch in the back of your thigh.\n5. Hold for 30 seconds, then slowly lower the leg. Repeat on the other side.\n\nYouTube Reference: https://www.youtube.com/watch?v=KNvJyfrSqW4"
    },
    "Side-Lying Clamshells": {
        "url": "https://www.youtube.com/watch?v=LKLo0eBRFiA",
        "desc": "1. Lie on your side with both legs bent at the knees and hips.\n2. Keep your feet stacked together.\n3. Without rolling your pelvis backward, slowly lift your top knee up as high as you comfortably can, opening your legs like a clamshell.\n4. Hold for 1-2 seconds at the top, feeling the burn in your glutes.\n5. Slowly lower the knee back down.\n\nYouTube Reference: https://www.youtube.com/watch?v=LKLo0eBRFiA"
    }
}

def run():
    with SessionLocal() as db:
        templates = db.query(TaskTemplate).all()
        count = 0
        for tpl in templates:
            if tpl.name in new_data:
                data = new_data[tpl.name]
                tpl.description = data["desc"]
                tpl.instruction_video_url = data["url"]
                count += 1
        db.commit()
        print(f"Updated {count} templates.")

if __name__ == '__main__':
    run()

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

unified = ROOT / "engine/unified_personality_engine.py"
multi = ROOT / "engine/multi_character_personality_engine.py"


def replace_once(source, old, new):

    count = source.count(old)

    if count != 1:
        raise RuntimeError(
            f"Expected one integration point, found {count}: {old}"
        )

    return source.replace(old, new, 1)


unified_source = unified.read_text(encoding="utf-8-sig")
multi_source = multi.read_text(encoding="utf-8-sig")

# Add natural gesture support.

unified_new = replace_once(
    unified_source,
    "from personality_gesture_engine import PersonalityGestureEngine",
    """from personality_gesture_engine import PersonalityGestureEngine
from natural_gesture_engine import NaturalGestureEngine"""
)

# Preserve backward compatibility.

unified_new = replace_once(
    unified_new,
    """    speaker,
    profile
):""",
    """    speaker,
    profile,
    natural_pose=False
):"""
)

# Select the appropriate gesture engine.

unified_new = replace_once(
    unified_new,
    """    proportions = measure_proportions(gesture_rig)

    gestures = PersonalityGestureEngine(
        gesture_rig,
        proportions,
        profile
    )""",
    """    if natural_pose:

        gestures = NaturalGestureEngine(
            gesture_rig,
            profile
        )

    else:

        proportions = measure_proportions(gesture_rig)

        gestures = PersonalityGestureEngine(
            gesture_rig,
            proportions,
            profile
        )"""
)

# Store animation mode metadata.

unified_new = replace_once(
    unified_new,
    '    scene["personality_animation"] = True',
    '''    scene["personality_animation"] = True
    scene["natural_pose_animation"] = bool(natural_pose)'''
)

unified_new = replace_once(
    unified_new,
    '''    statistics = {
        "frames": total,''',
    '''    statistics = {
        "natural_pose": bool(natural_pose),
        "frames": total,'''
)

# Enable natural poses in multi-character scenes.

multi_new = replace_once(
    multi_source,
    """    timeline,
    cues
):""",
    """    timeline,
    cues,
    natural_pose=False
):"""
)

multi_new = replace_once(
    multi_new,
    """            actor_id,
            profile
        )""",
    """            actor_id,
            profile,
            natural_pose=natural_pose
        )"""
)

multi_new = replace_once(
    multi_new,
    '    scene["multi_character_animation"] = True',
    '''    scene["multi_character_animation"] = True
    scene["natural_pose_animation"] = bool(natural_pose)'''
)

# Validate both modified files before writing.

ast.parse(unified_new)
ast.parse(multi_new)

# Preserve original versions.

backup = ROOT / "outputs/natural_pose/backups"
backup.mkdir(parents=True, exist_ok=True)

for path, source in (
    (unified, unified_source),
    (multi, multi_source)
):

    destination = backup / path.name

    if not destination.exists():
        destination.write_text(source, encoding="utf-8")

unified.write_text(unified_new, encoding="utf-8")
multi.write_text(multi_new, encoding="utf-8")

print("UNIFIED PERSONALITY ENGINE: UPDATED")
print("MULTI CHARACTER ENGINE: UPDATED")
print("SYNTAX VALIDATION: PASSED")
print("ORIGINAL MODE: PRESERVED")
print("NATURAL MODE: AVAILABLE")
print("BACKUPS:", backup)
print("TOONFORGE NATURAL INTEGRATION SUCCESS")

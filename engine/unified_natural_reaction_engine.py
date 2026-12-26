import math

from natural_head_nodding_engine import NaturalHeadNoddingEngine
from intelligent_reaction_timing_engine import IntelligentReactionTimingEngine
from natural_listener_body_language_engine import NaturalListenerBodyLanguageEngine
from personality_natural_reaction_engine import PersonalityNaturalReactionEngine
from emotion_reaction_profile_engine import EmotionReactionProfile


class UnifiedNaturalReactionEngine:

    @classmethod
    def evaluate(
        cls,
        personality,
        motion,
        elapsed,
        dialogue_duration,
        role="listener",
        emotion="neutral",
        strength=0.8
    ):

        if role not in ("speaker", "listener", "idle"):
            raise ValueError("Invalid reaction role")

        if not math.isfinite(strength):
            raise ValueError("Invalid reaction strength")

        strength = max(0.0, min(1.0, strength))

        personality_profile = (
            PersonalityNaturalReactionEngine.evaluate(
                personality
            )
        )

        emotional_profile = EmotionReactionProfile.evaluate(
            emotion
        )

        speed = personality_profile["speed_multiplier"]

        schedule = IntelligentReactionTimingEngine.schedule(
            motion,
            dialogue_duration,
            motion_speed=speed
        )

        delay = min(
            schedule["delay"]
            * emotional_profile["reaction_delay_multiplier"],
            dialogue_duration * 0.45
        )

        duration = min(
            schedule["duration"]
            * emotional_profile["reaction_duration_multiplier"],
            max(0.0, dialogue_duration - delay - 0.08)
        )

        scheduled = (
            schedule["scheduled"]
            and duration >= 0.35
            and role == "listener"
            and strength > 0.0
        )

        nod_count = schedule["nod_count"]

        if not scheduled:
            duration = 0.0
            nod_count = 0

        elif nod_count == 2 and duration < 0.90:
            nod_count = 1

        schedule.update({
            "scheduled": scheduled,
            "delay": delay,
            "duration": duration,
            "start": delay,
            "end": delay + duration,
            "nod_count": nod_count
        })

        timing = IntelligentReactionTimingEngine.evaluate(
            schedule,
            elapsed
        )

        head_strength = min(
            1.0,
            strength
            * personality_profile["head_multiplier"]
            * emotional_profile["head_reaction_multiplier"]
        )

        body_strength = min(
            1.0,
            strength
            * personality_profile["body_multiplier"]
            * emotional_profile["body_reaction_multiplier"]
        )

        head_rotation = (0.0, 0.0, 0.0)

        if timing["active"] and nod_count > 0:

            head = NaturalHeadNoddingEngine.evaluate(
                timing["local_time"],
                duration=duration,
                strength=head_strength,
                nod_count=nod_count,
                asymmetry=personality_profile["asymmetry"]
            )

            head_rotation = head["rotation_radians"]

        body = NaturalListenerBodyLanguageEngine.evaluate(
            motion,
            timing["progress"],
            strength=body_strength if timing["active"] else 0.0,
            role=role
        )

        return {
            "personality": personality,
            "emotion": emotional_profile["emotion"],
            "role": role,
            "motion": motion,
            "active": timing["active"],
            "timing": timing,
            "head_rotation": head_rotation,
            "torso_rotation": body["torso_rotation"],
            "shoulder_rotations": body["shoulder_rotations"],
            "head_strength": head_strength,
            "body_strength": body_strength
        }

    @classmethod
    def statistics(cls):

        return {
            "unified_natural_reactions": True,
            "personality_integration": True,
            "emotional_integration": True,
            "adaptive_reaction_timing": True,
            "natural_head_nodding": True,
            "coordinated_body_reactions": True,
            "speaker_protection": True,
            "idle_protection": True,
            "external_api_required": False
        }

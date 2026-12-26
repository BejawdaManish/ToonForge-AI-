from intelligent_gesture_variation_engine import (
    IntelligentGestureVariationEngine
)


class GestureRepetitionReductionEngine:

    def __init__(self):

        self.reset()

    def reset(self):

        self.previous_gesture = None
        self.events = {}

    def select(
        self,
        mapping,
        dialogue,
        personality,
        event_id,
        available_gestures,
        role="speaker",
        enabled=True
    ):

        settings = {
            "mapping": mapping,
            "dialogue": dialogue,
            "personality": personality,
            "event_id": event_id,
            "available_gestures": available_gestures,
            "role": role
        }

        if not enabled or role != "speaker" or event_id is None:

            return IntelligentGestureVariationEngine.select(
                **settings
            )

        if event_id in self.events:

            result = dict(mapping)
            cached = self.events[event_id]

            result["selected_gesture"] = cached["selected_gesture"]
            result["using_fallback"] = cached["using_fallback"]

            if "gesture_variation" in cached:

                result["gesture_variation"] = dict(
                    cached["gesture_variation"]
                )

            return result

        result = IntelligentGestureVariationEngine.select(
            **settings,
            previous_gesture=self.previous_gesture
        )

        self.previous_gesture = result["selected_gesture"]

        self.events[event_id] = {
            "selected_gesture": result["selected_gesture"],
            "using_fallback": result.get("using_fallback", False)
        }

        if "gesture_variation" in result:

            self.events[event_id]["gesture_variation"] = dict(
                result["gesture_variation"]
            )

        return result

    def statistics(self):

        return {
            "tracked_events": len(self.events),
            "previous_gesture": self.previous_gesture
        }

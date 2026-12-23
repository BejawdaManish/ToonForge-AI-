def build_performance_guidance():

    return {
        "emotions": {
            "neutral": "Ordinary conversation or explanation.",
            "happy": "Amusement, confidence or satisfaction.",
            "sad": "Disappointment or genuine sadness.",
            "angry": "Frustration, confrontation or irritation.",
            "surprised": "Unexpected information or sudden revelation.",
            "confused": "Uncertainty, disbelief or misunderstanding."
        },
        "actions": {
            "idle": "Minimal movement during restrained delivery.",
            "talk": "Natural conversational movement.",
            "gesture": "Emphasize important spoken information.",
            "nod": "Agreement, acknowledgement or understanding."
        },
        "cameras": {
            "wide": "Establish the scene or show both characters.",
            "close_up": "Emphasize an important emotional moment."
        },
        "narrative_guidance": {
            "hook": "Use an expressive opening appropriate to the conflict.",
            "setup": "Establish the conversation naturally.",
            "challenge": "Emphasize tension or disbelief.",
            "escalation": "Increase emotional intensity when appropriate.",
            "payoff_setup": "Build anticipation for the final reversal.",
            "punchline": "Emphasize the final joke with suitable expression."
        },
        "rules": [
            "Select emotions according to dialogue meaning.",
            "Avoid assigning sadness to ordinary questions.",
            "Avoid unnecessary anger.",
            "Use gestures only when they support the dialogue.",
            "Avoid repetitive action selection.",
            "Use wide shots to establish the scene.",
            "Use close-ups for important emotional moments.",
            "Avoid mechanical alternation of camera angles.",
            "Use only supported emotions, actions and cameras.",
            "Do not change the spoken dialogue."
        ]
    }

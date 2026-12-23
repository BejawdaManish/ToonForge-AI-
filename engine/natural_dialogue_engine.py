def build_dialogue_guidance():

    return {
        "speaking_style": [
            "Write dialogue that sounds natural when spoken aloud.",
            "Use everyday conversational vocabulary.",
            "Use natural contractions where appropriate.",
            "Avoid unnecessarily formal sentences.",
            "Keep sentences short and easy to understand.",
            "Avoid robotic explanations.",
            "Avoid repeating character names unnecessarily."
        ],
        "conversation_flow": [
            "Each reply must respond naturally to the previous line.",
            "Introduce new information with each dialogue.",
            "Avoid disconnected responses.",
            "Avoid repeating the same question.",
            "Maintain consistent character motivations.",
            "Build naturally toward the final punchline."
        ],
        "performance": [
            "Use punctuation appropriate for natural speech.",
            "Express emotions through spoken words.",
            "Avoid narration and physical stage directions.",
            "Do not include speaker labels in spoken text."
        ],
        "constraints": {
            "dialogue_count": 6,
            "minimum_words": 3,
            "maximum_words": 12,
            "maximum_total_words": 60
        }
    }

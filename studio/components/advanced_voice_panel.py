import streamlit as st

from advanced_voice_config import AdvancedVoiceConfig


FEATURE_LABELS = {
    "emotional_voice": "Emotional voice",
    "personality_voice": "Personality-driven voice",
    "natural_speech_rhythm": "Natural speech rhythm",
    "pitch_speed": "Emotional pitch and speed",
    "contextual_voice": "Context-aware dialogue",
    "audio_mastering": "Audio quality enhancement",
    "hindi_hinglish": "Hindi and Hinglish speech",
    "emotional_lipsync": "Emotional lip-sync"
}


def set_all_features(enabled):

    for feature in AdvancedVoiceConfig.FEATURES:

        st.session_state[
            f"advanced_voice_{feature}"
        ] = enabled


def render_advanced_voice_settings(language, backend):

    settings = {}

    with st.expander(
        "Advanced Voice & Animation",
        expanded=False
    ):

        left, right = st.columns(2)

        left.button(
            "Enable all",
            key="advanced_voice_enable_all",
            on_click=set_all_features,
            args=(True,)
        )

        right.button(
            "Disable all",
            key="advanced_voice_disable_all",
            on_click=set_all_features,
            args=(False,)
        )

        kokoro_unsupported = {
            "emotional_voice",
            "personality_voice",
            "pitch_speed",
            "contextual_voice"
        } if backend == "kokoro" else set()

        for feature, label in FEATURE_LABELS.items():

            key = f"advanced_voice_{feature}"

            if key not in st.session_state:
                st.session_state[key] = True

            disabled = (
                feature == "hindi_hinglish"
                and language != "hi"
            ) or (
                feature == "contextual_voice"
                and not settings.get("pitch_speed", True)
            )

            disabled = disabled or feature in kokoro_unsupported

            settings[feature] = st.checkbox(
                label,
                key=key,
                disabled=disabled
            )

        for feature in kokoro_unsupported:
            settings[feature] = False

        resolved = AdvancedVoiceConfig.resolve(
            settings,
            language
        )

        st.caption(
            f"Enabled features: "
            f"{sum(resolved.values())}/8"
        )

        if language == "en":

            st.caption(
                "Hindi and Hinglish enhancement "
                "is available for Hindi stories."
            )

        if backend == "kokoro":

            st.caption(
                "Kokoro uses natural neural speech. "
                "Piper-specific voice controls are disabled. "
                "Audio mastering and lip-sync remain available."
            )

        if backend == "indic-parler":

            st.caption(
                "Voice enhancements depend on "
                "backend support. Piper-specific "
                "processing applies when Piper is used."
            )

        if not resolved["pitch_speed"]:

            st.caption(
                "Context-aware dialogue requires "
                "pitch and speed processing."
            )

    return resolved

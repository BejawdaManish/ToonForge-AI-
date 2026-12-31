import json
import streamlit as st

from services.casting_recommendation import recommend_characters
from services.voice_recommendation import (
    recommend_voices,
    KOKORO_VOICE_IDS
)

from services.character_registry import (
    available_characters,
    suggest_character
)

from services.voice_registry import (
    available_voices,
    suggest_voice
)


def render_casting_editor(speakers, language, backend="piper", story=None):

    st.subheader("Character and Voice Casting")

    characters = available_characters()

    if not characters:
        st.error("No character assets available.")
        return None

    if not 1 <= len(speakers) <= 5:
        st.error("Production supports one to five characters.")
        return None

    if backend == "kokoro":

        if language != "en":
            st.error("Kokoro requires English.")
            return None

        voice_ids = list(KOKORO_VOICE_IDS)

    elif backend == "indic-parler":

        if language != "hi":
            st.error("Indic Parler requires Hindi.")
            return None

        voice_ids = ["Aman", "Rohit", "Rani", "Divya"]

    else:

        voice_ids = [
            voice["id"]
            for voice in available_voices(language)
        ]

    if not voice_ids:
        st.error("No compatible voices available.")
        return None

    character_map = {
        character["id"]: character
        for character in characters
    }

    character_ids = list(character_map)

    try:
        recommendations = recommend_characters(
            story or {},
            speakers,
            characters
        )

        voice_recommendations = recommend_voices(
            speakers,
            language,
            backend
        )

    except ValueError as exc:
        st.error(str(exc))
        return None

    st.caption(
        "Recommended casting is based on speaker roles, "
        "environment and available assets."
    )

    if st.button(
        "Apply Recommended Casting",
        key="apply_recommended_casting"
    ):

        for speaker in speakers:

            sid = speaker["id"]
            name = speaker["name"]

            st.session_state[
                f"cast_{sid}_{name}"
            ] = recommendations[sid]["character_id"]

            st.session_state[
                f"voice_{sid}_{name}_{language}_{backend}"
            ] = voice_recommendations[sid]["voice_model"]

    assignments = []

    columns = st.columns(2)

    for index, speaker in enumerate(speakers):

        speaker_id = speaker["id"]
        speaker_name = speaker["name"]

        recommendation = recommendations[speaker_id]

        suggested = recommendation["character_id"]

        with columns[index % 2]:

            with st.container(border=True):

                st.markdown(
                    f"### Speaker {speaker_id}: {speaker_name}"
                )

                st.caption(
                    "Recommended role: "
                    + recommendation["role"].replace("_", " ").title()
                )

                st.caption(
                    "Recommended character: "
                    + recommendation["character_name"]
                )

                selected = st.selectbox(
                    "Character",
                    character_ids,
                    index=character_ids.index(suggested),
                    format_func=lambda cid: character_map[cid]["name"],
                    key=f"cast_{speaker_id}_{speaker_name}"
                )

                character = character_map[selected]

                if character["preview_available"]:

                    st.image(
                        character["preview"],
                        width=260
                    )

                st.write(
                    "Personality:",
                    character["personality"].title()
                )

                st.caption(f"Template: {selected}")

                preferred = voice_recommendations[
                    speaker_id
                ]["voice_model"]

                st.caption(
                    f"Recommended voice: {preferred}"
                )

                voice = st.selectbox(
                    "Voice",
                    voice_ids,
                    index=(
                        voice_ids.index(preferred)
                        if preferred in voice_ids
                        else 0
                    ),
                    key=f"voice_{speaker_id}_{speaker_name}_{language}_{backend}"
                )

                assignments.append({
                    "speaker": speaker_id,
                    "speaker_name": speaker_name,
                    "character_id": selected,
                    "personality": character["personality"],
                    "voice_model": voice,
                    "voice_backend": backend
                })

    ids = [
        entry["character_id"]
        for entry in assignments
    ]

    voices = [
        entry["voice_model"]
        for entry in assignments
    ]

    if len(set(ids)) != len(ids):
        st.error("Select a different character for each speaker.")
        return None

    if len(set(voices)) != len(voices):
        st.error("Select a different voice for each speaker.")
        return None

    casting = {
        "language": language,
        "voice_backend": backend,
        "characters": assignments
    }

    st.success("Character and voice assignments validated.")

    with st.expander("Casting JSON Preview"):
        st.json(casting)

    st.download_button(
        "Download Casting JSON",
        data=json.dumps(
            casting,
            indent=4,
            ensure_ascii=False
        ),
        file_name="casting.json",
        mime="application/json"
    )

    return casting

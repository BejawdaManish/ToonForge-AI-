import json
import streamlit as st
from components.subtitle_editor import render_subtitle_editor
from components.environment_selector import render_environment_selector

from services.story_editor import (
    build_story,
    EMOTIONS,
    ACTIONS,
    CAMERAS
)


def render_story_editor(title, raw_story, language="en"):

    st.subheader("Structured Story Editor")

    environment = render_environment_selector()

    if not title.strip() or not raw_story.strip():
        st.info("Enter a title and dialogue to begin.")
        return

    try:
        story, speakers = build_story(
            title,
            environment,
            raw_story
        )

    except ValueError as error:
        st.error(str(error))
        return

    st.success("Story parsed successfully")

    c1, c2, c3 = st.columns(3)

    c1.metric("Speakers", len(speakers))
    c2.metric("Dialogues", len(story["dialogue"]))
    c3.metric(
        "Total Words",
        sum(
            len(line["text"].split())
            for line in story["dialogue"]
        )
    )

    st.subheader("Detected Speakers")

    for speaker in speakers:
        st.write(
            f'{speaker["id"]} - {speaker["name"]}'
        )

    speaker_names = {
        speaker["id"]: speaker["name"]
        for speaker in speakers
    }

    st.subheader("Dialogue Configuration")

    edited_dialogues = []

    for index, line in enumerate(story["dialogue"]):

        with st.expander(
            f'Line {index + 1} - '
            f'{speaker_names[line["speaker"]]}',
            expanded=True
        ):

            text = st.text_area(
                "Dialogue",
                value=line["text"],
                key=f"dialogue_text_{index}_{line['text']}"
            )

            c1, c2, c3 = st.columns(3)

            with c1:
                emotion = st.selectbox(
                    "Emotion",
                    EMOTIONS,
                    key=f"emotion_{index}"
                )

            with c2:
                action = st.selectbox(
                    "Action",
                    ACTIONS,
                    key=f"action_{index}"
                )

            with c3:
                camera = st.selectbox(
                    "Camera",
                    CAMERAS,
                    key=f"camera_{index}"
                )

            edited_dialogues.append({
                "speaker": line["speaker"],
                "text": text.strip(),
                "emotion": emotion,
                "action": action,
                "camera": camera
            })

    story["dialogue"] = edited_dialogues

    errors = []

    for index, line in enumerate(edited_dialogues, 1):

        if not line["text"]:
            errors.append(f"Line {index}: Empty dialogue")

        elif len(line["text"].split()) > 30:
            errors.append(
                f"Line {index}: Exceeds 30 words"
            )

    if errors:

        for error in errors:
            st.error(error)

        return

    st.divider()

    if not render_subtitle_editor(story, language):
        return None

    st.divider()

    st.subheader("Story JSON Preview")

    with st.expander("View Production Story JSON"):
        st.json(story)

    st.download_button(
        "Download Story JSON",
        data=json.dumps(
            story,
            indent=4,
            ensure_ascii=False
        ),
        file_name="story.json",
        mime="application/json",
        type="primary"
    )

    st.session_state["studio_story"] = story
    st.session_state["studio_speakers"] = speakers

    return story

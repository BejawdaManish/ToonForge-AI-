import sys
import hashlib
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
ENGINE = str(ROOT / "engine")

if ENGINE not in sys.path:
    sys.path.insert(0, ENGINE)

from protected_hinglish_engine import generate_protected_hinglish
from subtitle_text_engine import (
    resolve_subtitle_text,
    format_subtitle
)


def render_subtitle_editor(story, language):

    st.subheader("Subtitle Configuration")

    if language == "en":

        st.info("English subtitles enabled.")

        for line in story["dialogue"]:
            line.pop("subtitle_text", None)

        return True

    mode = st.selectbox(
        "Subtitle Mode",
        ["Hinglish", "Hindi"],
        key="studio_subtitle_mode"
    )

    if mode == "Hindi":

        for line in story["dialogue"]:
            line.pop("subtitle_text", None)

        st.info("Original Hindi subtitles enabled.")

        return True

    st.caption(
        "Hindi voiceover with English-letter subtitles."
    )

    use_ai = st.checkbox(
        "Enable validated AI refinement",
        value=False,
        key="subtitle_use_ai"
    )

    model = "qwen2.5:7b"

    if use_ai:
        model = st.text_input(
            "Subtitle AI Model",
            value=model,
            key="subtitle_ai_model"
        )

    st.caption(
        "Protected Hinglish transliteration with "
        "word validation and deterministic fallback."
    )

    keys = []

    for index, line in enumerate(story["dialogue"]):

        identity = hashlib.sha256(
            line["text"].encode("utf-8")
        ).hexdigest()[:16]

        keys.append(
            f"hinglish_{index}_{identity}"
        )

    if st.button(
        "Generate Hinglish Subtitles",
        key="generate_hinglish_subtitles"
    ):

        progress = st.progress(0)
        total = len(story["dialogue"])

        for index, line in enumerate(story["dialogue"]):

            try:

                with st.spinner(
                    f"Converting dialogue {index + 1}/{total}"
                ):

                    result = generate_protected_hinglish(
                        line["text"],
                        model=model,
                        use_ai=use_ai
                    )

                    converted = resolve_subtitle_text(
                        {
                            **line,
                            "subtitle_text": result["text"]
                        },
                        "hi"
                    )

                    format_subtitle(converted)

                st.session_state[keys[index]] = converted

                if result["review_required"]:
                    st.warning(
                        f"Line {index + 1}: Manual review recommended."
                    )

                if result["backend"] == "deterministic_fallback":
                    st.info(
                        f"Line {index + 1}: Offline fallback used."
                    )

            except Exception as error:

                st.error(
                    f"Line {index + 1}: {error}"
                )

            progress.progress((index + 1) / total)

    valid = True

    for index, line in enumerate(story["dialogue"]):

        st.caption(
            f'Line {index + 1}: {line["text"]}'
        )

        display = st.text_area(
            f"Hinglish Subtitle {index + 1}",
            key=keys[index],
            height=80
        )

        if not display.strip():

            valid = False
            continue

        try:

            candidate = {
                **line,
                "subtitle_text": display
            }

            resolved = resolve_subtitle_text(
                candidate, language
            )

            preview = format_subtitle(resolved)

            line["subtitle_text"] = resolved

            st.code(preview, language=None)

        except ValueError as error:

            st.error(str(error))
            valid = False

    if valid:

        st.success(
            "All subtitles passed format validation."
        )

        return st.checkbox(
            "I have verified all subtitle text",
            key="subtitle_review_" + hashlib.sha256(
                repr(story["dialogue"]).encode("utf-8")
            ).hexdigest()[:16]
        )

    st.warning(
        "Generate or manually complete every subtitle."
    )

    return False

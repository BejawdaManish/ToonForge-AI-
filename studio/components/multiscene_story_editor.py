
import sys
import json
import hashlib
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]

if str(ROOT / "engine") not in sys.path:
    sys.path.insert(0, str(ROOT / "engine"))

from multiscene_story_structure import validate_multiscene_story
from multiscene_story_generator import generate_multiscene_story
from manual_multiscene_story_engine import build_manual_multiscene_story
from production_config import ENVIRONMENTS


EMOTIONS = [
    "neutral", "happy", "sad",
    "angry", "surprised", "confused"
]

ACTIONS = ["talk", "gesture", "nod", "idle"]

CAMERAS = [
    "auto",
    "wide",
    "medium",
    "close_up",
    "reaction",
    "ots",
    "side",
    "rear"
]


def render_multiscene_story_editor(
    title,
    prompt,
    language,
    model,
    mode
):

    st.subheader("Multi-Scene Story Editor")

    generated = None

    if mode == "AI Generated Story":

        if language != "en":
            st.info("Use Manual Story for Hindi production.")
            return None

        signature = (prompt.strip(), language, model)

        if st.session_state.get("ms_ai_signature") != signature:
            st.session_state.pop("ms_ai_story", None)
            st.session_state["ms_ai_signature"] = signature

        if st.button(
            "Generate Multi-Scene AI Story",
            disabled=not prompt.strip(),
            key="ms_generate_ai"
        ):

            st.session_state.pop("ms_ai_story", None)

            try:
                with st.spinner("Generating cinematic story..."):

                    generated, report = generate_multiscene_story(
                        prompt.strip(),
                        model=model
                    )

                    validate_multiscene_story(generated)

                    st.session_state["ms_ai_story"] = generated

            except Exception as error:
                st.error(str(error))

        generated = st.session_state.get("ms_ai_story")

        if generated is None:
            return None

    prefix = "ms_manual_" + language

    if generated:

        prefix = "ms_" + hashlib.sha256(
            json.dumps(
                generated,
                sort_keys=True,
                ensure_ascii=False
            ).encode("utf-8")
        ).hexdigest()[:12]

    story_title = st.text_input(
        "Story Title",
        value=generated["title"] if generated else title,
        key=prefix + "_title"
    )

    characters = []

    generated_roles = {
        item["id"]: item["role"]
        for item in generated["characters"]
    } if generated else {}

    character_count = st.number_input(
        "Number of Characters",
        min_value=1,
        max_value=5,
        value=len(generated_roles) if generated else 2,
        step=1,
        key=prefix + "_character_count"
    )

    actor_ids = list(generated_roles) if generated else []

    for actor in ("A", "B", "C", "D", "E"):
        if actor not in actor_ids:
            actor_ids.append(actor)

    actor_ids = actor_ids[:int(character_count)]

    default_roles = [
        "Student", "Teacher", "Friend",
        "Doctor", "Traveller"
    ]

    columns = st.columns(2)

    for index, speaker in enumerate(actor_ids):

        default_role = generated_roles.get(
            speaker, default_roles[index]
        )

        with columns[index % 2]:

            role = st.text_input(
                f"Character {speaker} Role",
                value=default_role,
                key=f"{prefix}_role_{speaker}"
            )

        characters.append({
            "id": speaker,
            "role": role.strip()
        })

    scene_count = st.number_input(
        "Number of Scenes",
        min_value=1,
        max_value=8,
        value=len(generated["scenes"]) if generated else 3,
        step=1,
        key=prefix + "_scene_count"
    )

    scenes = []

    environments = list(ENVIRONMENTS)

    for index in range(int(scene_count)):

        original = (
            generated["scenes"][index]
            if generated and index < len(generated["scenes"])
            else {}
        )

        key = f"{prefix}_scene_{index}"

        with st.expander(
            f"Scene {index + 1}",
            expanded=True
        ):

            default_environment = original.get(
                "environment",
                ["bedroom", "street", "classroom"][min(index, 2)]
            )

            environment = st.selectbox(
                "Environment",
                environments,
                index=environments.index(default_environment),
                key=key + "_environment"
            )

            description = st.text_area(
                "Scene Description",
                value=original.get("description", ""),
                key=key + "_description"
            )

            actors = st.multiselect(
                "Characters Present",
                actor_ids,
                default=[
                    actor for actor in original.get(
                        "characters", actor_ids
                    )
                    if actor in actor_ids
                ],
                key=key + "_actors"
            )

            original_dialogue = original.get("dialogue", [])

            count = st.number_input(
                "Number of Dialogues",
                min_value=0,
                max_value=8,
                value=len(original_dialogue),
                step=1,
                key=key + "_count"
            )

            dialogue = []

            for line_index in range(int(count)):

                line = (
                    original_dialogue[line_index]
                    if line_index < len(original_dialogue)
                    else {}
                )

                line_key = f"{key}_line_{line_index}"

                if not actors:
                    st.warning("Select characters before adding dialogue.")
                    break

                default_speaker = line.get("speaker", actors[0])

                speaker = st.selectbox(
                    f"Dialogue {line_index + 1} Speaker",
                    actors,
                    index=actors.index(default_speaker)
                    if default_speaker in actors else 0,
                    key=line_key + "_speaker"
                )

                text = st.text_area(
                    "Dialogue Text",
                    value=line.get("text", ""),
                    key=line_key + "_text"
                )

                c1, c2, c3 = st.columns(3)

                with c1:
                    emotion = st.selectbox(
                        "Emotion",
                        EMOTIONS,
                        index=EMOTIONS.index(
                            line.get("emotion", "neutral")
                        ),
                        key=line_key + "_emotion"
                    )

                with c2:
                    action = st.selectbox(
                        "Action",
                        ACTIONS,
                        index=ACTIONS.index(
                            line.get("action", "talk")
                        ),
                        key=line_key + "_action"
                    )

                with c3:
                    camera = st.selectbox(
                        "Camera",
                        CAMERAS,
                        index=CAMERAS.index(
                            line.get("camera", "close_up")
                        ),
                        key=line_key + "_camera"
                    )

                edited = {
                    "speaker": speaker,
                    "text": text.strip(),
                    "emotion": emotion,
                    "action": action,
                    "camera": camera
                }

                if language == "hi":

                    subtitle = st.text_input(
                        "Hinglish Subtitle (Optional)",
                        value=line.get("subtitle_text", ""),
                        key=line_key + "_subtitle"
                    )

                    if subtitle.strip():
                        edited["subtitle_text"] = subtitle.strip()

                dialogue.append(edited)

            scene = {
                "id": original.get(
                    "id",
                    f"scene_{index + 1:03d}"
                ),
                "environment": environment,
                "description": description.strip(),
                "characters": actors,
                "dialogue": dialogue
            }

            if not dialogue:

                st.caption("Silent cinematic scene")

                scene["silent_frames"] = st.number_input(
                    "Silent Scene Duration (Frames)",
                    min_value=30,
                    max_value=300,
                    value=original.get("silent_frames", 90),
                    step=15,
                    key=key + "_silent_frames"
                )

            if index > 0:

                transitions = ["cut", "dissolve", "fade", "wipe"]

                transition = st.selectbox(
                    "Incoming Transition",
                    transitions,
                    index=transitions.index(
                        original.get("transition", "cut")
                    ),
                    key=key + "_transition"
                )

                scene["transition"] = transition

                if transition != "cut":

                    scene["transition_frames"] = st.slider(
                        "Transition Duration (Frames)",
                        3, 15, 6,
                        key=key + "_transition_frames"
                    )

            scenes.append(scene)

    try:

        story, report = build_manual_multiscene_story(
            story_title,
            characters,
            scenes,
            language=language
        )

        report = validate_multiscene_story(story)

    except (ValueError, KeyError, TypeError) as error:

        st.warning(str(error))
        return None

    st.success("Multi-scene story validated.")

    c1, c2, c3 = st.columns(3)

    c1.metric("Scenes", len(story["scenes"]))
    c2.metric("Characters", len(characters))
    c3.metric(
        "Dialogues",
        sum(len(scene["dialogue"]) for scene in scenes)
    )

    with st.expander("Multi-Scene Story JSON"):
        st.json(story)

    st.download_button(
        "Download Multi-Scene Story",
        data=json.dumps(
            story,
            indent=4,
            ensure_ascii=False
        ),
        file_name="multiscene_story.json",
        mime="application/json",
        key="ms_download_story"
    )

    return story

import json
import sys
import re

from pathlib import Path
from uuid import uuid4

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]

if str(ROOT / "engine") not in sys.path:
    sys.path.insert(0, str(ROOT / "engine"))

from speech_verification_engine import SpeechVerificationEngine

from dialogue_regeneration_manager import (
    DialogueRegenerationManager,
    approve_candidate,
    sha256
)

from speech_repair_integration_engine import (
    reconstruct_approved_dialogue
)

from production_config import ProductionConfig


def render_speech_repair_panel(episode_id, language):

    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", episode_id):
        st.error("Invalid episode ID.")
        return

    episode = ROOT / "outputs" / "episodes" / episode_id

    with st.expander("Speech Quality & Repair"):

        story_path = episode / "story.json"
        manifest_path = episode / "audio" / "audio_manifest.json"

        if not story_path.is_file() or not manifest_path.is_file():
            st.info("Episode audio is not available.")
            return

        story = json.loads(
            story_path.read_text(encoding="utf-8-sig")
        )

        manifest = json.loads(
            manifest_path.read_text(encoding="utf-8-sig")
        )

        dialogues = story["dialogue"]

        prefix = f"speech_repair_{episode_id}"

        report_key = prefix + "_verification"
        workspace_key = prefix + "_workspace"

        st.caption(
            "Verify spoken dialogue and repair individual lines "
            "without modifying the original episode."
        )

        if st.button(
            "Verify Speech",
            key=prefix + "_verify"
        ):

            try:

                with st.spinner("Verifying spoken dialogues..."):

                    verifier = SpeechVerificationEngine(
                        cpu_threads=4
                    )

                    results = []

                    for index, line in enumerate(dialogues):

                        audio = episode / "audio" / f"line_{index}.wav"

                        digest = sha256(audio)

                        result = verifier.verify_dialogue(
                            audio,
                            line["text"],
                            language=language
                        )

                        if sha256(audio) != digest:
                            raise RuntimeError("Source audio changed")

                        result["index"] = index
                        result["speaker"] = line["speaker"]
                        result["audio_sha256"] = digest

                        results.append(result)

                    st.session_state[report_key] = results

            except Exception as error:
                st.error(str(error))

        results = st.session_state.get(report_key)

        if results:

            exact = sum(
                item["status"] == "EXACT_MATCH"
                for item in results
            )

            c1, c2, c3 = st.columns(3)

            c1.metric("Dialogues", len(results))
            c2.metric("Exact Match", exact)
            c3.metric("Needs Review", len(results) - exact)

            st.dataframe([
                {
                    "Line": item["index"] + 1,
                    "Speaker": item["speaker"],
                    "Expected": item["expected"],
                    "Recognized": item["transcribed"],
                    "Status": item["status"],
                    "WER (%)": item["metrics"]["wer_percent"]
                }
                for item in results
            ], hide_index=True)

        selected = st.selectbox(
            "Select Dialogue",
            options=list(range(len(dialogues))),
            format_func=lambda i: (
                f'{i + 1}. {dialogues[i]["speaker"]}: '
                f'{dialogues[i]["text"]}'
            ),
            key=prefix + "_line"
        )

        st.write("Original audio")

        original = episode / "audio" / f"line_{selected}.wav"

        if original.is_file():
            st.audio(str(original))

        repair_supported = (
            language == "hi"
            and manifest["voice_backend"] == "indic-parler"
        )

        if not repair_supported:
            st.info(
                "Dialogue regeneration currently supports "
                "Hindi Indic Parler voices only."
            )
            return

        if st.button(
            "Regenerate Selected Dialogue",
            key=prefix + "_regenerate"
        ):

            try:

                workspace = (
                    ROOT / "outputs" / "studio_speech_repairs"
                    / f"{episode_id}_{selected}_{uuid4().hex[:12]}"
                )

                config = ProductionConfig(
                    episode_id=episode_id,
                    language="hi",
                    voice_backend="indic-parler"
                )

                with st.spinner("Generating alternative dialogue..."):

                    manager = DialogueRegenerationManager(
                        config.parler_python
                    )

                    manager.generate_candidates(
                        episode=episode,
                        workspace=workspace,
                        line_index=selected,
                        max_candidates=3
                    )

                st.session_state[workspace_key] = str(workspace)

            except Exception as error:
                st.error(str(error))

        workspace_value = st.session_state.get(workspace_key)

        if not workspace_value:
            return

        workspace = Path(workspace_value)

        report_path = workspace / "regeneration_report.json"

        if not report_path.is_file():
            return

        report = json.loads(
            report_path.read_text(encoding="utf-8-sig")
        )

        if report["dialogue_index"] != selected:
            st.info("Select the regenerated dialogue to review it.")
            return

        st.write("Regeneration status:", report["status"])

        candidates = [
            item for item in report["candidates"]
            if item["status"] in (
                "EXACT_MATCH",
                "REVIEW_REQUIRED"
            )
        ]

        if not candidates:
            st.warning("No usable candidate was generated.")
            return

        candidate = st.selectbox(
            "Review Candidate",
            options=[item["candidate"] for item in candidates],
            key=prefix + "_candidate_" + workspace.name
        )

        record = next(
            item for item in candidates
            if item["candidate"] == candidate
        )

        st.audio(record["audio"])

        st.write("Expected:", report["expected"])
        st.write(
            "Recognized:",
            record["verification"]["transcribed"]
        )

        st.write("Status:", record["status"])

        approval_path = workspace / "approved_candidate.json"

        if not approval_path.exists():

            confirmed = st.checkbox(
                "I listened to this candidate and approve it.",
                key=prefix + "_approve_" + workspace.name + candidate
            )

            if st.button(
                "Approve Candidate",
                disabled=not confirmed,
                key=prefix + "_approve_button"
            ):

                try:

                    approve_candidate(
                        workspace,
                        candidate,
                        manual_confirmation=True
                    )

                    st.rerun()

                except Exception as error:
                    st.error(str(error))

        if approval_path.exists():

            approval = json.loads(
                approval_path.read_text(encoding="utf-8-sig")
            )

            st.success(
                "Approved candidate: " + approval["candidate"]
            )

            reconstruction = workspace / "reconstruction"

            if not reconstruction.exists():

                if st.button(
                    "Reconstruct Repaired Audio",
                    key=prefix + "_reconstruct"
                ):

                    try:

                        with st.spinner("Reconstructing audio..."):

                            reconstruct_approved_dialogue(
                                episode,
                                workspace
                            )

                        st.rerun()

                    except Exception as error:
                        st.error(str(error))


            review_audio = workspace / "processed_review.wav"
            review_report = workspace / "processed_review.json"

            if (
                not reconstruction.exists()
                and review_audio.is_file()
                and review_report.is_file()
            ):

                review = json.loads(
                    review_report.read_text(encoding="utf-8-sig")
                )

                digest = review["audio_sha256"]

                if sha256(review_audio) != digest:
                    st.error("Processed review audio changed.")
                    return

                st.warning(
                    "Whisper requires additional review. "
                    "Listen to the processed audio below."
                )

                st.audio(str(review_audio))

                st.write(
                    "Recognized:",
                    review["verification"]["transcribed"]
                )

                confirmed_processed = st.checkbox(
                    "I listened to the processed audio and confirm "
                    "that the dialogue is correct.",
                    key=prefix + "_processed_" + workspace.name + digest
                )

                if st.button(
                    "Approve Processed Audio & Reconstruct",
                    disabled=not confirmed_processed,
                    key=prefix + "_processed_reconstruct"
                ):

                    try:

                        with st.spinner("Reconstructing approved audio..."):

                            reconstruct_approved_dialogue(
                                episode,
                                workspace,
                                approved_processed_sha256=digest
                            )

                        st.rerun()

                    except Exception as error:
                        st.error(str(error))

            if reconstruction.exists():

                st.success("Repaired audio workspace created.")
                st.code(str(reconstruction))

                st.info(
                    "Original episode preserved. "
                    "Audio mixing and video regeneration "
                    "are still required."
                )

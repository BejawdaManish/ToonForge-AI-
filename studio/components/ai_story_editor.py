import sys
import tempfile
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass

import streamlit as st
from studio.components.story_quality_report import render_story_quality_report

ROOT = Path(__file__).resolve().parents[2]

if str(ROOT / "engine") not in sys.path:
    sys.path.insert(0, str(ROOT / "engine"))

from production_story_engine import SCHEMA, validate_story
from production_story_quality_engine import generate_quality_story
from story_candidate_recovery_engine import load_recovery_candidate


@dataclass
class DraftConfig:
    root: Path
    model: str
    language: str = "en"
    episode_id: str = "draft"

    @property
    def reports(self):
        return self.root / "reports"

    def prepare(self):
        self.reports.mkdir(parents=True, exist_ok=True)
        return self



def render_ai_story_generator(prompt, language, model):

    if language != "en":
        st.info(
            "AI story generation currently supports English. "
            "Use Manual Story for Hindi production."
        )
        return None

    signature = (prompt.strip(), language, model)

    def clear_generation():
        for key in (
            "ai_generated_story",
            "ai_story_quality_report",
            "ai_recovery_candidate",
            "ai_generation_error",
            "ai_manual_recovery",
            "accept_manual_recovery"
        ):
            st.session_state.pop(key, None)

    if st.session_state.get("ai_story_signature") != signature:
        clear_generation()
        st.session_state["ai_story_signature"] = signature

    if st.button(
        "Generate AI Story",
        disabled=not prompt.strip(),
        key="generate_ai_story"
    ):

        clear_generation()
        config = None

        try:
            with st.spinner("Generating and validating story..."):

                diagnostic_root = (
                    ROOT / "outputs" / "studio_diagnostics"
                )

                diagnostic_root.mkdir(
                    parents=True,
                    exist_ok=True
                )

                folder = tempfile.mkdtemp(
                    prefix=datetime.now().strftime(
                        "story_%Y%m%d_%H%M%S_"
                    ),
                    dir=str(diagnostic_root)
                )

                print("STORY DIAGNOSTICS:", folder)

                config = DraftConfig(
                    root=Path(folder),
                    model=model
                )

                story, report = generate_quality_story(
                    prompt=prompt.strip(),
                    config=config,
                    schema=SCHEMA,
                    validator=validate_story
                )

                validate_story(story, language)

                st.session_state["ai_generated_story"] = story
                st.session_state["ai_story_quality_report"] = report

        except Exception as error:

            st.session_state["ai_generation_error"] = str(error)

            if config is not None:

                try:
                    candidate = load_recovery_candidate(
                        config.reports,
                        validate_story,
                        language
                    )

                    if candidate:
                        st.session_state[
                            "ai_recovery_candidate"
                        ] = candidate

                except Exception as recovery_error:
                    st.session_state["ai_generation_error"] += (
                        f" | Recovery failed: {recovery_error}"
                    )

    candidate = st.session_state.get("ai_recovery_candidate")
    error = st.session_state.get("ai_generation_error")

    if candidate:

        st.warning(
            "Automatic quality approval failed. "
            "A structurally valid candidate is available "
            "for manual review."
        )

        render_story_quality_report(candidate["report"])

        st.caption(
            "Loading this candidate does not grant AI quality approval."
        )

        if st.button(
            "Load Candidate for Manual Editing",
            key="load_ai_recovery_candidate"
        ):

            st.session_state["ai_generated_story"] = candidate["story"]

            st.session_state["ai_story_quality_report"] = (
                candidate["report"]
            )

            st.session_state["ai_manual_recovery"] = True

            st.session_state.pop("ai_recovery_candidate", None)
            st.session_state.pop("ai_generation_error", None)

            st.rerun()

        return None

    if error:
        st.error(error)

    report = st.session_state.get("ai_story_quality_report")
    story = st.session_state.get("ai_generated_story")

    if report and story:
        render_story_quality_report(report)

    if st.session_state.get("ai_manual_recovery"):

        st.warning(
            "Manual recovery mode: this story has not passed "
            "automatic AI quality validation."
        )

        confirmed = st.checkbox(
            "I accept this candidate for manual editing and production",
            key="accept_manual_recovery"
        )

        if not confirmed:
            return None

    return story

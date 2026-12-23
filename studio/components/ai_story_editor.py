import sys
import tempfile
from pathlib import Path
from dataclasses import dataclass

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]

if str(ROOT / "engine") not in sys.path:
    sys.path.insert(0, str(ROOT / "engine"))

from production_story_engine import SCHEMA, validate_story
from production_story_quality_engine import generate_quality_story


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

    if st.session_state.get("ai_story_signature") != signature:
        st.session_state.pop("ai_generated_story", None)

    if st.button(
        "Generate AI Story",
        disabled=not prompt.strip(),
        key="generate_ai_story"
    ):

        st.session_state.pop("ai_generated_story", None)

        try:
            with st.spinner("Generating and validating story..."):

                with tempfile.TemporaryDirectory(
                    prefix="toonforge_story_"
                ) as folder:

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
                st.session_state["ai_story_signature"] = signature

        except Exception as error:
            st.error(str(error))
            return None

    return st.session_state.get("ai_generated_story")

import os

# ToonForge V8 production visual defaults.
os.environ.update({
    "TOONFORGE_PERSPECTIVE_CAMERA": "1",
    "TOONFORGE_DETAILED_ENVIRONMENT": "1",
    "TOONFORGE_INTELLIGENT_ENVIRONMENT": "1",
    "TOONFORGE_INTELLIGENT_PLACEMENT": "1",
    "TOONFORGE_ADVANCED_MATERIALS": "1",
    "TOONFORGE_PROCEDURAL_TEXTURES": "1",
    "TOONFORGE_CINEMATIC_LIGHTING": "1",
    "TOONFORGE_LIGHTING_MOOD": "neutral",
    "TOONFORGE_LIGHTING_SEPARATION": "strong",
    "TOONFORGE_LIGHTING_GPU_PROFILE": "balanced",
    "TOONFORGE_OUTLINE_MODE": "smooth",
    "TOONFORGE_NVENC": "1"
})

from pathlib import Path
import streamlit as st
from components.dialogue_editor import render_story_editor
from components.multiscene_story_editor import render_multiscene_story_editor
from components.multiscene_production_panel import render_multiscene_production_panel
from components.ai_story_editor import render_ai_story_generator
from components.casting_editor import render_casting_editor
from components.production_panel import render_production_panel
from components.advanced_voice_panel import render_advanced_voice_settings

ROOT = Path(__file__).resolve().parent.parent

st.set_page_config(
    page_title="ToonForge AI Studio",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
.stApp {
    background-color: #0e1117;
    color: #ffffff;
}
[data-testid="stSidebar"] {
    background-color: #161b22;
}
.stButton > button {
    width: 100%;
    border-radius: 8px;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.title("🎬 ToonForge AI")
    st.caption("STUDIO V2.0")
    st.divider()

    page = st.radio(
        "Navigation",
        [
            "Dashboard",
            "Create Video",
            "My Projects",
            "Characters",
            "Settings"
        ]
    )

    st.divider()
    st.success("Local Studio Online")
    st.caption("Free • Local • AI Powered")

if page == "Dashboard":

    st.title("ToonForge AI Studio")
    st.caption("Your local AI animation production workspace")

    episodes_dir = ROOT / "outputs" / "episodes"

    episodes = (
        [p for p in episodes_dir.iterdir() if p.is_dir()]
        if episodes_dir.exists()
        else []
    )

    completed = [
        p for p in episodes
        if (p / "final.mp4").exists()
    ]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Studio Version", "2.0")
    c2.metric("Projects", len(episodes))
    c3.metric("Completed Videos", len(completed))
    c4.metric("Production Mode", "Local")

    st.divider()

    st.subheader("Production Workflow")

    cols = st.columns(5)

    for col, label in zip(
        cols,
        ["Story", "Audio", "Animation", "Rendering", "Video"]
    ):
        with col:
            st.info(label)

    st.subheader("Getting Started")

    st.write(
        "Open Create Video from the sidebar "
        "to configure your next animated episode."
    )

elif page == "Create Video":

    st.title("🎬 Create New Video")

    production_type = st.radio(
        "Production Type",
        ["Single Scene", "Multi-Scene"],
        horizontal=True,
        key="studio_production_type"
    )

    if production_type == "Multi-Scene":
        st.info(
            "Multi-scene cinematic storytelling mode."
        )

    mode = st.radio(
        "Story Mode",
        ["Manual Story", "AI Generated Story"],
        horizontal=True
    )

    c1, c2 = st.columns(2)

    with c1:
        episode = st.text_input("Episode ID", "005")
        title = st.text_input("Episode Title")

    with c2:
        language = st.selectbox(
            "Language",
            ["English", "Hindi"]
        )

        voice = st.selectbox(
            "Voice Backend",
            (
                ["Kokoro", "Piper"]
                if language == "English"
                else ["Piper", "Indic Parler"]
            )
        )

    st.divider()

    advanced_voice = None

    if production_type == "Single Scene":
        advanced_voice = render_advanced_voice_settings(
            language={"English": "en", "Hindi": "hi"}[language],
            backend={
                "Piper": "piper",
                "Kokoro": "kokoro",
                "Indic Parler": "indic-parler"
            }[voice]
        )

    else:
        st.caption(
            "Multi-scene production uses automatic "
            "emotion and personality voice settings."
        )

    st.divider()

    if (
        production_type == "Multi-Scene"
        and mode == "Manual Story"
    ):
        story = ""

    elif mode == "Manual Story":
        story = st.text_area(
            "Write your story and dialogues",
            height=300,
            placeholder=(
                "Teacher: Why are you late?\n"
                "Student: Sir, I missed the bus!"
            )
        )
    else:
        story = st.text_area(
            "Enter your story prompt",
            height=200,
            placeholder="Create a funny classroom story..."
        )

    model = st.text_input("AI Model", "qwen2.5:7b")

    if production_type == "Multi-Scene":

        generated_story = None

        for key in (
            "studio_story",
            "studio_speakers",
            "studio_casting"
        ):
            st.session_state.pop(key, None)

        language_code = {
            "English": "en",
            "Hindi": "hi"
        }[language]

        backend_code = {
            "Piper": "piper",
            "Kokoro": "kokoro",
            "Indic Parler": "indic-parler"
        }[voice]

        structured_story = render_multiscene_story_editor(
            title=title,
            prompt=story,
            language=language_code,
            model=model,
            mode=mode
        )

        if structured_story:

            speakers = [
                {
                    "id": character["id"],
                    "name": character["role"]
                }
                for character in structured_story["characters"]
            ]

            st.session_state["studio_story"] = structured_story
            st.session_state["studio_speakers"] = speakers

            casting_context = {
                "environment": structured_story["scenes"][0]["environment"]
            }

            st.divider()

            casting = render_casting_editor(
                speakers,
                language_code,
                backend_code,
                story=casting_context
            )

            if casting:
                st.session_state["studio_casting"] = casting

    else:

        generated_story = None

        if mode == "AI Generated Story":

            generated_story = render_ai_story_generator(
                story,
                {"English": "en", "Hindi": "hi"}[language],
                model
            )

        st.session_state.pop("studio_story", None)
        st.session_state.pop("studio_speakers", None)
        st.session_state.pop("studio_casting", None)

        if mode == "Manual Story" or generated_story is not None:

            structured_story = render_story_editor(
                title,
                story,
                language={"English": "en", "Hindi": "hi"}[language],
                generated_story=generated_story
            )

            speakers = st.session_state.get("studio_speakers")

            if structured_story and speakers:

                st.divider()

                language_code = {
                    "English": "en",
                    "Hindi": "hi"
                }[language]

                backend_code = {
                    "Piper": "piper",
                    "Kokoro": "kokoro",
                    "Indic Parler": "indic-parler"
                }[voice]

                casting = render_casting_editor(
                    speakers,
                    language_code,
                    backend_code,
                    story=structured_story
                )

                if casting:
                    st.session_state["studio_casting"] = casting

        st.divider()
    st.subheader("Video Settings")

    c1, c2, c3 = st.columns(3)

    with c1:
        orientation = st.selectbox(
            "Orientation",
            ["Vertical (9:16)"]
        )

    with c2:
        threads = st.slider("CPU Threads", 1, 12, 8)

    with c3:
        st.caption("Frame Rate")
        st.write("30 FPS")

    st.divider()
    st.subheader("Visual Style")

    st.success("V8 Cinematic Cartoon")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.caption("Character Rendering")
        st.write("Cel-shaded cartoon")

    with c2:
        st.caption("Camera System")
        st.write("Cinematic perspective")

    with c3:
        st.caption("Outline Style")
        st.write(
            "Smooth 3D"
        )

    with st.expander("Rendering Configuration"):

        st.write("Resolution: 720 x 1280")
        st.write("Frame rate: 30 FPS")
        st.write("Lighting: Cinematic")
        st.write("Environment: Detailed")
        st.write("Rendering profile: Balanced")
        st.write("Encoding: NVIDIA NVENC with CPU fallback")

        if production_type == "Multi-Scene":

            st.write("Outline rendering: Fast")
            st.write("Scene encoding: NVIDIA NVENC with CPU fallback")
            st.write("Final assembly: H.264 CPU encoding")

            st.caption(
                "Smooth 3D rendering without forced outlines."
            )

        else:

            st.caption(
                "Visual quality is prioritized over rendering speed."
            )

    st.divider()

    if production_type == "Multi-Scene":

        subtitle_style = "viral"

        st.subheader("Subtitles")
        st.write("Automatic cinematic subtitles")
        st.caption(
            "Multi-scene production uses synchronized "
            "standard subtitles. Advanced ASS styles "
            "are currently available in single-scene mode."
        )

    else:

        st.subheader("Subtitle Style")

        subtitle_story = st.session_state.get("studio_story")

        ass_supported = (
            language == "Hindi"
            and subtitle_story is not None
            and bool(subtitle_story.get("dialogue"))
            and all(
                line.get("subtitle_text")
                for line in subtitle_story["dialogue"]
            )
        )

        subtitle_styles = {
            "Classic": "Simple and readable subtitles",
            "Karaoke": "Verified word-by-word highlighting",
            "Speaker": "Character-specific subtitle colors",
            "Viral": "Bold social media subtitles",
            "Cinematic": "Cinematic subtitle presentation"
        }

        selected_style = st.selectbox(
            "Choose Subtitle Style",
            list(subtitle_styles),
            index=3,
            disabled=not ass_supported,
            key="studio_render_subtitle_style"
        )

        if ass_supported:
            st.caption(subtitle_styles[selected_style])
        else:
            st.info(
                "Advanced styles require a completed Hindi "
                "story with verified Hinglish subtitle text. "
                "Other stories use standard SRT rendering."
            )

        subtitle_style = (
            selected_style.lower()
            if ass_supported
            else "viral"
        )

        with st.expander("Preview Selected Subtitle Style"):

            st.caption(
                "Sample video demonstrating the selected style. "
                "This is not a preview of your current story."
            )

            preview_path = (
                ROOT
                / "outputs"
                / "subtitle_verification"
                / "protected_ass_renders"
                / f"{selected_style.lower()}.mp4"
            )

            if preview_path.is_file():

                st.video(str(preview_path), width=360)

            else:

                st.info(
                    "Sample preview is unavailable. "
                    "You can still generate your video."
                )

            if not ass_supported:

                st.caption(
                    "Your current story uses standard SRT rendering."
                )

    if production_type == "Multi-Scene":

        render_multiscene_production_panel(
            episode=episode,
            story=st.session_state.get("studio_story"),
            casting=st.session_state.get("studio_casting"),
            threads=threads
        )

    elif mode == "Manual Story" or generated_story is not None:

        render_production_panel(
            episode=episode,
            language={
                "English": "en",
                "Hindi": "hi"
            }[language],
            backend={
                "Piper": "piper",
                "Kokoro": "kokoro",
                "Indic Parler": "indic-parler"
            }[voice],
            threads=threads,
            model=model,
            subtitle_style=subtitle_style,
            advanced_voice=advanced_voice
        )

    else:

        st.info(
            "Generate and review an AI story to begin production."
        )


elif page == "My Projects":

    st.title("📁 My Projects")

    episodes_dir = ROOT / "outputs" / "episodes"

    if episodes_dir.exists():

        for folder in sorted(episodes_dir.iterdir()):

            if not folder.is_dir():
                continue

            import json

            story_path = folder / "story.json"

            if story_path.is_file():

                try:

                    project_story = json.loads(
                        story_path.read_text(
                            encoding="utf-8-sig"
                        )
                    )

                    if (
                        isinstance(project_story, dict)
                        and project_story.get("scene_mode") is True
                    ):
                        continue

                except (OSError, ValueError, TypeError):
                    pass

            with st.expander(f"Episode {folder.name}"):

                video = folder / "final.mp4"

                if video.exists():
                    st.video(str(video), width=360)
                else:
                    st.warning("Final video not available.")

    else:
        st.info("No projects found in this workspace.")

    st.divider()
    st.subheader("Multi-Scene Projects")

    import json

    multiscene_dir = (
        ROOT / "outputs" / "multiscene" / "studio"
    )

    completed_projects = []

    if multiscene_dir.is_dir():

        for folder in sorted(multiscene_dir.iterdir()):

            if not folder.is_dir():
                continue

            video = folder / "final_cinematic.mp4"
            report_path = folder / "production_report.json"

            if not video.is_file() or not report_path.is_file():
                continue

            try:

                report = json.loads(
                    report_path.read_text(encoding="utf-8-sig")
                )

                if (
                    isinstance(report, dict)
                    and report.get("status") == "COMPLETED"
                    and report.get("failed") == 0
                    and video.stat().st_size > 0
                ):

                    completed_projects.append(
                        (folder, video, report_path, report)
                    )

            except (OSError, ValueError, TypeError):
                continue

    st.metric(
        "Completed Multi-Scene Videos",
        len(completed_projects)
    )

    if not completed_projects:

        st.info("No completed multi-scene videos found.")

    for folder, video, report_path, report in completed_projects:

        title = report.get("title", folder.name)
        assembly = report.get("assembly", {})

        with st.expander(f"{title} | {folder.name}"):

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Scenes",
                len(assembly.get("scenes", []))
            )

            c2.metric(
                "Duration",
                f'{assembly.get("duration", 0):.2f}s'
            )

            c3.metric(
                "Frames",
                assembly.get("total_frames", 0)
            )

            st.video(str(video), width=360)

            st.download_button(
                "Download Complete Video",
                data=video.read_bytes(),
                file_name=f"{folder.name}.mp4",
                mime="video/mp4",
                key=f"project_ms_video_{folder.name}"
            )

            st.download_button(
                "Download Production Report",
                data=report_path.read_bytes(),
                file_name=f"{folder.name}_report.json",
                mime="application/json",
                key=f"project_ms_report_{folder.name}"
            )

            st.caption(str(video))


elif page == "Characters":

    st.title("👥 Character Library")

    character_dir = ROOT / "assets" / "characters" / "templates"

    characters = (
        sorted(character_dir.glob("*.blend"))
        if character_dir.exists()
        else []
    )

    st.metric("Available Character Templates", len(characters))

    for character in characters:
        st.write("👤", character.stem)

elif page == "Settings":

    st.title("⚙️ Studio Settings")

    st.write("Workspace:", str(ROOT))
    st.write("Studio Version: 2.0")
    st.write("Execution Mode: Local")

    st.subheader("Production Visual Configuration")

    st.write("Visual Style: Smooth 3D Cartoon")
    st.write("Character Shading: Smooth Materials")
    st.write("Single-scene rendering: Smooth 3D")
    st.write("Multi-scene rendering: Smooth 3D")
    st.write("Cinematic Cameras: Enabled")
    st.write("Detailed Environments: Enabled")
    st.write("Advanced Materials: Enabled")
    st.write("Hardware Encoding: NVIDIA with CPU fallback")

    st.info(
        "Production visual settings are automatically "
        "configured when Studio starts."
    )

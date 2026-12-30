from pathlib import Path

import streamlit as st

from components.speech_repair_panel import render_speech_repair_panel
from services.production_retry import get_original_settings


from services.checkpoint_reader import read_checkpoint
from services.production_retry import prepare_retry
from services.runtime_validator import validate_runtime


from services.production_request import (
    build_production_request,
    build_production_command,
    ROOT
)

from services.production_executor import (
    ProductionManager
)


@st.cache_resource
def get_production_manager():

    return ProductionManager()


@st.fragment(run_every=2)
def render_job_status(job_id):

    manager = get_production_manager()

    job = manager.get(job_id)

    if job is None:

        st.warning("Production job not found.")

        return

    status = job.snapshot()

    st.subheader("Production Status")

    checkpoint = read_checkpoint(status["episode"])

    terminal_key = f"terminal_refresh_{job_id}"

    if status["status"] in ("completed", "failed"):

        if not st.session_state.get(terminal_key, False):

            st.session_state[terminal_key] = True

            st.rerun(scope="app")



    st.progress(
        checkpoint["progress"] / 100,
        text=(
            f'{checkpoint["completed_stages"]}/'
            f'{checkpoint["total_stages"]} stages completed'
        )
    )

    if checkpoint["recovery_stage"]:

        st.caption(
            "Current or recovery stage: "
            + checkpoint["recovery_stage"].upper()
        )



    c1, c2, c3 = st.columns(3)

    c1.metric("Episode", status["episode"])

    display_status = status["status"].upper()

    if (
        status["status"] == "failed"
        and checkpoint["status"] == "COMPLETED"
    ):

        display_status = "RECOVERED EXTERNALLY"

    c2.metric("Status", display_status)

    c3.metric(
        "Exit Code",
        status["returncode"]
        if status["returncode"] is not None
        else "-"
    )

    if (
        hasattr(job, "metadata")
        and status["status"] in ("running", "pending")
    ):

        assessment = manager.assess_recovery(job_id)

        st.warning(
            "Restored production requires verification."
        )

        st.info(assessment["reason"])

        process_status = assessment.get(
            "process", {}
        ).get("status")

        activity_clear = assessment.get(
            "activity", {}
        ).get("clear", False)

        if (
            assessment["manual_confirmation_required"]
            and process_status in (
                "stopped",
                "identity_mismatch"
            )
            and activity_clear
        ):

            confirmed = st.checkbox(
                "I confirm that the previous production "
                "has stopped.",
                key=f"confirm_interrupted_{job_id}"
            )

            if st.button(
                "Reconcile Interrupted Job",
                key=f"reconcile_{job_id}",
                disabled=not confirmed
            ):

                try:

                    manager.reconcile_job(
                        job_id,
                        confirmed=confirmed
                    )

                    st.rerun(scope="app")

                except Exception as error:

                    st.error(str(error))

        else:

            st.caption(
                "Recovery remains blocked until "
                "production safety can be verified."
            )

    elif status["status"] == "running":

        st.info("Video production is running...")

    elif (
        status["status"] == "completed"
        or display_status == "RECOVERED EXTERNALLY"
    ):

        video = (
            ROOT / "outputs" / "episodes"
            / status["episode"] / "final.mp4"
        )

        if video.is_file():

            st.success("Video generated successfully!")

            st.video(str(video), width=360)

            st.caption(str(video))

        else:

            st.warning(
                "Process completed but final video "
                "was not found."
            )

    elif status["status"] == "failed":

        st.error(
            status["error"]
            or "Production failed. Check the logs."
        )

    if status["status"] == "failed":

        if checkpoint["final_video_exists"]:

            st.info(
                "A final video already exists. "
                "Recovery is disabled to protect it."
            )

        elif checkpoint["can_resume"]:

            st.warning(
                "Recovery available from: "
                + checkpoint["recovery_stage"].upper()
            )

            if st.button(
                "Retry / Resume Production",
                key=f"retry_{job_id}",
                type="primary"
            ):

                try:

                    if hasattr(job, "metadata"):

                        assessment = manager.assess_recovery(job_id)

                        if not assessment["recovery_allowed"]:

                            raise RuntimeError(
                                assessment["reason"]
                            )

                    request, command = prepare_retry(job)

                    resumed = manager.launch(
                        command,
                        status["episode"]
                    )

                    st.session_state["studio_job_id"] = resumed.id

                    st.rerun()

                except Exception as error:

                    st.error(str(error))

        else:

            st.warning(
                "No recoverable checkpoint is available."
            )

    with st.expander("Production Logs", expanded=True):

        st.code(
            job.read_logs() or "Waiting for output...",
            language="text"
        )


def render_production_panel(
    episode,
    language,
    backend,
    threads,
    model,
    subtitle_style="viral",
    advanced_voice=None
):

    st.divider()

    st.subheader("Video Production")

    manager = get_production_manager()

    story = st.session_state.get("studio_story")

    casting = st.session_state.get("studio_casting")

    request = None

    if story and casting:

        try:

            request = build_production_request(
                episode=episode,
                story=story,
                casting=casting,
                language=language,
                voice_backend=backend,
                threads=threads,
                model=model,
                subtitle_style=subtitle_style,
                advanced_voice=advanced_voice
            )

        except (ValueError, RuntimeError, KeyError) as error:

            st.warning(str(error))

    else:

        st.info(
            "Complete the story and character "
            "assignments before generating."
        )

    if request is not None:

        st.success("Production configuration validated.")

        with st.expander("Production Request Preview"):

            st.json(request)

    existing_job_id = st.session_state.get(
        "studio_job_id"
    )

    existing_job = (
        manager.get(existing_job_id)
        if existing_job_id else None
    )

    running = (
        existing_job is not None
        and existing_job.snapshot()["status"] == "running"
    )

    if st.button(
        "Generate Video",
        type="primary",
        disabled=(
            request is None
            or running
            or (ROOT / "outputs" / "episodes" / episode).exists()
        ),
        key="studio_generate_video"
    ):

        try:

            episode_folder = (
                ROOT / "outputs" / "episodes" / episode
            )

            if episode_folder.exists():

                raise RuntimeError(
                    "Episode already exists. "
                    "Choose a new Episode ID."
                )

            report = validate_runtime(request)

            if not report["passed"]:

                failed = [
                    check["name"]
                    for check in report["checks"]
                    if not check["passed"]
                ]

                raise RuntimeError(
                    "Missing runtime dependencies: "
                    + ", ".join(failed)
                )

            command = build_production_command(request)

            job = manager.launch(command, episode)

            st.session_state["studio_job_id"] = job.id

            st.rerun()

        except Exception as error:

            st.error(str(error))

    jobs = []

    for record in manager.list_jobs():

        saved_job = manager.get(record["job_id"])

        if saved_job is None:
            continue

        if any(
            Path(argument).name.lower() == "production_main.py"
            for argument in saved_job.command
        ):

            jobs.append(record)

    if manager.restoration_errors:

        st.warning(
            "Some saved production jobs could not be restored."
        )

    if jobs:

        with st.expander(
            "Production Job History",
            expanded=False
        ):

            job_options = {
                item["job_id"]: (
                    item["episode"]
                    + " | "
                    + item["status"].upper()
                    + " | "
                    + item["job_id"][:8]
                )
                for item in reversed(jobs)
            }

            selected = st.selectbox(
                "Saved Production Jobs",
                options=list(job_options),
                format_func=lambda value: job_options[value],
                key="saved_production_job_selector"
            )

            if st.button(
                "Open Saved Job",
                key="open_saved_production_job"
            ):

                st.session_state["studio_job_id"] = selected

                st.rerun()

    job_id = st.session_state.get("studio_job_id")

    if job_id:

        render_job_status(job_id)

        repair_job = manager.get(job_id)

        if repair_job is not None:

            repair_status = repair_job.snapshot()

            if repair_status["status"] == "completed":

                try:

                    settings = get_original_settings(
                        repair_job.command
                    )

                    render_speech_repair_panel(
                        repair_status["episode"],
                        settings["language"]
                    )

                except Exception as error:

                    st.warning(
                        "Speech repair unavailable: " + str(error)
                    )

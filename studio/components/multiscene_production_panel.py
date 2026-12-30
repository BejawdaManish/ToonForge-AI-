
from pathlib import Path

import streamlit as st

from components.production_panel import get_production_manager

from services.multiscene_production_request import (
    build_multiscene_request,
    save_multiscene_submission,
    build_multiscene_command,
    ROOT
)


@st.fragment(run_every=2)
def render_multiscene_job_status(job_id):

    manager = get_production_manager()
    job = manager.get(job_id)

    if job is None:
        st.warning("Production job not found.")
        return

    status = job.snapshot()

    st.subheader("Multi-Scene Production Status")

    c1, c2, c3 = st.columns(3)

    c1.metric("Episode", status["episode"])
    c2.metric("Status", status["status"].upper())
    c3.metric(
        "Exit Code",
        status["returncode"]
        if status["returncode"] is not None
        else "-"
    )

    if status["status"] in ("pending", "running"):

        st.info(
            "Production is running. "
            "Keep the Studio server running."
        )

    elif status["status"] == "completed":

        output = (
            ROOT / "outputs" / "multiscene"
            / "studio" / status["episode"]
        )

        final_video = output / "final_cinematic.mp4"
        report_path = output / "production_report.json"

        if final_video.is_file() and report_path.is_file():

            import json

            try:

                report = json.loads(
                    report_path.read_text(encoding="utf-8-sig")
                )

                verified = (
                    report.get("status") == "COMPLETED"
                    and report.get("failed") == 0
                    and final_video.stat().st_size > 0
                )

            except (OSError, ValueError, TypeError):

                verified = False

            if verified:

                st.success(
                    "Complete multi-scene video generated successfully."
                )

                st.subheader("Final Cinematic Video")

                st.video(str(final_video))

                st.download_button(
                    "Download Complete Video",
                    data=final_video.read_bytes(),
                    file_name=f'{status["episode"]}.mp4',
                    mime="video/mp4",
                    key=f'ms_video_{job_id}'
                )

                st.download_button(
                    "Download Production Report",
                    data=report_path.read_bytes(),
                    file_name="production_report.json",
                    mime="application/json",
                    key=f'ms_report_{job_id}'
                )

                st.caption(str(final_video))

            else:

                st.error("Final production verification failed.")

        else:

            st.error(
                "Process completed, but final production files "
                "are missing."
            )

    elif status["status"] == "failed":

        st.error(
            status.get("error")
            or "Production failed. Review the logs below."
        )

    logs = job.read_logs(max_chars=12000)

    with st.expander("Live Production Logs", expanded=True):

        st.code(
            logs or "Waiting for production output...",
            language="text"
        )


def render_multiscene_job_history(manager):

    jobs = []

    for record in manager.list_jobs():

        job = manager.get(record["job_id"])

        if job is None:
            continue

        if any(
            Path(argument).name.lower()
            == "multiscene_production_engine.py"
            for argument in job.command
        ):
            jobs.append(record)

    with st.expander("Multi-Scene Production History"):

        if not jobs:

            st.info("No multi-scene production history.")
            return

        records = {
            record["job_id"]: record
            for record in jobs
        }

        selected = st.selectbox(
            "Select Production",
            options=list(records),
            format_func=lambda job_id: (
                f'{records[job_id]["episode"]} - '
                f'{records[job_id]["status"].upper()}'
            ),
            key="ms_history_selection"
        )

        if st.button(
            "Open Saved Production",
            key="ms_open_saved_production"
        ):

            st.session_state[
                "studio_multiscene_job_id"
            ] = selected

            st.rerun()


def render_multiscene_production_panel(
    episode,
    story,
    casting,
    threads=8
):

    st.divider()
    st.subheader("Multi-Scene Video Production")

    manager = get_production_manager()

    active_job_id = st.session_state.get(
        "studio_multiscene_job_id"
    )

    if active_job_id:

        render_multiscene_job_status(active_job_id)

        active_job = manager.get(active_job_id)

        if active_job:

            status = active_job.snapshot()

            if status["status"] in ("pending", "running"):
                return

        if st.button(
            "Prepare Another Production",
            key="ms_prepare_another"
        ):

            st.session_state.pop(
                "studio_multiscene_job_id",
                None
            )

            st.rerun()

        return

    render_multiscene_job_history(manager)

    if not story or not casting:

        st.info(
            "Complete story validation and character casting."
        )

        return

    try:

        request = build_multiscene_request(
            episode=episode,
            story=story,
            casting=casting,
            threads=threads
        )

    except Exception as error:

        st.warning(str(error))
        return

    c1, c2, c3 = st.columns(3)

    c1.metric("Scenes", request["total_scenes"])
    c2.metric("Scene Stages", request["total_stages"])
    c3.metric("Threads", threads)

    runtime = request["runtime"]

    if runtime["passed"]:

        st.success(
            f'{runtime["passed_checks"]}/'
            f'{runtime["total_checks"]} runtime checks passed.'
        )

    else:

        st.error("Runtime validation failed.")

    with st.expander("Production Runtime Checks"):

        for check in runtime["checks"]:

            message = (
                check["name"] + ": " + check["detail"]
            )

            if check["passed"]:
                st.success(message)
            else:
                st.error(message)

    busy = any(
        job["status"] in ("pending", "running")
        for job in manager.list_jobs()
    )

    if busy:

        st.warning("Another production job is active.")

    st.caption(
        "Production includes audio, animation, cameras, "
        "environments, rendering and final video assembly."
    )

    st.caption(
        "Multi-scene automatic recovery is not yet supported."
    )

    if st.button(
        "Generate Complete Video",
        type="primary",
        disabled=not runtime["passed"] or busy,
        key="ms_generate_complete_video"
    ):

        try:

            save_multiscene_submission(request)

            command = build_multiscene_command(request)

            job = manager.launch(
                command,
                request["episode"]
            )

            st.session_state["studio_multiscene_job_id"] = (
                job.id
            )

            st.rerun()

        except Exception as error:

            st.error(str(error))

            st.warning(
                "If a submission was saved, use a new "
                "episode ID before trying again."
            )

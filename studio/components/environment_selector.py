import streamlit as st

from services.environment_registry import (
    load_environments,
    get_environment
)


def render_environment_selector():

    st.subheader("Scene Environment")

    environments = load_environments()

    environment_map = {
        item["id"]: item
        for item in environments
    }

    environment_ids = list(environment_map)

    left, right = st.columns([1, 2])

    with left:

        selected = st.selectbox(
            "Select Environment",
            environment_ids,
            format_func=lambda eid: environment_map[eid]["name"],
            key="studio_environment"
        )

        environment = get_environment(selected)

        st.markdown(f"### {environment['name']}")

        st.caption(
            f"Category: {environment['category']}"
        )

        st.write(environment["description"])

        st.caption(f"Environment ID: {selected}")

        st.success("Environment selected successfully.")

    with right:

        if environment["preview_available"]:

            st.image(
                environment["preview"],
                width=480,
                caption=f"{environment['name']} Preview"
            )

        else:
            st.warning("Environment preview unavailable.")

    with st.expander("Browse All Environments"):

        columns = st.columns(4)

        for index, item in enumerate(environments):

            with columns[index % 4]:

                with st.container(border=True):

                    st.markdown(f"**{item['name']}**")

                    if item["preview_available"]:

                        st.image(
                            item["preview"],
                            width="stretch"
                        )

                    st.caption(item["category"])

                    if item["id"] == selected:
                        st.success("Selected")

    return selected

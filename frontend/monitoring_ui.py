import streamlit as st
import pandas as pd

from agents.monitoring_agent import (
    SOURCES,
    monitor_regulations,
    load_updates,
    mark_as_reviewed
)

from services.storage_service import load_data


def render_monitoring():

    st.markdown("""
<div class="ai-banner">
<h3>Regulatory Watchtower</h3>
<p>Monitor regulatory publications, discover new updates and maintain a centralized regulatory inbox.</p>
</div>
""", unsafe_allow_html=True)

    mode = st.radio(
        "Monitoring Mode",
        [
            "Live",
            "Demo"
        ],
        horizontal=True
    )

    demo = mode == "Demo"

    demo_version = 1

    sources = []

    auto_refresh = False

    if demo:

        st.warning(
            "Demo mode uses synthetic regulatory "
            "updates. These are not official circulars."
        )

        demo_version = st.radio(
            "Simulate Feed Version",
            [1, 2],
            horizontal=True
        )

    else:

        st.caption(
            "Monitoring official regulatory RSS feeds"
        )

        sources = st.multiselect(
            "Select Regulatory Authorities",
            list(SOURCES.keys()),
            default=list(SOURCES.keys())
        )

        auto_refresh = st.checkbox(
            "Automatically check every 5 minutes",
            value=False
        )

    @st.fragment(
        run_every="5m" if auto_refresh else None
    )
    def monitoring_panel():

        manual_check = st.button(
            "Check for Regulatory Updates",
            type="primary"
        )

        if manual_check or auto_refresh:

            try:

                with st.spinner(
                    "Checking regulatory sources..."
                ):

                    result = monitor_regulations(
                        sources=sources,
                        demo=demo,
                        demo_version=demo_version
                    )

                if not result["successful_sources"]:

                    st.error(
                        "Unable to check regulatory sources"
                    )

                elif result["new_count"] > 0:

                    st.success(
                        f"{result['new_count']} previously "
                        "unseen updates discovered"
                    )

                else:

                    st.info(
                        "No additional updates discovered"
                    )

            except Exception as error:

                st.error(str(error))

        result = load_data(
            f"monitoring_last_run_{mode.lower()}"
        )

        if result:

            st.caption(
                "Last checked: "
                + result["checked_at"]
            )

            if result["successful_sources"]:

                st.caption(
                    "Successful sources: "
                    + ", ".join(
                        result["successful_sources"]
                    )
                )

            for error in result["errors"]:

                st.warning(
                    f"{error['source']}: "
                    f"{error['error']}"
                )

        updates = load_updates(mode)

        new_updates = [
            item for item in updates
            if item["status"] == "New"
        ]

        reviewed = [
            item for item in updates
            if item["status"] == "Reviewed"
        ]

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Total Discovered",
            len(updates)
        )

        c2.metric(
            "Unread Updates",
            len(new_updates)
        )

        c3.metric(
            "Reviewed Updates",
            len(reviewed)
        )

        c4.metric(
            "Regulatory Sources",
            len({
                u["source"] for u in updates
            })
        )

        st.divider()

        st.subheader("Regulatory Inbox")

        if not updates:

            st.info(
                "No updates available. "
                "Run a monitoring check first."
            )

            return

        selected_status = st.selectbox(
            "Filter Updates",
            [
                "All",
                "New",
                "Reviewed"
            ]
        )

        filtered = [
            item for item in updates
            if (
                selected_status == "All"
                or item["status"] == selected_status
            )
        ]

        for item in reversed(filtered):

            with st.container(border=True):

                left, right = st.columns([4, 1])

                with left:

                    st.markdown(
                        f"**{item['title']}**"
                    )

                    st.caption(
                        f"Source: {item['source']} | "
                        f"Published: {item['published']}"
                    )

                    st.caption(
                        f"Discovered: "
                        f"{item['discovered_at']}"
                    )

                    if item["link"]:

                        st.link_button(
                            "Open Official Publication",
                            item["link"]
                        )

                with right:

                    if item["status"] == "New":

                        st.warning("New")

                        if st.button(
                            "Mark Reviewed",
                            key=(
                                f"review_update_"
                                f"{item['update_id']}"
                            )
                        ):

                            mark_as_reviewed(
                                item["update_id"],
                                mode
                            )

                            st.rerun()

                    else:

                        st.success("Reviewed")

        st.divider()

        df = pd.DataFrame(updates)

        st.download_button(
            "Export Regulatory Updates",
            data=df.to_csv(index=False),
            file_name=(
                f"regulatory_updates_"
                f"{mode.lower()}.csv"
            ),
            mime="text/csv"
        )

    monitoring_panel()

    st.caption(
        "Monitoring identifies published updates. "
        "Applicability and compliance assessment "
        "require further analysis and human review."
    )
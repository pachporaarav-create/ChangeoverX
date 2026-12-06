import streamlit as st
import pandas as pd

from database.analytics import get_performance_analytics
from database.history import get_setup_history

from ui_theme import apply_theme, section_heading, sidebar_navigation


st.set_page_config(
    page_title="ChangeoverX | Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

apply_theme()
sidebar_navigation()


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown(
    """
    <div class="cx-hero">
        <div class="cx-eyebrow">SMART MANUFACTURING / INTELLIGENCE</div>
        <h1>Analytics Dashboard</h1>
        <p>
            Monitor setup activity, verification performance
            and machine-wise operational records.
        </p>
    </div>
    """,
    unsafe_allow_html=True
)

st.caption("WORKSPACE  /  ANALYTICS  /  PERFORMANCE OVERVIEW")


# --------------------------------------------------
# LOAD ANALYTICS
# --------------------------------------------------

section_heading(
    "01",
    "Performance Overview",
    "Live metrics retrieved from the ChangeoverX database."
)

if st.button("REFRESH ANALYTICS", type="primary"):
    st.rerun()

metrics = get_performance_analytics()


if not metrics.get("success", False):

    st.error(
        metrics.get("error", "Unable to load analytics.")
    )

else:

    # --------------------------------------------------
    # KPI CARDS
    # --------------------------------------------------

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "TOTAL SETUPS",
            metrics.get("total_setup_records", 0)
        )

    with col2:
        st.metric(
            "VERIFICATION ATTEMPTS",
            metrics.get("total_verification_attempts", 0)
        )

    with col3:
        match_rate = metrics.get("verification_match_rate")

        st.metric(
            "MATCH RATE",
            f"{match_rate}%" if match_rate is not None else "N/A"
        )

    with col4:
        st.metric(
            "TOOL MISMATCHES",
            metrics.get("total_mismatches", 0)
        )

    st.divider()


    # --------------------------------------------------
    # VERIFICATION ANALYSIS
    # --------------------------------------------------

    section_heading(
        "02",
        "Verification Intelligence",
        "Understand tool verification performance across machines."
    )

    mismatch_counts = metrics.get(
        "machine_mismatch_counts",
        {}
    )

    chart_col, info_col = st.columns([2, 1])

    with chart_col:
        with st.container(border=True):
            st.markdown("**MISMATCHES BY MACHINE**")

            if mismatch_counts:
                mismatch_df = pd.DataFrame(
                    list(mismatch_counts.items()),
                    columns=["Machine", "Mismatches"]
                )

                st.bar_chart(
                    mismatch_df.set_index("Machine")
                )
            else:
                st.info("No mismatches recorded yet.")

    with info_col:
        with st.container(border=True):
            st.markdown("**VERIFICATION SUMMARY**")

            st.metric(
                "Total Attempts",
                metrics.get("total_verification_attempts", 0)
            )

            st.metric(
                "Total Mismatches",
                metrics.get("total_mismatches", 0)
            )

            if match_rate is not None:
                st.metric("Successful Match Rate", f"{match_rate}%")

    st.divider()


    # --------------------------------------------------
    # CHECKLIST COMPLETION
    # --------------------------------------------------

    section_heading(
        "03",
        "Checklist Performance",
        "Review the completion rate of saved setup checklists."
    )

    completion_rate = metrics.get("checklist_completion_rate")

    with st.container(border=True):

        if completion_rate is not None:

            completion_col1, completion_col2 = st.columns([3, 1])

            with completion_col1:
                st.markdown("**OVERALL CHECKLIST COMPLETION**")
                st.progress(
                    max(0.0, min(1.0, completion_rate / 100))
                )

            with completion_col2:
                st.metric(
                    "Completion Rate",
                    f"{completion_rate}%"
                )

        else:
            st.info(
                "Checklist completion data is unavailable."
            )

        note = metrics.get("checklist_note", "")

        if note:
            st.caption(note)

    st.divider()


    # --------------------------------------------------
    # SETUP HISTORY
    # --------------------------------------------------

    section_heading(
        "04",
        "Setup History",
        "Explore recently saved machine setup records."
    )

    filter_col, limit_col = st.columns([2, 1])

    with filter_col:
        machine_filter = st.selectbox(
            "FILTER BY MACHINE",
            [
                "All Machines",
                "CNC Machine 01",
                "CNC Machine 02"
            ]
        )

    with limit_col:
        history_limit = st.selectbox(
            "RECORD LIMIT",
            [10, 20, 50, 100],
            index=1
        )

    selected_machine = (
        None if machine_filter == "All Machines"
        else machine_filter
    )

    records = get_setup_history(
        machine=selected_machine,
        limit=history_limit
    )

    if records:

        table_data = []

        for record in records:

            created_at = record.get("created_at", "N/A")

            if hasattr(created_at, "strftime"):
                created_at = created_at.strftime(
                    "%d %b %Y, %H:%M"
                )

            table_data.append({
                "Machine": record.get("machine", "N/A"),
                "Current Job": record.get("current_job", "N/A"),
                "Next Job": record.get("next_job", "N/A"),
                "Status": record.get("status", "N/A"),
                "Supervisor Approved": (
                    "Yes" if record.get("human_approved") else "No"
                ),
                "Created At": str(created_at)
            })

        history_df = pd.DataFrame(table_data)

        with st.container(border=True):
            st.dataframe(
                history_df,
                use_container_width=True,
                hide_index=True
            )

        st.download_button(
            "DOWNLOAD HISTORY AS CSV",
            data=history_df.to_csv(index=False).encode("utf-8"),
            file_name="ChangeoverX_Setup_History.csv",
            mime="text/csv"
        )

    else:
        st.info("No setup history found for this selection.")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.markdown(
    """
    <div class="cx-footer">
        <b>CHANGEOVERX</b> · INDUSTRIAL ANALYTICS
        <br>
        Data displayed from the connected prototype database
    </div>
    """,
    unsafe_allow_html=True
)

st.warning(
    "ChangeoverX is a workflow assistance prototype, not a certified "
    "machine safety system. Physical inspection and authorized human "
    "approval are required before production."
)

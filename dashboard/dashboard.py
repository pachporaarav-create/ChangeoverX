
import streamlit as st
import pandas as pd

from database.analytics import get_performance_analytics
from database.history import get_setup_history

# Page configuration
st.set_page_config(
    page_title="ChangeoverX Analytics",
    page_icon="📊",
    layout="wide"
)

# Dashboard header
st.title("📊 ChangeoverX Analytics Dashboard")

st.write(
    "Operational insights from machine setup records "
    "and tool verification logs."
)

st.divider()

# Fetch analytics
metrics = get_performance_analytics()

if not metrics.get("success", False):
    st.error(
        f"Could not load analytics: "
        f"{metrics.get('error', 'Unknown database error')}"
    )

else:
    # KPI metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Total Setup Records",
            metrics.get("total_setup_records", 0)
        )

    with col2:
        st.metric(
            "Verification Attempts",
            metrics.get("total_verification_attempts", 0)
        )

    with col3:
        match_rate = metrics.get("verification_match_rate")
        st.metric(
            "Verification Match Rate",
            f"{match_rate}%" if match_rate is not None else "N/A"
        )

    with col4:
        st.metric(
            "Total Tool Mismatches",
            metrics.get("total_mismatches", 0)
        )

    st.divider()

    # Machine mismatch analysis
    left, right = st.columns(2)

    with left:
        st.subheader("🛠️ Tool Mismatches by Machine")

        mismatch_counts = metrics.get(
            "machine_mismatch_counts", {}
        )

        if mismatch_counts:
            st.bar_chart(mismatch_counts)
        else:
            st.info("No tool mismatches recorded yet.")

    with right:
        st.subheader("📋 Checklist Completion")

        completion_rate = metrics.get(
            "checklist_completion_rate"
        )

        if completion_rate is not None:
            st.metric(
                "Checklist Completion Rate",
                f"{completion_rate}%"
            )
        else:
            st.info("Checklist completion data is not available.")

        st.caption(
            metrics.get("checklist_note", "")
        )

    st.divider()

    # Setup history
    st.subheader("📜 Recent Setup History")

    machine_filter = st.text_input(
        "Filter by Machine ID (leave blank for all)"
    ).strip()

    history_records = get_setup_history(
        machine=machine_filter if machine_filter else None,
        limit=20
    )

    if history_records:
        formatted_records = []

        for record in history_records:
            formatted_records.append({
                "Machine": record.get("machine", "N/A"),
                "Current Job": record.get("current_job", "N/A"),
                "Next Job": record.get("next_job", "N/A"),
                "Status": record.get("status", "N/A"),
                "Human Approved": (
                    "Yes" if record.get("human_approved") else "No"
                ),
                "Created At": str(
                    record.get("created_at", "N/A")
                )
            })

        df = pd.DataFrame(formatted_records)

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No setup history records found.")

# Safety disclaimer
st.divider()

st.warning(
    "**Operational Safety Notice:** ChangeoverX is a workflow "
    "assistance prototype, not a certified machine safety system. "
    "Digital tool ID verification does not confirm physical "
    "installation or machine safety. An authorized human supervisor "
    "must physically inspect and approve the setup before production."
)

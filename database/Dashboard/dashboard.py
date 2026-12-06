import streamlit as st
import pandas as pd
from database.analytics import get_performance_analytics
from database.history import get_setup_history

# Page Configuration
st.set_page_config(
    page_title="ChangeoverX — Industrial Analytics Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("📊 ChangeoverX Production & Changeover Analytics")
st.markdown(
    "Real-time operational insights derived securely from MongoDB setup records and tool verification logs. "
    "Designed for small and medium manufacturing workshops."
)

st.markdown("---")

# Fetch operational analytics data
metrics = get_performance_analytics()

if not metrics.get("success", True):
    st.error(f"⚠️ Could not load analytics data: {metrics.get('error', 'Unknown database error.')}")
else:
    # --- TOP-LEVEL KPI METRICS ---
    col1, col2, col3, col4 = st.columns(4)

    # Helper function to format metric values safely
    def format_metric(val, suffix=""):
        if val is None:
            return "Not available"
        return f"{val}{suffix}"

    with col1:
        total_records = metrics.get("total_setup_records", 0)
        st.metric(label="Total Setup Records", value=total_records)

    with col2:
        total_verifs = metrics.get("total_verification_attempts", 0)
        st.metric(label="Total Verification Attempts", value=total_verifs)

    with col3:
        match_rate = metrics.get("verification_match_rate")
        st.metric(
            label="Verification Match Rate", 
            value=format_metric(match_rate, "%")
        )

    with col4:
        total_mismatches = metrics.get("total_mismatches", 0)
        st.metric(label="Total Tool Mismatches", value=total_mismatches)

    st.markdown("---")

    # --- SECONDARY METRICS & CHECKLIST STATUS ---
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("🛠️ Tool Mismatch Breakdown by Machine")
        mismatch_counts = metrics.get("machine_mismatch_counts", {})
        
        if mismatch_counts and sum(mismatch_counts.values()) > 0:
            st.bar_chart(mismatch_counts)
            # Table view for clarity
            df_mismatches = pd.DataFrame(
                list(mismatch_counts.items()), 
                columns=["Machine ID", "Mismatch Count"]
            )
            st.dataframe(df_mismatches, use_container_width=True, hide_index=True)
        else:
            st.info("No tool mismatches recorded yet.")

    with col_right:
        st.subheader("📋 Checklist Completion Status")
        completion_rate = metrics.get("checklist_completion_rate")
        checklist_note = metrics.get("checklist_note", "No additional notes.")
        
        if completion_rate is not None:
            st.metric(label="Average Checklist Completion", value=f"{completion_rate}%")
        else:
            st.metric(label="Average Checklist Completion", value="Not available")
            
        st.caption(f"**Note:** {checklist_note}")

    st.markdown("---")

    # --- SETUP HISTORY SECTION ---
    st.subheader("📜 Recent Setup History Records")
    
    # Optional machine filter
    filter_machine = st.text_input("Filter history by Machine ID (leave blank for all):", "").strip()
    
    history_records = get_setup_history(machine=filter_machine if filter_machine else None, limit=20)
    
    if history_records:
        # Format records for clean table display
        formatted_history = []
        for rec in history_records:
            formatted_history.append({
                "Machine": rec.get("machine", "N/A"),
                "Current Job": rec.get("current_job", "N/A"),
                "Next Job": rec.get("next_job", "N/A"),
                "Status": rec.get("status", "N/A"),
                "Human Approved": "✅ Yes" if rec.get("human_approved") else "❌ No",
                "Created At (UTC)": str(rec.get("created_at", "N/A"))
            })
        
        df_history = pd.DataFrame(formatted_history)
        st.dataframe(df_history, use_container_width=True, hide_index=True)
    else:
        st.info("No setup history records found in the database.")

    st.markdown("---")

    # --- INDUSTRIAL BOUNDARIES & SAFETY DISCLAIMER ---
    st.warning(
        "⚠️ **Operational Scope & Safety Disclaimer:** "
        "The metrics displayed above reflect software-logged digital tool ID verification matches and structured checklist progress. "
        "They **do not** measure physical tool installation accuracy, torque precision, or mechanical safety. "
        "ChangeoverX is an operational workflow assistant and is **not** a certified safety system. "
        "Final machine release requires mandatory human supervisor sign-off."
    )
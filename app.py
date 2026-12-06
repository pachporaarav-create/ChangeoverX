
import os
import io
import hmac
from datetime import datetime, timezone

import streamlit as st
from dotenv import load_dotenv

from database.mongodb import get_database
from database.records import save_setup_record, approve_setup_record
from database.verification import save_verification_attempt

from ui_theme import apply_theme, section_heading, sidebar_navigation


# ==================================================
# CONFIGURATION
# ==================================================

load_dotenv()

st.set_page_config(
    page_title="ChangeoverX | Industrial Workspace",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()

APP_USERNAME = os.getenv("APP_USERNAME") or "admin"
APP_PASSWORD = os.getenv("APP_PASSWORD") or "changeoverx123"
APP_ROLE = os.getenv("APP_ROLE", "Administrator")

SUPERVISOR_USERNAME = os.getenv("SUPERVISOR_USERNAME", "")
SUPERVISOR_PASSWORD = os.getenv("SUPERVISOR_PASSWORD", "")

CHECKLIST_REVISION = os.getenv("CHECKLIST_REVISION", "DEMO-REV-1.0")
CHECKLIST_STATUS = os.getenv(
    "CHECKLIST_STATUS",
    "DEMO - NOT APPROVED FOR PRODUCTION",
)

CHECKLIST = [
    "Review the next production job",
    "Review the approved setup instructions",
    "Inspect the work area",
    "Check the required tool identification",
    "Check the fixture and clamping arrangement",
    "Confirm the job parameters",
    "Complete the pre-start inspection",
    "Record the setup verification",
]

MACHINES = {
    "CNC Machine 01": {
        "current_job": "Aluminium Component A",
        "next_jobs": [
            "Steel Component B",
            "Aluminium Component C",
            "Precision Component D",
        ],
        "current_tool": "TOOL-A101",
        "next_tool": "TOOL-B202",
        "department": "Machining",
        "status": "Available",
    },
    "CNC Machine 02": {
        "current_job": "Steel Component X",
        "next_jobs": [
            "Steel Component Y",
            "Aluminium Component Z",
        ],
        "current_tool": "TOOL-X101",
        "next_tool": "TOOL-Y202",
        "department": "Machining",
        "status": "Available",
    },
    "Injection Moulding Machine 01": {
        "current_job": "Plastic Part A",
        "next_jobs": [
            "Plastic Part B",
            "Plastic Part C",
        ],
        "current_tool": "MOULD-A101",
        "next_tool": "MOULD-B202",
        "department": "Moulding",
        "status": "Available",
    },
}


# ==================================================
# SESSION STATE
# ==================================================

DEFAULTS = {
    "authenticated": False,
    "username": "",
    "role": "",
    "page": "Dashboard",
    "selected_machine": None,
    "selected_job": None,
    "last_record_id": None,
    "last_setup_data": None,
    "last_approval": None,
    "supervisor_authenticated": False,
    "qr_visible": False,
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


def navigate(page):
    st.session_state.page = page


def clear_dashboard_cache():
    """Refresh cached database information after a write."""
    get_database_stats.clear()
    get_recent_records.clear()


# ==================================================
# CACHED ASSETS
# ==================================================

@st.cache_data(show_spinner=False)
def mascot_image():
    """Load and cache the mascot image bytes."""
    from PIL import Image

    path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "assets",
        "changeoverx_robot_cat.png",
    )

    if not os.path.isfile(path):
        return None

    try:
        with open(path, "rb") as file:
            image_bytes = file.read()

        with Image.open(io.BytesIO(image_bytes)) as image:
            image.verify()

        return image_bytes

    except Exception:
        return None


# ==================================================
# DATABASE PERFORMANCE
# ==================================================

@st.cache_data(ttl=15, show_spinner=False)
def get_database_stats():
    """Cache dashboard statistics for 15 seconds."""

    try:
        db = get_database()

        setup_count = db["setup_records"].count_documents({})
        verification_count = db["verification_logs"].count_documents({})

        pending_count = db["setup_records"].count_documents({
            "status": {"$ne": "approved_by_supervisor"}
        })

        approved_count = db["setup_records"].count_documents({
            "status": "approved_by_supervisor"
        })

        mismatch_count = db["verification_logs"].count_documents({
            "is_match": False
        })

        return {
            "connected": True,
            "setups": setup_count,
            "verifications": verification_count,
            "pending": pending_count,
            "approved": approved_count,
            "mismatches": mismatch_count,
        }

    except Exception:
        return {
            "connected": False,
            "setups": 0,
            "verifications": 0,
            "pending": 0,
            "approved": 0,
            "mismatches": 0,
        }


@st.cache_data(ttl=15, show_spinner=False)
def get_recent_records(limit=10):
    """Load only the required fields from recent setup records."""

    import pandas as pd

    try:
        db = get_database()

        records = list(
            db["setup_records"]
            .find(
                {},
                {
                    "_id": 0,
                    "machine": 1,
                    "current_job": 1,
                    "next_job": 1,
                    "status": 1,
                    "created_at": 1,
                },
            )
            .sort("created_at", -1)
            .limit(limit)
        )

        return pd.DataFrame(records)

    except Exception:
        return pd.DataFrame()


# ==================================================
# QR CODE
# ==================================================

def create_qr(tool_id):
    import qrcode

    qr = qrcode.QRCode(
        version=1,
        box_size=9,
        border=3,
    )

    qr.add_data(tool_id)
    qr.make(fit=True)

    image = qr.make_image(
        fill_color="black",
        back_color="white",
    )

    output = io.BytesIO()
    image.save(output, format="PNG")
    output.seek(0)

    return output


def read_qr(uploaded_file):
    import cv2
    import numpy as np

    try:
        data = np.frombuffer(
            uploaded_file.getvalue(),
            dtype=np.uint8,
        )

        image = cv2.imdecode(data, cv2.IMREAD_COLOR)

        if image is None:
            return None

        detector = cv2.QRCodeDetector()
        text, _, _ = detector.detectAndDecode(image)

        return text.strip() if text else None

    except Exception:
        return None


# ==================================================
# PDF REPORT
# ==================================================

def create_pdf(data):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
    )

    output = io.BytesIO()

    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph("CHANGEOVERX", styles["Title"])
    )

    elements.append(
        Paragraph("Machine Changeover Report", styles["Heading2"])
    )

    elements.append(Spacer(1, 20))

    rows = [
        ["DETAIL", "INFORMATION"],
        ["Machine", data["machine"]],
        ["Previous Job", data["current_job"]],
        ["Next Job", data["next_job"]],
        ["Checklist Revision", CHECKLIST_REVISION],
        ["Checklist Status", CHECKLIST_STATUS],
        ["Created", data["created_at"]],
    ]

    table = Table(rows, colWidths=[160, 330])

    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#20242a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F1F1F1")),
            ("TEXTCOLOR", (0, 1), (-1, -1), colors.black),
            ("PADDING", (0, 0), (-1, -1), 9),
        ])
    )

    elements.append(table)
    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph("Completed Checklist", styles["Heading2"])
    )

    for item in data["checklist"]:
        elements.append(
            Paragraph(f"&#10003; {item}", styles["Normal"])
        )
        elements.append(Spacer(1, 6))

    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph(
            "This is a demonstration report from a hackathon prototype. "
            "It is not a certified machine safety record or production authorization.",
            styles["Italic"],
        )
    )

    document.build(elements)
    output.seek(0)

    return output


# ==================================================
# LOGIN
# ==================================================

def login_page():
    st.markdown(
        """
        <div class="cx-hero">
            <div class="cx-eyebrow">INDUSTRIAL PRODUCTIVITY PLATFORM</div>
            <h1>CHANGEOVERX</h1>
            <p class="cx-muted">
                A smarter workspace for industrial changeover management.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    mascot = mascot_image()

    left, right = st.columns([1.1, 1])

    with left:
        if mascot:
            st.image(mascot, width=300)

        st.markdown("### Work smarter. Stay organized.")
        st.write(
            "Manage setup records, verify tool IDs, track approvals "
            "and review production activity from one workspace."
        )

        st.caption("Secure access to your ChangeoverX prototype.")

    with right:
        st.markdown("## Welcome back")
        st.caption("Sign in to continue to your workspace.")

        username = st.text_input(
            "Username",
            placeholder="Enter your username",
            key="login_username",
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password",
            key="login_password",
        )

        if st.button(
            "Sign in →",
            type="primary",
            use_container_width=True,
        ):
            if (
                hmac.compare_digest(username, APP_USERNAME)
                and hmac.compare_digest(password, APP_PASSWORD)
            ):
                st.session_state.authenticated = True
                st.session_state.username = username
                st.session_state.role = APP_ROLE
                st.session_state.page = "Dashboard"
                st.rerun()

            else:
                st.error("Incorrect username or password.")

        st.divider()
        st.caption("Need help? Contact your system administrator.")

    st.markdown(
        '<div class="cx-footer">CHANGEOVERX • HACKATHON PROTOTYPE</div>',
        unsafe_allow_html=True,
    )


# ==================================================
# SIDEBAR
# ==================================================

def render_sidebar():
    with st.sidebar:
        sidebar_navigation()

        st.divider()
        st.caption("MAIN MENU")

        pages = [
            ("▦", "Dashboard"),
            ("⚙", "Machines"),
            ("⇄", "Changeovers"),
            ("⌕", "Verification"),
            ("✓", "Approvals"),
            ("▤", "Analytics"),
            ("▧", "Reports"),
        ]

        for icon, page in pages:
            if st.button(
                f"{icon}   {page}",
                key=f"nav_{page}",
                use_container_width=True,
            ):
                navigate(page)
                st.rerun()

        st.divider()
        st.caption("PREFERENCES")

        if st.button("⚙   Settings", use_container_width=True):
            navigate("Settings")
            st.rerun()

        if st.button("?   Help & Support", use_container_width=True):
            navigate("Help")
            st.rerun()

        st.divider()

        st.markdown(f"**{st.session_state.username}**")
        st.caption(st.session_state.role)

        if st.button("↪   Sign out", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.username = ""
            st.session_state.role = ""
            st.session_state.supervisor_authenticated = False
            st.rerun()

        st.caption("Prototype Environment")


# ==================================================
# TOP BAR
# ==================================================

def render_topbar():
    left, right = st.columns([3, 1])

    with left:
        st.caption(
            f"WORKSPACE / {st.session_state.page.upper()}"
        )

    with right:
        stats = get_database_stats()

        if stats["connected"]:
            st.success("Database connected")
        else:
            st.warning("Database unavailable")


# ==================================================
# DASHBOARD
# ==================================================

def dashboard_page():
    section_heading(
        "01",
        "Good to see you.",
        "Here's what's happening in your production workspace.",
    )

    stats = get_database_stats()
    mascot = mascot_image()

    if mascot:
        col1, col2 = st.columns([3, 1])

        with col1:
            st.markdown(
                """
                <div class="cx-hero">
                    <div class="cx-eyebrow">YOUR WORKSPACE</div>
                    <h2>Make every changeover count.</h2>
                    <p class="cx-muted">
                        Keep setup activity organized, verify tool IDs
                        and review pending approvals.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col2:
            st.image(mascot, width=180)

    else:
        st.markdown(
            """
            <div class="cx-hero">
                <div class="cx-eyebrow">YOUR WORKSPACE</div>
                <h2>Make every changeover count.</h2>
                <p class="cx-muted">
                    Manage your industrial workflow in one place.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    a, b, c, d = st.columns(4)

    a.metric("Setup Records", stats["setups"])
    b.metric("Verifications", stats["verifications"])
    c.metric("Pending Approvals", stats["pending"])
    d.metric("Tool Mismatches", stats["mismatches"])

    st.markdown("### Quick actions")

    a, b, c = st.columns(3)

    with a:
        if st.button("＋ New Changeover", use_container_width=True):
            navigate("Changeovers")
            st.rerun()

    with b:
        if st.button("⌕ Verify a Tool", use_container_width=True):
            navigate("Verification")
            st.rerun()

    with c:
        if st.button("▧ View Reports", use_container_width=True):
            navigate("Reports")
            st.rerun()

    st.markdown("### Recent activity")

    records = get_recent_records()

    if not records.empty:
        st.dataframe(
            records,
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info(
            "No setup records yet. Create your first changeover to see activity here."
        )


# ==================================================
# MACHINES
# ==================================================

def machines_page():
    section_heading(
        "02",
        "Machine Directory",
        "View the machines available in your demonstration workspace.",
    )

    for name, data in MACHINES.items():
        with st.container(border=True):
            left, right = st.columns([3, 1])

            with left:
                st.markdown(f"### ⚙ {name}")
                st.caption(data["department"])
                st.write(f"Current job: {data['current_job']}")
                st.write(f"Current tool: {data['current_tool']}")

            with right:
                st.markdown("**Demo status**")
                st.success(data["status"])

                if st.button(
                    "Select machine",
                    key=f"machine_{name}",
                    use_container_width=True,
                ):
                    st.session_state.selected_machine = name
                    navigate("Changeovers")
                    st.rerun()


# ==================================================
# CHANGEOVERS
# ==================================================

def changeovers_page():
    section_heading(
        "03",
        "Changeover Workspace",
        "Prepare the next job and complete the demonstration checklist.",
    )

    machine_names = list(MACHINES.keys())

    selected = st.session_state.selected_machine
    default_index = (
        machine_names.index(selected)
        if selected in MACHINES
        else 0
    )

    machine = st.selectbox(
        "Choose a machine",
        machine_names,
        index=default_index,
    )

    data = MACHINES[machine]
    st.session_state.selected_machine = machine

    a, b = st.columns(2)

    with a:
        st.metric("Current job", data["current_job"])

    with b:
        st.metric("Current tool", data["current_tool"])

    job = st.selectbox(
        "Select the next production job",
        data["next_jobs"],
    )

    st.session_state.selected_job = job

    st.divider()
    st.markdown("### Setup checklist")
    st.caption(
        "Complete each item according to the approved site procedures."
    )

    completed = []

    for index, item in enumerate(CHECKLIST):
        value = st.checkbox(
            item,
            key=f"changeover_{machine}_{index}",
        )

        if value:
            completed.append(item)

    progress = len(completed) / len(CHECKLIST)

    st.progress(progress)
    st.caption(
        f"{len(completed)} of {len(CHECKLIST)} checklist items completed."
    )

    st.divider()
    st.markdown("### Required tool identification")
    st.code(data["next_tool"])

    if st.button("Generate tool QR code", use_container_width=True):
        st.session_state.qr_visible = True

    if st.session_state.get("qr_visible", False):
        st.image(
            create_qr(data["next_tool"]),
            width=180,
            caption="Demonstration tool identification QR",
        )

    st.divider()

    if st.button(
        "Save changeover record",
        type="primary",
        use_container_width=True,
        disabled=len(completed) != len(CHECKLIST),
    ):
        checklist_data = {
            item: item in completed
            for item in CHECKLIST
        }

        machine_data = {
            **data,
            "next_job": job,
        }

        try:
            success, result = save_setup_record(
                machine,
                machine_data,
                checklist_data,
                checklist_version=CHECKLIST_REVISION,
                checklist_status=CHECKLIST_STATUS,
            )

            if success:
                st.session_state.last_record_id = str(result)

                st.session_state.last_setup_data = {
                    "machine": machine,
                    "current_job": data["current_job"],
                    "next_job": job,
                    "checklist": completed,
                    "created_at": datetime.now(
                        timezone.utc
                    ).strftime("%Y-%m-%d %H:%M UTC"),
                }

                clear_dashboard_cache()

                st.success("Your setup record has been saved.")
                st.info("Supervisor approval is still required.")

            else:
                st.error(f"Could not save record: {result}")

        except Exception as error:
            st.error(f"Database error: {error}")

    st.warning(
        "This is a workflow demonstration. Do not use this checklist "
        "as a replacement for approved machine operating procedures."
    )


# ==================================================
# VERIFICATION
# ==================================================

def verification_page():
    section_heading(
        "04",
        "Tool Verification",
        "Compare the expected tool ID with the entered or scanned ID.",
    )

    machine = st.session_state.selected_machine

    if machine not in MACHINES:
        machine = st.selectbox(
            "Select machine",
            list(MACHINES.keys()),
        )

    data = MACHINES[machine]
    expected = data["next_tool"]

    st.metric("Expected tool ID", expected)

    method = st.radio(
        "Verification method",
        ["Manual entry", "QR image upload"],
        horizontal=True,
    )

    entered = None

    if method == "Manual entry":
        entered = st.text_input(
            "Enter tool ID",
            placeholder="Enter the expected tool ID",
        )

    else:
        uploaded = st.file_uploader(
            "Upload QR code image",
            type=["png", "jpg", "jpeg"],
        )

        if uploaded:
            st.image(uploaded, width=180)
            entered = read_qr(uploaded)

            if entered:
                st.success(f"QR code detected: {entered}")
            else:
                st.warning("No readable QR code found.")

    if st.button(
        "Verify tool ID",
        type="primary",
        disabled=not bool(entered),
        use_container_width=True,
    ):
        try:
            success, result = save_verification_attempt(
                machine,
                expected,
                entered,
                "manual" if method == "Manual entry" else "qr_image",
            )

            if success:
                clear_dashboard_cache()

                if expected.casefold() == entered.casefold():
                    st.success("The entered ID matches the expected ID.")
                else:
                    st.error("The entered ID does not match the expected ID.")

                st.caption(f"Verification log: {result}")

            else:
                st.error(f"Could not save verification: {result}")

        except Exception as error:
            st.error(f"Verification error: {error}")

    st.warning(
        "ID matching does not verify physical installation, tool "
        "compatibility, calibration or machine safety."
    )


# ==================================================
# APPROVALS
# ==================================================

def approvals_page():
    section_heading(
        "05",
        "Supervisor Approvals",
        "Review the latest setup record and record supervisor approval.",
    )

    if not st.session_state.last_record_id:
        st.info(
            "No new setup record is available in this session. "
            "Save a changeover record first."
        )
        return

    st.markdown("### Latest setup record")
    st.code(st.session_state.last_record_id)

    username = st.text_input(
        "Supervisor username",
        key="approval_username",
    )

    password = st.text_input(
        "Supervisor password",
        type="password",
        key="approval_password",
    )

    if st.button("Authenticate supervisor"):
        if not SUPERVISOR_USERNAME or not SUPERVISOR_PASSWORD:
            st.error("Configure supervisor credentials in your app settings.")

        elif (
            hmac.compare_digest(username, SUPERVISOR_USERNAME)
            and hmac.compare_digest(password, SUPERVISOR_PASSWORD)
        ):
            st.session_state.supervisor_authenticated = True
            st.success("Supervisor authenticated.")

        else:
            st.session_state.supervisor_authenticated = False
            st.error("Invalid supervisor credentials.")

    if st.session_state.supervisor_authenticated:
        st.divider()

        st.warning(
            "Review the actual site procedures and setup requirements "
            "before recording an approval."
        )

        if st.button(
            "Approve setup record",
            type="primary",
            use_container_width=True,
        ):
            try:
                success, result = approve_setup_record(
                    st.session_state.last_record_id,
                    username,
                )

                if success:
                    st.session_state.last_approval = True
                    clear_dashboard_cache()
                    st.success("Supervisor approval recorded.")

                else:
                    st.error(f"Approval failed: {result}")

            except Exception as error:
                st.error(f"Approval error: {error}")

        if st.button("Sign out supervisor"):
            st.session_state.supervisor_authenticated = False
            st.rerun()


# ==================================================
# ANALYTICS
# ==================================================

def analytics_page():
    section_heading(
        "06",
        "Analytics & Insights",
        "A quick look at activity recorded in the prototype database.",
    )

    stats = get_database_stats()

    a, b, c = st.columns(3)

    a.metric("Total setups", stats["setups"])
    b.metric("Total verifications", stats["verifications"])
    c.metric("Recorded mismatches", stats["mismatches"])

    if stats["verifications"] > 0:
        match_count = stats["verifications"] - stats["mismatches"]
        match_rate = match_count / stats["verifications"] * 100

        st.markdown("### Tool ID match rate")
        st.progress(match_rate / 100)
        st.metric("Recorded match rate", f"{match_rate:.1f}%")

    records = get_recent_records(limit=100)

    st.markdown("### Recent setup records")

    if not records.empty:
        st.dataframe(
            records,
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No analytics data is available yet.")


# ==================================================
# REPORTS
# ==================================================

def reports_page():
    section_heading(
        "07",
        "Reports & Documents",
        "Generate reports and export available setup activity.",
    )

    data = st.session_state.last_setup_data

    if data:
        st.markdown("### Latest setup report")

        st.write("Machine:", data["machine"])
        st.write("Previous job:", data["current_job"])
        st.write("Next job:", data["next_job"])

        try:
            pdf = create_pdf(data)

            st.download_button(
                "Download PDF report",
                data=pdf,
                file_name="ChangeoverX_Report.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

        except Exception as error:
            st.error(f"PDF generation error: {error}")

    else:
        st.info("No setup report is available in this session.")

    st.divider()
    st.markdown("### Export setup history")

    records = get_recent_records(limit=500)

    if not records.empty:
        csv_data = records.to_csv(index=False).encode("utf-8")

        st.download_button(
            "Download setup history CSV",
            data=csv_data,
            file_name="ChangeoverX_History.csv",
            mime="text/csv",
            use_container_width=True,
        )

    else:
        st.info("There are no records to export yet.")


# ==================================================
# SETTINGS
# ==================================================

def settings_page():
    section_heading(
        "08",
        "Settings",
        "Review the current prototype configuration.",
    )

    st.markdown("### Account")
    st.write("Signed in as:", st.session_state.username)
    st.write("Role:", st.session_state.role)

    st.divider()
    st.markdown("### Application")

    st.write("Application: ChangeoverX")
    st.write("Environment: Hackathon prototype")
    st.write("Checklist revision:", CHECKLIST_REVISION)
    st.write("Checklist status:", CHECKLIST_STATUS)

    st.divider()
    st.markdown("### Database connection")

    stats = get_database_stats()

    if stats["connected"]:
        st.success("MongoDB connection is available.")
    else:
        st.error("MongoDB connection is currently unavailable.")

    st.caption(
        "This prototype does not provide production-grade "
        "user administration or role management."
    )


# ==================================================
# HELP
# ==================================================

def help_page():
    section_heading(
        "09",
        "Help & Support",
        "A simple guide to using your ChangeoverX workspace.",
    )

    with st.expander("How do I create a changeover?"):
        st.write(
            "Open Changeovers, select a machine, select the next job, "
            "complete the demonstration checklist and save the record."
        )

    with st.expander("How does tool verification work?"):
        st.write(
            "Select a machine and compare the expected tool ID with "
            "a manually entered ID or a QR code image."
        )

    with st.expander("How does supervisor approval work?"):
        st.write(
            "Open Approvals, authenticate using the configured "
            "supervisor credentials and review the latest setup record."
        )

    with st.expander("Where can I find reports?"):
        st.write(
            "Open Reports to download the latest session report or "
            "export setup history as CSV."
        )

    with st.expander("Is this production-ready?"):
        st.write(
            "No. ChangeoverX is a hackathon prototype. It is not a "
            "certified safety system or a replacement for approved "
            "industrial procedures and qualified supervision."
        )

    st.markdown("### Need assistance?")
    st.write(
        "Contact your project administrator for application or "
        "database configuration support."
    )


# ==================================================
# MAIN APP ROUTER
# ==================================================

if not st.session_state.authenticated:

    login_page()

else:

    render_sidebar()
    render_topbar()

    current_page = st.session_state.page

    if current_page == "Dashboard":
        dashboard_page()

    elif current_page == "Machines":
        machines_page()

    elif current_page == "Changeovers":
        changeovers_page()

    elif current_page == "Verification":
        verification_page()

    elif current_page == "Approvals":
        approvals_page()

    elif current_page == "Analytics":
        analytics_page()

    elif current_page == "Reports":
        reports_page()

    elif current_page == "Settings":
        settings_page()

    elif current_page == "Help":
        help_page()

    else:
        dashboard_page()

    st.divider()

    st.markdown(
        """
        <div class="cx-footer">
            CHANGEOVERX • INDUSTRIAL PRODUCTIVITY PLATFORM<br>
            HACKATHON PROTOTYPE • NOT A CERTIFIED SAFETY SYSTEM
        </div>
        """,
        unsafe_allow_html=True,
    )

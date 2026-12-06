from datetime import datetime, timezone
from bson import ObjectId
from database.mongodb import get_database


def save_setup_record(
    machine,
    machine_data,
    checklist,
    checklist_version="DEMO-REV-1.0",
    checklist_status="DEMO - NOT APPROVED FOR PRODUCTION"
):
    try:
        db = get_database()

        record = {
            "machine": machine,
            "current_job": machine_data["current_job"],
            "next_job": machine_data["next_job"],
            "checklist": checklist,
            "checklist_revision": checklist_version,
            "checklist_status": checklist_status,
            "status": "awaiting_human_approval",
            "human_approved": False,
            "created_at": datetime.now(timezone.utc)
        }

        result = db["setup_records"].insert_one(record)
        return str(result.inserted_id)

    except Exception as e:
        raise RuntimeError(f"Could not save setup record: {e}")


def approve_setup_record(record_id: str, supervisor_name: str):
    try:
        db = get_database()

        if not supervisor_name.strip():
            return False, "Supervisor identity is required."

        result = db["setup_records"].update_one(
            {"_id": ObjectId(record_id)},
            {
                "$set": {
                    "human_approved": True,
                    "status": "approved_by_supervisor",
                    "supervisor_name": supervisor_name.strip(),
                    "approved_at": datetime.now(timezone.utc)
                }
            }
        )

        if result.matched_count == 0:
            return False, "Setup record not found."

        return True, "Supervisor approval recorded."

    except Exception as e:
        return False, f"Approval error: {e}"




from database.mongodb import get_database


def get_performance_analytics() -> dict:
    """Calculate ChangeoverX analytics without loading all records into memory."""

    try:
        db = get_database()

        if db is None:
            return _get_empty_analytics(
                "Database connection could not be established."
            )

        setup_collection = db["setup_records"]
        verification_collection = db["verification_logs"]

        # Count records directly in MongoDB
        total_setup_records = setup_collection.count_documents({})
        total_verifications = verification_collection.count_documents({})

        # Process verification records using a lightweight cursor
        valid_verification_count = 0
        successful_matches = 0
        total_mismatches = 0
        machine_mismatch_counts = {}

        verification_cursor = verification_collection.find(
            {},
            {
                "_id": 0,
                "is_match": 1,
                "machine_id": 1
            }
        ).batch_size(500)

        for log in verification_cursor:
            is_match = log.get("is_match")
            machine_id = log.get("machine_id", "Unknown")

            if isinstance(is_match, bool):
                valid_verification_count += 1

                if is_match:
                    successful_matches += 1
                else:
                    total_mismatches += 1
                    machine_mismatch_counts[machine_id] = (
                        machine_mismatch_counts.get(machine_id, 0) + 1
                    )

        verification_match_rate = None

        if valid_verification_count > 0:
            verification_match_rate = round(
                successful_matches / valid_verification_count * 100,
                2
            )

        # Process checklist records without loading entire documents
        total_checklist_items = 0
        completed_checklist_items = 0
        checklist_calculable = total_setup_records > 0

        setup_cursor = setup_collection.find(
            {},
            {
                "_id": 0,
                "checklist": 1
            }
        ).batch_size(500)

        if checklist_calculable:
            for record in setup_cursor:
                checklist = record.get("checklist")

                if not isinstance(checklist, list) or not checklist:
                    checklist_calculable = False
                    break

                for item in checklist:
                    if not isinstance(item, dict):
                        checklist_calculable = False
                        break

                    status_found = False

                    for key in ("completed", "checked", "verified"):
                        if key in item and isinstance(item[key], bool):
                            status_found = True
                            total_checklist_items += 1

                            if item[key]:
                                completed_checklist_items += 1

                            break

                    if not status_found:
                        checklist_calculable = False
                        break

                if not checklist_calculable:
                    break

        if checklist_calculable and total_checklist_items > 0:
            checklist_completion_rate = round(
                completed_checklist_items / total_checklist_items * 100,
                2
            )

            checklist_note = (
                "Checklist completion rate calculated successfully."
            )
        else:
            checklist_completion_rate = None

            checklist_note = (
                "Checklist completion rate is unavailable because stored "
                "records do not contain valid completion status for every item."
            )

        return {
            "success": True,
            "total_setup_records": total_setup_records,
            "total_verification_attempts": total_verifications,
            "valid_verification_attempts": valid_verification_count,
            "verification_match_rate": verification_match_rate,
            "total_mismatches": total_mismatches,
            "machine_mismatch_counts": machine_mismatch_counts,
            "checklist_completion_rate": checklist_completion_rate,
            "checklist_note": checklist_note,
            "error": None
        }

    except Exception as e:
        return _get_empty_analytics(
            f"Analytics calculation error: {str(e)}"
        )


def get_demo_summary() -> dict:
    """Get MongoDB collection counts."""

    try:
        db = get_database()

        if db is None:
            return {
                "error": "Database connection unavailable."
            }

        return {
            "setup_records": db["setup_records"].count_documents({}),
            "verification_logs": db["verification_logs"].count_documents({})
        }

    except Exception as e:
        return {"error": str(e)}


def _get_empty_analytics(error_message: str) -> dict:
    """Return fallback analytics when database access fails."""

    return {
        "success": False,
        "total_setup_records": 0,
        "total_verification_attempts": 0,
        "valid_verification_attempts": 0,
        "verification_match_rate": None,
        "total_mismatches": 0,
        "machine_mismatch_counts": {},
        "checklist_completion_rate": None,
        "checklist_note": "No data available or error encountered.",
        "error": error_message
    }

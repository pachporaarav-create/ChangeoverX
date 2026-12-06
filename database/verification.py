
from datetime import datetime, timezone
from database.mongodb import get_database


def save_verification_attempt(
    machine_id: str,
    expected_tool_id: str,
    entered_tool_id: str,
    method: str = "manual"
) -> tuple[bool, str]:
    """
    Saves a tool verification attempt to MongoDB.

    Returns:
        tuple[bool, str]: Success status and inserted ID or error.
    """
    try:
        db = get_database()

        if db is None:
            return False, "Database connection could not be established."

        is_match = (
            expected_tool_id.strip().lower()
            == entered_tool_id.strip().lower()
        )

        record = {
            "machine_id": machine_id.strip(),
            "expected_tool_id": expected_tool_id.strip(),
            "entered_tool_id": entered_tool_id.strip(),
            "is_match": is_match,
            "method": method.strip(),
            "timestamp": datetime.now(timezone.utc)
        }

        result = db.verification_logs.insert_one(record)

        return True, str(result.inserted_id)

    except Exception as e:
        return False, f"Database error during verification save: {str(e)}"

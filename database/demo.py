from database.mongodb import get_database

def get_demo_summary():
    try:
        db = get_database()

        return {
            "setup_records": db["setup_records"].count_documents({}),
            "verification_logs": db["verification_logs"].count_documents({}),
        }

    except Exception as e:
        return {"error": str(e)}
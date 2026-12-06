from database.mongodb import get_database

def get_setup_history(machine: str = None, limit: int = 50) -> list:
    """
    Retrieves previous setup records from the setup_records collection.
    
    Args:
        machine (str, optional): Filter records by a specific machine identifier.
        limit (int): Maximum number of records to return (must be greater than 0).
        
    Returns:
        list: A list of setup record documents, or an empty list if none found or on error.
    """
    try:
        db = get_database()
        if db is None:
            print("Warning: Database connection unavailable for history retrieval.")
            return []
        
        # Validate limit to ensure it cannot be zero or negative
        if limit <= 0:
            limit = 50
            
        query = {}
        if machine and machine.strip():
            query["machine"] = machine.strip()
            
        # Fetch records sorted by created_at descending (newest first)
        cursor = db.setup_records.find(query).sort("created_at", -1).limit(limit)
        records = list(cursor)
        
        return records
        
    except Exception as e:
        print(f"Error retrieving setup history: {str(e)}")
        return []
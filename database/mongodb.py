

import os
import streamlit as st
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")

# Read MongoDB credentials from Streamlit Cloud Secrets if needed
if not MONGODB_URI:
    try:
        MONGODB_URI = st.secrets.get("MONGODB_URI")
    except Exception:
        MONGODB_URI = None


@st.cache_resource
def get_mongo_client():
    if not MONGODB_URI:
        raise RuntimeError("MONGODB_URI is not configured.")

    return MongoClient(
        MONGODB_URI,
        serverSelectionTimeoutMS=5000,
        connectTimeoutMS=5000,
        maxPoolSize=20
    )


def get_database():
    client = get_mongo_client()
    return client["changeoverx_db"]

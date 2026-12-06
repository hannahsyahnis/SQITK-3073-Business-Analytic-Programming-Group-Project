from pathlib import Path
import streamlit as st

DB_PATH = Path("database/retail.db")
DRIVE_FILE_ID = "1sXCob01rPeHYoB4gblYT19jOP4in2Fdj"


def ensure_db():
    """Download retail.db from Google Drive on first start if it is missing."""
    if DB_PATH.exists():
        return
    import gdown
    DB_PATH.parent.mkdir(exist_ok=True)
    with st.spinner("Downloading database (first start only)..."):
        gdown.download(id=DRIVE_FILE_ID, output=str(DB_PATH), quiet=True)
    if not DB_PATH.exists():
        st.error("Could not download the database.")
        st.stop()
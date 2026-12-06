
# ChangeoverX ⚙️
### Smart Industrial Machine Changeover Management

ChangeoverX is a digital decision-support platform designed to help manufacturing teams manage machine changeovers through structured checklists, tool verification, progress tracking, and supervisor approval.

## Problem
Manual machine changeovers can involve missed steps, incorrect tools, poor documentation, and delays.

## Solution
ChangeoverX provides:
- Machine-specific setup checklists
- Tool ID verification
- Incorrect tool mismatch detection
- Live setup progress tracking
- MongoDB setup records
- Supervisor approval workflow
- Operational analytics dashboard

## Technology Stack
- Python
- Streamlit
- MongoDB Atlas
- Pandas

## Architecture
Streamlit UI → Business Logic → MongoDB

## Run Locally
1. Install dependencies:
   pip install streamlit pymongo python-dotenv pandas

2. Configure MONGODB_URI in your local .env file.

3. Run:
   python -m streamlit run app.py

## Safety
ChangeoverX is a prototype decision-support system.
Digital verification does not replace physical inspection,
machine-specific safety procedures, or authorized approval.

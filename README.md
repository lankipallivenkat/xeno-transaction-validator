# ⚡ AI-Empowered Transaction Validator & Data Cleanser

A production-ready data readiness dashboard built with Python and Streamlit to validate, clean, and chunk incoming client transaction records automatically.

## 🚀 Key Features
* **Dynamic Country-Specific Validation:** Enforces strict phone number length constraints dynamically (e.g., India: 10 digits, Singapore: 8 digits).
* **Data Health Analytics Dashboard:** Real-time summary metrics detailing total rows processed, percentage of clean data, and flagged anomalies.
* **Smart Floating-Point & Phantom Row Cleanup:** Automatically accounts for Excel-to-CSV data conversion artifacts (like trailing `.0` on integers) and filters out empty spreadsheet rows.
* **Automated Data Chunking:** Automatically partitions large datasets into smaller, manageable chunks packaged as a downloadable `.zip` file to prevent destination system crashes.

## 🛠️ Tech Stack
* **Frontend/Backend:** Streamlit
* **Data Processing:** Pandas
* **File Operations:** Zipfile & IO

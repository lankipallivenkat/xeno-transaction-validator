import streamlit as pd_stream
import pandas as pd
import re
import math
import io
import zipfile

# Set up page configuration
pd_stream.set_page_config(
    page_title="Xeno AI - Smart Transaction Validator",
    page_icon="⚡",
    layout="wide"
)

# Custom Styling
pd_stream.markdown("""
    <style>
    .main-title { font-size: 38px; font-weight: bold; color: #1E3A8A; margin-bottom: 5px; }
    .subtitle { font-size: 16px; color: #4B5563; margin-bottom: 25px; }
    .metric-box { padding: 15px; background-color: #F3F4F6; border-radius: 8px; border-left: 5px solid #3B82F6; }
    </style>
""", unsafe_allow_html=True)

pd_stream.markdown('<div class="main-title">⚡ AI-Empowered Transaction Validator</div>', unsafe_allow_html=True)
pd_stream.markdown('<div class="subtitle">Enterprise data readiness platform with country-specific validation, formatting checks, and automated chunking.</div>', unsafe_allow_html=True)

# ----------------- VALIDATION FUNCTIONS -----------------
def validate_phone(phone, country_code):
    """Validates phone numbers based on country-specific rules, cleaning float formatting artifacts."""
    if pd.isna(phone):
        return False, ""
    
    phone_str = str(phone).strip()
    # FIX: Remove trailing .0 float formatting artifact from spreadsheet processors
    if phone_str.endswith('.0'):
        phone_str = phone_str[:-2]
        
    cleaned = re.sub(r'\D', '', phone_str) # Remove non-digits
    
    if country_code == "IN (India)":
        return len(cleaned) == 10, cleaned
    elif country_code == "SG (Singapore)":
        return len(cleaned) == 8, cleaned
    else: 
        return len(cleaned) >= 7 and len(cleaned) <= 15, cleaned

def validate_date(date_val):
    """Validates date formats, explicitly supporting Day-First layouts."""
    if pd.isna(date_val):
        return False
    try:
        # Added dayfirst=True to handle dates like 15-06-2025 perfectly
        pd.to_datetime(date_val, dayfirst=True)
        return True
    except:
        return False

# ----------------- SIDEBAR CONFIGURATION -----------------
pd_stream.sidebar.header("🛠️ Validation Rules Configuration")
country = pd_stream.sidebar.selectbox("Target Phone Country Rule", ["IN (India)", "SG (Singapore)"])
chunk_size = pd_stream.sidebar.number_input("Max Rows Per Chunk (File Splitting)", min_value=10, max_value=100000, value=1000)

# ----------------- MAIN DRIVER WORKFLOW -----------------
uploaded_file = pd_stream.file_uploader("Upload Transaction Dataset (CSV)", type=["csv"])

if uploaded_file is not None:
    # Read CSV
    df = pd.read_csv(uploaded_file)
    
    # FIX: Purge any completely empty phantom rows appended at the bottom of the dataset
    df = df.dropna(how='all')
    
    pd_stream.subheader("📋 Raw Data Preview")
    pd_stream.dataframe(df.head(5), use_container_width=True)
    
    # Check for required logical buckets
    columns_present = list(df.columns)
    pd_stream.sidebar.success(f"Detected {len(columns_present)} columns successfully.")

    # Process and Validate
    validated_rows = []
    error_logs = []
    
    # Identify key columns loosely based on common naming strings
    phone_col = next((col for col in df.columns if 'phone' in col.lower() or 'mobile' in col.lower()), None)
    date_col = next((col for col in df.columns if 'date' in col.lower() or 'time' in col.lower()), None)
    
    if not phone_col or not date_col:
        pd_stream.warning("⚠️ Could not automatically map Phone or Date columns. Please ensure your CSV contains headers similar to 'phone' and 'date'. Using first columns as fallback.")
        phone_col = df.columns[3] if len(df.columns) > 3 else df.columns[0]
        date_col = df.columns[5] if len(df.columns) > 5 else df.columns[0]

    # Clean loop
    clean_df = df.copy()
    status_flags = []
    reason_flags = []
    
    for idx, row in df.iterrows():
        is_valid = True
        reasons = []
        
        # Phone check
        p_valid, p_clean = validate_phone(row[phone_col], country)
        if not p_valid:
            is_valid = False
            reasons.append(f"Invalid phone length for {country}")
            
        # Date check
        d_valid = validate_date(row[date_col])
        if not d_valid:
            is_valid = False
            reasons.append("Invalid date format")
            
        # General integrity check (Empty primary keys/crucial data)
        if pd.isna(row.iloc[0]):
            is_valid = False
            reasons.append("Missing Record Identifier")

        if is_valid:
            status_flags.append("Valid")
            reason_flags.append("Passed all integrity checks")
        else:
            status_flags.append("Corrupted")
            reason_flags.append(", ".join(reasons))

    clean_df['Validation_Status'] = status_flags
    clean_df['Validation_Remarks'] = reason_flags
    
    # Filter out valid rows for the final clean output
    final_clean_df = clean_df[clean_df['Validation_Status'] == "Valid"].drop(columns=['Validation_Status', 'Validation_Remarks'])
    corrupted_df = clean_df[clean_df['Validation_Status'] == "Corrupted"]

    # ----------------- DASHBOARD METRICS -----------------
    pd_stream.subheader("📊 Data Quality Analytics")
    col1, col2, col3 = pd_stream.columns(3)
    
    total_records = len(df)
    valid_records = len(final_clean_df)
    corrupted_records = len(corrupted_df)
    
    with col1:
        pd_stream.markdown(f"<div class='metric-box'><b>Total Records Processed:</b><br><span style='font-size:24px;'>{total_records}</span></div>", unsafe_allow_html=True)
    with col2:
        # Calculate matching ratios safely
        ratio = round((valid_records / total_records) * 100, 2) if total_records > 0 else 0.0
        pd_stream.markdown(f"<div class='metric-box' style='border-left-color: #10B981;'><b>Clean Records:</b><br><span style='font-size:24px; color:#10B981;'>{valid_records} ({ratio}%)</span></div>", unsafe_allow_html=True)
    with col3:
        pd_stream.markdown(f"<div class='metric-box' style='border-left-color: #EF4444;'><b>Flagged/Corrupted Records:</b><br><span style='font-size:24px; color:#EF4444;'>{corrupted_records}</span></div>", unsafe_allow_html=True)

    # Show Corrupted Data if any
    if corrupted_records > 0:
        with pd_stream.expander("🔍 View Flagged Records and Anomalies"):
            pd_stream.dataframe(corrupted_df[[phone_col, date_col, 'Validation_Remarks']], use_container_width=True)

    # ----------------- EXPORT & CHUNKING SECTION -----------------
    pd_stream.subheader("📥 Export Cleaned Data")
    
    # If the clean data fits inside 1 chunk
    if len(final_clean_df) <= chunk_size:
        csv_buffer = io.StringIO()
        final_clean_df.to_csv(csv_buffer, index=False)
        pd_stream.download_button(
            label="Download Complete Validated CSV",
            data=csv_buffer.getvalue(),
            file_name="cleaned_transaction_data.csv",
            mime="text/csv"
        )
    else:
        # Automated splitting / chunking logic
        num_chunks = math.ceil(len(final_clean_df) / chunk_size)
        pd_stream.info(f"⚡ File chunking active: Large dataset split into {num_chunks} batches of up to {chunk_size} rows.")
        
        # Create a zip memory stream
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for i in range(num_chunks):
                start_row = i * chunk_size
                end_row = start_row + chunk_size
                chunk_df = final_clean_df.iloc[start_row:end_row]
                
                chunk_csv = chunk_df.to_csv(index=False)
                zip_file.writestr(f"cleaned_transactions_part_{i+1}.csv", chunk_csv)
        
        pd_stream.download_button(
            label="📦 Download Cleaned Data Chunks (.ZIP)",
            data=zip_buffer.getvalue(),
            file_name="cleaned_chunks.zip",
            mime="application/zip"
        )
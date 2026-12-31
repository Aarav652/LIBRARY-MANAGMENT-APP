import os
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime, time
import pytz
import streamlit as st
from fpdf import FPDF


@st.cache_resource
def get_worksheet():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    cred_path = os.path.join(base_dir, "credentials.json")

    scopes = [
        "".join(["https://", "www.", "googleapis.com", "/auth/spreadsheets"]),
        "".join(["https://", "www.", "googleapis.com", "/auth/drive"]),
    ]

    creds = Credentials.from_service_account_file(cred_path, scopes=scopes)
    client = gspread.authorize(creds)
    sheet = client.open("library_attendance").sheet1
    return sheet


work_sheet = get_worksheet()
ist = pytz.timezone("Asia/Kolkata")
now = datetime.now(ist)

base_dir = os.path.dirname(os.path.abspath(__file__))
reports_dir = os.path.join(base_dir, "reports")
os.makedirs(reports_dir, exist_ok=True)


# Exports all existing rows on the sheet to PDF and leaves only the header row
def export_and_clear_sheet(sheet, target_date_str, pdf_filepath):
    all_rows = sheet.get_all_values()
    if not all_rows:
        return None

    headers = all_rows[0]
    existing_rows = all_rows[1:]

    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, f"Library Attendance Report - {target_date_str}", ln=True, align="C")
    pdf.ln(5)

    col_width = 277 / len(headers)
    pdf.set_font("Helvetica", "B", 10)
    for col_name in headers:
        pdf.cell(col_width, 10, str(col_name), border=1, align="C")
    pdf.ln()

    pdf.set_font("Helvetica", "", 10)
    if not existing_rows:
        pdf.cell(277, 10, f"No entries recorded before 4:30 PM on {target_date_str}.", border=1, align="C")
        pdf.ln()
    else:
        for row in existing_rows:
            padded = (row + [""] * len(headers))[:len(headers)]
            for value in padded:
                pdf.cell(col_width, 10, str(value), border=1, align="C")
            pdf.ln()

    pdf.output(pdf_filepath)

    # Clear the entire sheet and restore ONLY the header row
    if existing_rows:
        sheet.clear()
        sheet.append_row(headers)


target_date_str = now.strftime("%Y-%m-%d")
pdf_path = os.path.join(reports_dir, f"Library_Report_{target_date_str}.pdf")

# Runs ONCE per day when the app is accessed at or after 4:30 PM
if now.time() >= 0 and not os.path.exists(pdf_path):
    export_and_clear_sheet(work_sheet, target_date_str, pdf_path)


st.title("📚 Library Entry & Exit Register")

with st.form("seat_entry_form", clear_on_submit=True):
    student_name = st.text_input("Student Name: ")
    seat_no = st.number_input("Enter Seat number: ", min_value=1, step=1)
    action = st.selectbox("Entry / Exit", ["Entry", "Exit"])
    shift = st.selectbox("Shift:", ["Morning", "Afternoon", "Evening"])
    submitted = st.form_submit_button("Submit Record", type="primary")

if submitted:
    if not student_name.strip() or not seat_no or not shift or not action:
        st.error("Please enter the details:")
    else:
        now = datetime.now(ist)
        current_time = now.strftime("%I:%M %p")
        current_date = now.strftime("%Y-%m-%d")

        if action == "Entry":
            data = [student_name.strip(), int(seat_no), current_time, "", shift, current_date]
        elif action == "Exit":
            data = [student_name.strip(), int(seat_no), "", current_time, shift, current_date]

        work_sheet.append_row(data)
        st.success(f"Saved! {student_name.strip()} ({action}) recorded at {current_time}.")


st.title("🔒 Owner Whole-Day PDF Download")
owner_password = "raushan"
enter_password = st.text_input("enter password to get pdf:", type="password")

if enter_password == owner_password:
    if os.path.exists(pdf_path):
        with open(pdf_path, "rb") as f:
            pdf = f.read()

        st.success(f"Report for **{target_date_str}** (up to 12:00 am) is ready!")
        st.download_button(
            label=f"📥 Download PDF ({target_date_str})",
            data=pdf,
            file_name=f"Library_Report_{target_date_str}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    else:
        st.info(f"Report for {target_date_str} will be generated automatically at 12:00 am.")
elif enter_password:
    st.error("Wrong password.")

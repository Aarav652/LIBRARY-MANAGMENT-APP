import os
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime, timedelta
import pytz
import streamlit as st
from fpdf import FPDF


@st.cache_resource
def get_worksheet():
    scopes = [
        "".join(["https://", "www.", "googleapis.com", "/auth/spreadsheets"]),
        "".join(["https://", "www.", "googleapis.com", "/auth/drive"]),
    ]

    base_dir = os.path.dirname(os.path.abspath(__file__))
    cred_path = os.path.join(base_dir, "credentials.json")

    if os.path.exists(cred_path):
        creds = Credentials.from_service_account_file(cred_path, scopes=scopes)
    else:
        creds = Credentials.from_service_account_info(
            dict(st.secrets["gcp_service_account"]), scopes=scopes
        )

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
def export_and_clear_sheet(sheet, report_date_str, pdf_filepath):
    all_rows = sheet.get_all_values()
    if not all_rows:
        return None

    headers = all_rows[0]
    existing_rows = all_rows[1:]

    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, f"Library Attendance Report - {report_date_str}", ln=True, align="C")
    pdf.ln(5)

    col_width = 277 / len(headers)
    pdf.set_font("Helvetica", "B", 10)
    for col_name in headers:
        pdf.cell(col_width, 10, str(col_name), border=1, align="C")
    pdf.ln()

    pdf.set_font("Helvetica", "", 10)
    if not existing_rows:
        pdf.cell(277, 10, f"No entries recorded on {report_date_str}.", border=1, align="C")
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


# At 12:00 AM (start of a new day), export the previous day's records and reset the sheet
yesterday_str = (now - timedelta(days=1)).strftime("%Y-%m-%d")
yesterday_pdf_path = os.path.join(reports_dir, f"Library_Report_{yesterday_str}.pdf")

# Runs ONCE after 12:00 AM when yesterday's PDF hasn't been created yet
if not os.path.exists(yesterday_pdf_path):
    export_and_clear_sheet(work_sheet, yesterday_str, yesterday_pdf_path)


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
    if os.path.exists(yesterday_pdf_path):
        with open(yesterday_pdf_path, "rb") as f:
            pdf = f.read()

        st.success(f"Whole-day report for **{yesterday_str}** is ready!")
        st.download_button(
            label=f"📥 Download PDF ({yesterday_str})",
            data=pdf,
            file_name=f"Library_Report_{yesterday_str}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    else:
        today_str = now.strftime("%Y-%m-%d")
        st.info(f"Report for {today_str} will be generated automatically at 12:00 AM.")
elif enter_password:
    st.error("Wrong password.")

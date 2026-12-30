import os
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime,timedelta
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
    return sheet  # <-- Bug 1 Fixed: Must return sheet!

work_sheet = get_worksheet()
ist = pytz.timezone("Asia/Kolkata")
now = datetime.now(ist)

st.title("📚 Library Entry & Exit Register")

with st.form('seat_entry_form', clear_on_submit=True):
    student_name = st.text_input('Student Name: ')
    seat_no = st.number_input('Enter Seat number: ', min_value=1, step=1)
    action = st.selectbox('Entry / Exit', ['Entry', 'Exit'])
    shift = st.selectbox("Shift:", ['Morning', 'Afternoon', 'Evening'])
    submitted = st.form_submit_button('Submit Record', type='primary')

if submitted:
    # Bug 2 Fixed: Only check if student_name is empty
    if not student_name.strip():
        st.error('Please enter the student name!')
    else:
        today_date = now.strftime("%Y-%m-%d")
        current_time = now.strftime("%I:%M %p")

        # Bug 3 Fixed: Save actual current_time and today_date
        if action == 'Entry':
            data = [student_name.strip(), int(seat_no), shift, today_date, current_time, '']
        else:
            data = [student_name.strip(), int(seat_no), shift, today_date, '', current_time]

        work_sheet.append_row(data)
        st.success(f"Saved! {student_name.strip()} ({action}) recorded at {current_time}.")




# 2. PDF Conversion Function
def convert_day_to_pdf(sheet, target_date_str):
    all_rows = sheet.get_all_values()
    if not all_rows:
        return None

    headers = all_rows[0]
    day_rows = [row for row in all_rows[1:] if target_date_str in [c.strip() for c in row]]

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
    if not day_rows:
        pdf.cell(277, 10, f"No entries recorded on {target_date_str}.", border=1, align="C")
        pdf.ln()
    else:
        for row in day_rows:
            padded = (row + [""] * len(headers))[:len(headers)]
            for value in padded:
                pdf.cell(col_width, 10, str(value), border=1, align="C")
            pdf.ln()

    return pdf.output(dest="S").encode("latin-1")



st.title("🔒 Owner Whole-Day PDF Download")
completed_date_str = (datetime.now(ist) - timedelta(days=1)).strftime("%Y-%m-%d")
owner_password='raushan'
enter_password=st.text_input('enter password to get pdf:',type='password')
# 2. Pass both arguments into the function
if enter_password==owner_password:
    if now.hour>=0:
        sheet=get_worksheet()
        pdf = convert_day_to_pdf(sheet, completed_date_str)

        if pdf:
            st.success(f"Whole-day report for **{completed_date_str}** is ready!")
            st.download_button(
                label=f"📥 Download Whole-Day PDF ({completed_date_str})",
                data=pdf,
                file_name=f"Library_Report_{completed_date_str}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
elif enter_password:
    st.error("Wrong password.")

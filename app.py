
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB = Path("rentals.db")
CSV_FILE = Path("Rental Example - Sheet1.csv")


# Create the database the first time the app runs
if not DB.exists():
    if not CSV_FILE.exists():
        st.error("CSV file not found. Place it in the same folder as app.py.")
        st.stop()

    df = pd.read_csv(CSV_FILE)

    # Clean up column names and student names
    df.columns = df.columns.str.strip()
    df["Student_Full_Name"] = df["Student_Full_Name"].str.strip()

    # Convert dates to a standard format
    df["Date"] = pd.to_datetime(
        df["Date"], format="%m-%d-%Y"
    ).dt.strftime("%Y-%m-%d")

    df["Return_Date"] = pd.to_datetime(
        df["Return_Date"], format="%m-%d-%Y"
    ).dt.strftime("%Y-%m-%d")

    conn = sqlite3.connect(DB)

    conn.execute("""
        CREATE TABLE rentals (
            rental_id INTEGER PRIMARY KEY AUTOINCREMENT,
            rental_date TEXT,
            equipment TEXT,
            student_name TEXT,
            student_id INTEGER,
            return_date TEXT,
            damaged TEXT
        )
    """)

    df = df.rename(columns={
    "Date": "rental_date",
    "Equipment": "equipment",
    "Student_Full_Name": "student_name",
    "Student_ID": "student_id",
    "Return_Date": "return_date",
    "Damaged?": "damaged"
})

df.to_sql("rentals", conn, if_exists="append", index=False)

conn.commit()
conn.close()


conn = sqlite3.connect(DB)

st.title("Equipment Rental Tracker")

# READ: Select a student and see their rental history

students = pd.read_sql_query(
    """
    SELECT DISTINCT student_name, student_id
    FROM rentals
    ORDER BY student_name
    """,
    conn
)

student_options = {
    f"{row.student_name} ({row.student_id})": row.student_id
    for row in students.itertuples()
}

selected_student = st.selectbox(
    "Select a student",
    list(student_options.keys())
)

student_id = student_options[selected_student]

history = pd.read_sql_query(
    """
    SELECT rental_date AS Date,
           equipment AS Equipment,
           student_name AS Student,
           student_id AS Student_ID,
           return_date AS Return_Date,
           damaged AS Damaged
    FROM rentals
    WHERE student_id = ?
    ORDER BY rental_date
    """,
    conn,
    params=(student_id,)
)

st.subheader("Rental History")
st.dataframe(history, hide_index=True)

# CREATE: Add a new equipment rental

st.subheader("Add a New Rental")

with st.form("add_rental"):

    rental_date = st.date_input("Rental Date")

    equipment = st.selectbox(
        "Equipment",
        ["Basketball", "Tennis Racket", "Football",
         "Volleyball", "Soccerball"]
    )

    student_name = st.text_input("Student Full Name")

    new_student_id = st.number_input(
        "Student ID",
        min_value=1,
        step=1
    )

    return_date = st.date_input("Return Date")

    damaged = st.selectbox(
        "Was the equipment damaged?",
        ["No", "Yes"]
    )

    if st.form_submit_button("Add Rental"):

        if student_name.strip() == "":
            st.error("Please enter a student name.")

        elif return_date < rental_date:
            st.error("Return date cannot be before rental date.")

        else:
            conn.execute(
                """
                INSERT INTO rentals
                (rental_date, equipment, student_name,
                 student_id, return_date, damaged)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    str(rental_date),
                    equipment,
                    student_name.strip(),
                    new_student_id,
                    str(return_date),
                    damaged
                )
            )

            conn.commit()
            st.success("Rental successfully added!")
            st.rerun()

conn.close()

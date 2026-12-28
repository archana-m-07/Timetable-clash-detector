import pandas as pd
import os

ROWS = [
    # Day, Start, End, Subject, Faculty, Room, Class
    # --- Room clash: R1 double-booked Monday 09:00-11:00 ---
    ["Monday", "09:00", "11:00", "Data Structures", "Dr. Smith", "R101", "CS-A"],
    ["Monday", "09:00", "11:00", "Discrete Math", "Dr. Adams", "R101", "CS-B"],
    # --- Faculty clash: Dr. Lee double-booked Monday 11:00-13:00 ---
    ["Monday", "11:00", "13:00", "Operating Systems", "Dr. Lee", "R102", "CS-A"],
    ["Monday", "11:00", "12:30", "Networks", "Dr. Lee", "R103", "ECE-A"],
    # --- Partial overlap: room R104 overbooked Monday 14:00-16:00 vs 15:00-17:00 ---
    ["Monday", "14:00", "16:00", "Databases", "Dr. Nair", "R104", "CS-A"],
    ["Monday", "15:00", "17:00", "Operating Systems Lab", "Dr. Bose", "R104", "CS-B"],

    # --- Tuesday: faculty clash Dr. Smith 10:00-12:00 vs 11:00-13:00 ---
    ["Tuesday", "10:00", "12:00", "Software Eng", "Dr. Smith", "R201", "CS-A"],
    ["Tuesday", "11:00", "13:00", "DBMS", "Dr. Smith", "R202", "CS-B"],

    # --- Wednesday: clean (no clashes) ---
    ["Wednesday", "09:00", "11:00", "Compiler Design", "Dr. Rao", "R301", "CS-A"],
    ["Wednesday", "11:00", "13:00", "AI", "Dr. Iyer", "R302", "CS-B"],
    ["Wednesday", "14:00", "16:00", "Web Dev", "Dr. Mehta", "R303", "ECE-A"],

    # --- Thursday: room clash R201 09:00-11:00 & 10:00-12:00 ---
    ["Thursday", "09:00", "11:00", "Machine Learning", "Dr. Nair", "R201", "CS-A"],
    ["Thursday", "10:00", "12:00", "Big Data", "Dr. Rao", "R201", "CS-B"],

    # --- Friday: clean (no clashes) ---
    ["Friday", "09:00", "11:00", "Project Work", "Dr. Bose", "R401", "CS-A"],
    ["Friday", "11:00", "13:00", "Seminar", "Dr. Iyer", "R402", "CS-B"],
]

COLUMNS = ["Day", "Time / Start Time", "End Time", "Subject", "Faculty Name", "Room Number", "Class / Department"]


def main():
    df = pd.DataFrame(ROWS, columns=COLUMNS)
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "sample_timetable.xlsx")
    df.to_excel(path, index=False)
    print(f"Sample timetable written to: {path}")
    print(f"Rows: {len(df)}")


if __name__ == "__main__":
    main()

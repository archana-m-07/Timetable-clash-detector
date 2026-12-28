import os
import re
from datetime import datetime

import pandas as pd


def _normalise(s):
    """Normalise a header / value for matching."""
    if pd.isna(s):
        return ""
    return str(s).strip().lower().replace("_", " ").replace("-", " ")


class ColumnMapper:
    """Maps raw spreadsheet columns to canonical field names.

    We support several common naming conventions (e.g. 'Time',
    'StartTime', 'Day', 'Room No', 'Faculty', 'Class'...).
    """

    DAY_KEYS = ["day", "days", "weekday"]
    START_KEYS = ["start time", "start", "starttime", "time start", "begin time", "from"]
    END_KEYS = ["end time", "end", "endtime", "time end", "finish time", "to", "until"]
    SUBJECT_KEYS = ["subject", "course", "course name", "module", "topic"]
    FACULTY_KEYS = ["faculty", "faculty name", "instructor", "teacher", "lecturer", "staff", "professor"]
    ROOM_KEYS = ["room", "room no", "room number", "room name", "venue", "classroom", "lab"]
    CLASS_KEYS = ["class", "department", "batch", "section", "group", "program", "class department"]

    @classmethod
    def map_columns(cls, columns):
        """Return a dict {canonical_field: actual_column} for found columns."""
        found = {"day": None, "start_time": None, "end_time": None,
                 "subject": None, "faculty": None, "room": None, "class_": None}
        norm_cols = {_normalise(c): c for c in columns}

        def lookup(keys):
            for k in keys:
                if k in norm_cols:
                    return norm_cols[k]
            # loose substring match
            for k in keys:
                for nk, actual in norm_cols.items():
                    if k in nk:
                        return actual
            return None

        found["day"] = lookup(cls.DAY_KEYS)
        found["start_time"] = lookup(cls.START_KEYS)
        found["end_time"] = lookup(cls.END_KEYS)
        found["subject"] = lookup(cls.SUBJECT_KEYS)
        found["faculty"] = lookup(cls.FACULTY_KEYS)
        found["room"] = lookup(cls.ROOM_KEYS)
        found["class_"] = lookup(cls.CLASS_KEYS)
        return found


def _parse_time(value):
    """Parse a time value into minutes since midnight (int) or None."""
    if pd.isna(value):
        return None
    s = str(value).strip()
    if not s:
        return None

    # Excel datetime cell -> hour/minute
    if isinstance(value, (datetime, pd.Timestamp)):
        return value.hour * 60 + value.minute

    # Serial number (Excel time fraction) -> interpret as fraction of a day
    try:
        f = float(s)
    except ValueError:
        f = None
    if f is not None and 0 <= f <= 24:
        whole, frac = divmod(f, 1)
        return int(whole * 60 + frac * 60)

    # Text patterns: 9:00, 09:00 AM, 9.30, 9am, 2 pm
    s_low = s.lower()
    am_pm = None
    if "am" in s_low:
        am_pm = "am"
        s_low = s_low.replace("am", "")
    elif "pm" in s_low:
        am_pm = "pm"
        s_low = s_low.replace("pm", "")

    m = re.search(r"(\d{1,2})[:.]?(\d{0,2})", s_low)
    if not m:
        return None
    hour = int(m.group(1))
    minute = int(m.group(2)) if m.group(2) else 0

    if am_pm == "pm" and hour != 12:
        hour += 12
    elif am_pm == "am" and hour == 12:
        hour = 0
    elif am_pm is None and hour == 24:
        hour = 0

    if hour > 23 or minute > 59:
        return None
    return hour * 60 + minute


def read_timetable(filepath, sheet=0):
    """Read an Excel timetable into a clean DataFrame.

    Returns a DataFrame with normalised columns:
        day, start_time, end_time, subject, faculty, room, class_
    where times are integers (minutes since midnight).
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Timetable file not found: {filepath}")
    if not filepath.lower().endswith((".xlsx", ".xls")):
        raise ValueError("Only .xlsx and .xls Excel files are supported.")

    df = pd.read_excel(filepath, sheet_name=sheet)
    if df.empty:
        raise ValueError("Timetable is empty.")

    mapping = ColumnMapper.map_columns(df.columns)
    missing = [f for f, c in mapping.items() if c is None]
    if missing:
        raise ValueError(
            f"Could not find required columns: {', '.join(missing)}. "
            f"Found columns: {list(df.columns)}"
        )

    # Build a clean dataframe using the mapped column names.
    out = pd.DataFrame()
    out["day"] = df[mapping["day"]].apply(lambda v: str(v).strip())
    out["start_time"] = df[mapping["start_time"]].apply(_parse_time)
    out["end_time"] = df[mapping["end_time"]].apply(_parse_time)
    out["subject"] = df[mapping["subject"]].fillna("").astype(str).str.strip()
    out["faculty"] = df[mapping["faculty"]].fillna("").astype(str).str.strip()
    out["room"] = df[mapping["room"]].fillna("").astype(str).str.strip()
    out["class_"] = df[mapping["class_"]].fillna("").astype(str).str.strip()

    # Drop rows missing essential scheduling data.
    out = out.dropna(subset=["start_time", "end_time"])
    out = out[out["day"].ne("")]
    if out.empty:
        raise ValueError("No valid timetable rows found after cleaning.")

    out = out.reset_index(drop=True)
    return out

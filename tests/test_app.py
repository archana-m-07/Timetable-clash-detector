import os
import sys
import unittest

import pandas as pd

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)

from clash_detector import detect_clashes
from slot_finder import find_alternative_slots
from report_generator import build_report, export_txt, export_csv
from timetable_reader import read_timetable, _parse_time, ColumnMapper

SAMPLE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "sample_timetable.xlsx")


def make_df(rows):
    cols = ["day", "start_time", "end_time", "subject", "faculty", "room", "class_"]
    return pd.DataFrame(rows, columns=cols)


class TestTimeParsing(unittest.TestCase):
    def test_text(self):
        self.assertEqual(_parse_time("09:00"), 540)
        self.assertEqual(_parse_time("2 PM"), 14 * 60)
        self.assertEqual(_parse_time("9am"), 9 * 60)
        self.assertEqual(_parse_time("12:30"), 750)
        self.assertEqual(_parse_time("11:00"), 660)

    def test_bad(self):
        self.assertIsNone(_parse_time(""))
        self.assertIsNone(_parse_time("not a time"))


class TestColumnMapping(unittest.TestCase):
    def test_headers(self):
        cols = ["Day", "Time / Start Time", "End Time", "Subject", "Faculty Name", "Room Number", "Class / Department"]
        m = ColumnMapper.map_columns(cols)
        self.assertEqual(m["day"], "Day")
        self.assertEqual(m["start_time"], "Time / Start Time")
        self.assertEqual(m["end_time"], "End Time")
        self.assertEqual(m["faculty"], "Faculty Name")
        self.assertEqual(m["room"], "Room Number")
        self.assertEqual(m["class_"], "Class / Department")


class TestReader(unittest.TestCase):
    def test_sample(self):
        df = read_timetable(SAMPLE)
        self.assertEqual(len(df), 15)
        self.assertIn("day", df.columns)
        self.assertIn("room", df.columns)

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            read_timetable("does_not_exist.xlsx")


class TestClashDetection(unittest.TestCase):
    def test_exact_overlap(self):
        df = make_df([["Monday", 540, 660, "A", "F1", "R1", "C1"], ["Monday", 540, 660, "B", "F2", "R1", "C2"]])
        c = detect_clashes(df)
        self.assertEqual(len(c["room_clashes"]), 1)
        self.assertEqual(len(c["faculty_clashes"]), 0)

    def test_partial_overlap(self):
        df = make_df([["Monday", 540, 660, "A", "F1", "R1", "C1"], ["Monday", 600, 720, "B", "F2", "R1", "C2"]])
        c = detect_clashes(df)
        self.assertEqual(len(c["room_clashes"]), 1)

    def test_non_overlap_no_clash(self):
        df = make_df([["Monday", 540, 660, "A", "F1", "R1", "C1"], ["Monday", 660, 780, "B", "F2", "R1", "C2"]])
        c = detect_clashes(df)
        self.assertEqual(len(c["room_clashes"]), 0)

    def test_different_days_no_clash(self):
        df = make_df([["Monday", 540, 660, "A", "F1", "R1", "C1"], ["Tuesday", 540, 660, "B", "F2", "R1", "C1"]])
        c = detect_clashes(df)
        self.assertEqual(len(c["room_clashes"]), 0)

    def test_faculty_clash(self):
        df = make_df([["Monday", 540, 660, "A", "F1", "R1", "C1"], ["Monday", 600, 720, "B", "F1", "R2", "C2"]])
        c = detect_clashes(df)
        self.assertEqual(len(c["faculty_clashes"]), 1)
        self.assertEqual(len(c["room_clashes"]), 0)

    def test_multiple_class_single_group(self):
        df = make_df([["Monday", 540, 660, "A", "F1", "R1", "C1"], ["Monday", 570, 690, "B", "F2", "R1", "C2"], ["Monday", 600, 720, "C", "F3", "R1", "C3"]])
        c = detect_clashes(df)
        self.assertEqual(len(c["room_clashes"]), 1)

    def test_sample_clashes(self):
        c = detect_clashes(read_timetable(SAMPLE))
        self.assertEqual(len(c["room_clashes"]), 3)
        self.assertEqual(len(c["faculty_clashes"]), 2)


class TestSlotFinder(unittest.TestCase):
    def test_sample_suggestions_are_free(self):
        df = read_timetable(SAMPLE)
        c = detect_clashes(df)
        for clash in c["room_clashes"] + c["faculty_clashes"]:
            slots = find_alternative_slots(clash, df)
            self.assertTrue(slots, "expected at least one free slot")
            for s in slots:
                start, end = s["start_min"], s["end_min"]
                room, fac = s["rooms"][0], s["faculty"][0]
                day = s["day"].lower()
                free = True
                for r in df.itertuples():
                    if r.day.strip().lower() != day:
                        continue
                    if r.start_time is None or r.end_time is None:
                        continue
                    overlap = start < r.end_time and r.start_time < end
                    if overlap and (r.room.strip() == room or (fac and r.faculty.strip() == fac)):
                        free = False
                        break
                self.assertTrue(free, f"suggested slot {s} creates a clash")


class TestReports(unittest.TestCase):
    def test_report_generation(self):
        df = read_timetable(SAMPLE)
        c = detect_clashes(df)
        all_clashes = c["room_clashes"] + c["faculty_clashes"]
        enhanced = [{"clash": x, "slots": find_alternative_slots(x, df), "source": "rule", "explanation": "test"} for x in all_clashes]
        report = build_report(enhanced, total_rows=len(df))
        self.assertEqual(report["summary"]["total_room_clashes"], 3)
        self.assertEqual(report["summary"]["total_faculty_clashes"], 2)
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(os.path.exists(export_txt(report, d)))
            self.assertTrue(os.path.exists(export_csv(report, d)))


if __name__ == "__main__":
    unittest.main()

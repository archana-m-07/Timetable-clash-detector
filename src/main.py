import argparse
import os
import sys

from dotenv import load_dotenv

load_dotenv()

from timetable_reader import read_timetable
from clash_detector import detect_clashes
from ai_suggestions import enhance_suggestions
from report_generator import build_report, export_txt, export_csv


DEFAULT_DATA = os.path.join("data", "sample_timetable.xlsx")
DEFAULT_OUT = "reports"


def main():
    parser = argparse.ArgumentParser(
        prog="timetable-clash-detector",
        description="Detect room/faculty timetable clashes and suggest conflict-free slots.",
    )
    parser.add_argument(
        "-f", "--file", default=DEFAULT_DATA,
        help=f"Path to the Excel timetable (.xlsx/.xls). Default: {DEFAULT_DATA}",
    )
    parser.add_argument(
        "-o", "--outdir", default=DEFAULT_OUT,
        help=f"Directory for the generated reports. Default: {DEFAULT_OUT}",
    )
    args = parser.parse_args()

    try:
        df = read_timetable(args.file)
    except (FileNotFoundError, ValueError) as exc:
        print(f"[ERROR] Could not read timetable: {exc}")
        sys.exit(1)

    print(f"[OK] Read {len(df)} timetable entries from {args.file}")

    clashes = detect_clashes(df)
    room_clashes = clashes["room_clashes"]
    faculty_clashes = clashes["faculty_clashes"]

    print(f"[OK] Detected {len(room_clashes)} room clash(es) and "
          f"{len(faculty_clashes)} faculty clash(es).")

    # Combined list (report marks type separately).
    all_clashes = room_clashes + faculty_clashes
    enhanced = enhance_suggestions(all_clashes, df) if all_clashes else []

    report = build_report(enhanced, total_rows=len(df))

    txt_path = export_txt(report, args.outdir)
    csv_path = export_csv(report, args.outdir)

    print(f"[OK] Report written to:")
    print(f"      {txt_path}")
    print(f"      {csv_path}")

    _print_summary(report)


def _print_summary(report):
    s = report["summary"]
    print()
    print("=" * 60)
    print("                       CLASH SUMMARY")
    print("=" * 60)
    print(f"  Classes analysed      : {s['total_classes_analysed']}")
    print(f"  Classes involved      : {s['total_classes_involved']}")
    print(f"  Room clashes          : {s['total_room_clashes']}")
    print(f"  Faculty clashes       : {s['total_faculty_clashes']}")
    print(f"  Total clashes         : {s['total_clashes']}")
    print("=" * 60)
    if report["conflicts"]:
        for c in report["conflicts"]:
            print(f"[!] {c['type']} clash: {c['shared']} on {c['day']} "
                  f"{c['time']} -> {c['status']}")
    else:
        print("[OK] No clashes found. Timetable is clean.")
    print("=" * 60)


if __name__ == "__main__":
    main()

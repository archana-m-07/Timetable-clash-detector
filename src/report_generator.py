import os
import csv
from datetime import datetime


def _fmt(minutes):
    h, m = divmod(int(minutes), 60)
    return f"{h:02d}:{m:02d}"


def _build_summary(enhanced):
    total_room = sum(1 for e in enhanced if e["clash"]["kind"] == "room")
    total_faculty = sum(1 for e in enhanced if e["clash"]["kind"] == "faculty")
    total_classes = set()
    for e in enhanced:
        for c in e["clash"]["affected"]:
            total_classes.add(c["class"])
    return {
        "total_clashes": len(enhanced),
        "total_room_clashes": total_room,
        "total_faculty_clashes": total_faculty,
        "total_classes_involved": len(total_classes),
    }


def _conflict_status(clash, slots):
    if slots:
        return "SUGGESTION FOUND"
    return "NO ALTERNATIVE"


def build_report(enhanced, total_rows):
    """Build a report dict with summary, conflicts and suggested slots."""
    summary = _build_summary(enhanced)
    summary["total_classes_analysed"] = total_rows

    conflicts = []
    for e in enhanced:
        clash = e["clash"]
        status = _conflict_status(clash, e["slots"])
        conflicts.append({
            "type": "Room" if clash["kind"] == "room" else "Faculty",
            "day": clash["day"],
            "time": f"{clash['start']}-{clash['end']}",
            "shared": clash["shared"],
            "affected": "; ".join(
                f"{c['class']} ({c['subject']}) {c['start']}-{c['end']}"
                for c in clash["affected"]
            ),
            "suggested_slots": "; ".join(
                f"{s['day']} {s['start']}-{s['end']} (room {s['rooms'][0]})"
                for s in e["slots"]
            ) or "None",
            "explanation": e["explanation"],
            "source": e["source"],
            "status": status,
        })

    return {"summary": summary, "conflicts": conflicts}


def export_txt(report, output_dir):
    """Write a readable TXT report."""
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, "clash_report.txt")
    lines = []
    lines.append("=" * 70)
    lines.append("                  TIMETABLE CLASH DETECTOR REPORT")
    lines.append("=" * 70)
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("")
    s = report["summary"]
    lines.append("SUMMARY")
    lines.append("-------")
    lines.append(f"  Total classes analysed   : {s['total_classes_analysed']}")
    lines.append(f"  Classes involved         : {s['total_classes_involved']}")
    lines.append(f"  Total room clashes       : {s['total_room_clashes']}")
    lines.append(f"  Total faculty clashes    : {s['total_faculty_clashes']}")
    lines.append(f"  Total clashes detected   : {s['total_clashes']}")
    lines.append("")

    if not report["conflicts"]:
        lines.append("No clashes detected. The timetable is conflict-free.")
    else:
        for idx, c in enumerate(report["conflicts"], 1):
            lines.append("-" * 70)
            lines.append(f"#{idx} {c['type'].upper()} CLASH")
            lines.append(f"   Day        : {c['day']}")
            lines.append(f"   Time       : {c['time']}")
            lines.append(f"   Shared {c['type'].lower()}: {c['shared']}")
            lines.append(f"   Affected   : {c['affected']}")
            lines.append(f"   Suggestions: {c['suggested_slots']}")
            lines.append(f"   Status     : {c['status']}")
            lines.append(f"   Explanation: {c['explanation']}")
            lines.append(f"   (source    : {c['source']})")
            lines.append("")

    lines.append("=" * 70)
    lines.append("End of report")
    lines.append("=" * 70)

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


def export_csv(report, output_dir):
    """Write a CSV report."""
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, "clash_report.csv")
    headers = ["type", "day", "time", "shared", "affected", "suggested_slots",
               "status", "source", "explanation"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for c in report["conflicts"]:
            writer.writerow({k: c.get(k, "") for k in headers})
    return path

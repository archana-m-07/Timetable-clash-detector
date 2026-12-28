SLOT_MIN = 55

_CANDIDATE_WINDOWS = [
    (8 * 60, 11 * 60),
    (11 * 60, 14 * 60),
    (14 * 60, 17 * 60),
    (9 * 60, 12 * 60),
    (10 * 60, 13 * 60),
    (12 * 60, 15 * 60),
    (13 * 60, 16 * 60),
]

_WORKING_DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday"]


def _times_overlap(a_start, a_end, b_start, b_end):
    return a_start < b_end and b_start < a_end


def _free(day, start, end, faculty, room, df):
    day_l = day.strip().lower()
    for r in df.itertuples():
        if r.day.strip().lower() != day_l:
            continue
        if r.start_time is None or r.end_time is None:
            continue
        if r.room.strip() == room and _times_overlap(start, end, r.start_time, r.end_time):
            return False
        if faculty and r.faculty.strip() == faculty and _times_overlap(start, end, r.start_time, r.end_time):
            return False
    return True


def _fmt(minutes):
    h, m = divmod(int(minutes), 60)
    return f"{h:02d}:{m:02d}"


def _day_rank(day):
    day = day.strip().lower()
    for idx, d in enumerate(_WORKING_DAYS):
        if d in day or day in d:
            return idx
    return len(_WORKING_DAYS)


def find_alternative_slots(clash, df):
    affected = clash["affected"]
    faculty_needed = sorted({c["faculty"] for c in affected if c.get("faculty")})
    room_needed = sorted({c["room"] for c in affected if c.get("room")})
    clash_day = clash["day"].strip().lower()
    clash_start = clash["start_min"]
    clash_end = clash["end_min"]

    suggestions = []
    seen = set()

    def add(day_name, start_min, end_min, fac, room):
        key = (day_name, start_min, end_min)
        if key in seen:
            return
        seen.add(key)
        suggestions.append({
            "day": day_name,
            "start": _fmt(start_min),
            "end": _fmt(end_min),
            "start_min": start_min,
            "end_min": end_min,
            "duration": end_min - start_min,
            "rooms": [room],
            "faculty": [fac],
            "reason": f"Room {room} and faculty {fac} are free",
        })

    for items in _gather(clash_day, clash_start, clash_end, faculty_needed, room_needed, df, same_day=True):
        add(clash_day.title(), items[2], items[3], items[0], items[1])

    if len(suggestions) < 4:
        for day in sorted(_WORKING_DAYS, key=_day_rank):
            if day == clash_day:
                continue
            for items in _gather(day, clash_start, clash_end, faculty_needed, room_needed, df, same_day=False):
                add(day.title(), items[2], items[3], items[0], items[1])
                if len(suggestions) >= 4:
                    break
            if len(suggestions) >= 4:
                break

    return suggestions[:4]


def _gather(day, clash_start, clash_end, faculty_needed, room_needed, df, same_day):
    windows = list(_CANDIDATE_WINDOWS)
    if same_day:
        windows.append((max(0, clash_start - 120), clash_start))
        windows.append((clash_end, min(24 * 60, clash_end + 120)))
    results = []
    seen_windows = set()
    for (s, e) in windows:
        if e - s < SLOT_MIN:
            continue
        if (s, e) in seen_windows:
            continue
        seen_windows.add((s, e))
        for fac in faculty_needed or [""]:
            for room in room_needed:
                if _free(day, s, e, fac, room, df):
                    results.append((fac, room, s, e))
    if same_day:
        results.sort(key=lambda c: (abs(c[2] - clash_start), c[2]))
    else:
        results.sort(key=lambda c: c[2])
    return results

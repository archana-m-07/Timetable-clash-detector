def _times_overlap(a_start, a_end, b_start, b_end):
    """Return True if two [start, end) intervals overlap.

    Intervals are half-open: a class ending at 10:00 and another starting
    at 10:00 do NOT overlap. Handles exact and partial overlaps.
    """
    return a_start < b_end and b_start < a_end


def detect_clashes(df):
    """Detect room and faculty clashes in the timetable DataFrame.

    df must contain columns: day, start_time, end_time, subject, faculty,
    room, class_.

    Returns a dict:
        {
          "room_clashes": [ {..conflict dict..}, ... ],
          "faculty_clashes": [ {..conflict dict..}, ... ]
        }
    Each conflict dict lists affected classes and the shared day/time.
    """
    rows = df.to_dict("records")

    # Group indices by (day, room) and (day, faculty) for overlap checks.
    from collections import defaultdict
    room_groups = defaultdict(list)
    faculty_groups = defaultdict(list)
    for i, r in enumerate(rows):
        day = r["day"].strip().lower()
        room = r["room"].strip()
        faculty = r["faculty"].strip()
        if room:
            room_groups[(day, room)].append(i)
        if faculty:
            faculty_groups[(day, faculty)].append(i)

    room_clashes = _find_overlap_clashes(rows, room_groups, "room")
    faculty_clashes = _find_overlap_clashes(rows, faculty_groups, "faculty")
    return {"room_clashes": room_clashes, "faculty_clashes": faculty_clashes}


def _find_overlap_clashes(rows, groups, kind):
    """Scan each group of indices for overlapping time intervals.

    Uses a clique-building approach per overlap-connected component so that
    each group of mutually/transitively overlapping classes is reported once
    (no duplicated conflicts), regardless of how many pairwise overlaps exist.
    """
    clashes = []
    seen = set()
    for (day, key), indices in groups.items():
        # Only consider groups with 2+ entries.
        if len(indices) < 2:
            continue

        # Build connected components where two classes are connected if they
        # overlap in time (transitive overlap).
        n = len(indices)
        parent = list(range(n))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        for a in range(n):
            ia = indices[a]
            for b in range(a + 1, n):
                ib = indices[b]
                if _times_overlap(rows[ia]["start_time"], rows[ia]["end_time"],
                                 rows[ib]["start_time"], rows[ib]["end_time"]):
                    union(a, b)

        comps = {}
        for a in range(n):
            comps.setdefault(find(a), []).append(indices[a])

        for comp in comps.values():
            if len(comp) < 2:
                continue
            comp = sorted(comp)
            first_key = tuple(comp)
            if first_key in seen:
                continue
            seen.add(first_key)
            classes = [rows[i] for i in comp]
            conflict = _make_conflict(classes, kind)
            conflicts_count = _pairwise_overlap_count(classes)
            conflict["overflow_count"] = conflicts_count
            clashes.append(conflict)
    return clashes


def _pairwise_overlap_count(classes):
    """Count number of pairwise overlapping combinations in a group."""
    cnt = 0
    for i in range(len(classes)):
        for j in range(i + 1, len(classes)):
            a, b = classes[i], classes[j]
            if _times_overlap(a["start_time"], a["end_time"], b["start_time"], b["end_time"]):
                cnt += 1
    return cnt


def _fmt_hms(minutes):
    """Format minutes-since-midnight to 'HH:MM'."""
    h, m = divmod(int(minutes), 60)
    return f"{h:02d}:{m:02d}"


def _make_conflict(classes, kind):
    """Build a human-readable conflict dict from the group of classes."""
    by_time_start = sorted(classes, key=lambda c: c["start_time"])
    start = min(c["start_time"] for c in classes)
    end = max(c["end_time"] for c in classes)
    day = classes[0]["day"]
    shared_key = classes[0]["room"] if kind == "room" else classes[0]["faculty"]

    affected = []
    for c in by_time_start:
        affected.append({
            "class": c["class_"],
            "subject": c["subject"],
            "faculty": c["faculty"],
            "room": c["room"],
            "start": _fmt_hms(c["start_time"]),
            "end": _fmt_hms(c["end_time"]),
        })

    return {
        "type": f"{kind}_clash",
        "kind": kind,
        "day": day,
        "start": _fmt_hms(start),
        "end": _fmt_hms(end),
        "start_min": start,
        "end_min": end,
        "shared": shared_key,
        "affected": affected,
    }

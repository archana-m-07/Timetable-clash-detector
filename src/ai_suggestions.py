import os

import requests
from dotenv import load_dotenv

from slot_finder import find_alternative_slots

load_dotenv()


def _fmt_time(minutes):
    h, m = divmod(int(minutes), 60)
    return f"{h:02d}:{m:02d}"


def _rule_based_explanation(clash, slots, available):
    """Build a human-readable explanation without calling any API."""
    kind = "room" if clash["kind"] == "room" else "faculty"
    shared = clash["shared"]
    lines = []
    lines.append(
        f"This is a {kind} clash on {clash['day']} for '{shared}' at "
        f"{clash['start']}-{clash['end']}."
    )
    for c in clash["affected"]:
        lines.append(
            f"  - {c['class']} / {c['subject']} ({c['faculty']}, room {c['room']}) "
            f"{c['start']}-{c['end']}"
        )
    if slots and available:
        best = slots[0]
        lines.append(
            f"Recommended fix: move to {best['day']} {best['start']}-{best['end']} "
            f"(room {best['rooms'][0]}, {best['faculty'][0]}) — this slot is "
            f"conflict-free."
        )
        if len(slots) > 1:
            lines.append("Other verified free slots:")
            for s in slots[1:3]:
                lines.append(f"  - {s['day']} {s['start']}-{s['end']} (room {s['rooms'][0]})")
    elif slots:
        lines.append("Free slots exist but were auto-validated only; please review.")
    else:
        lines.append("No conflict-free alternative slot was found on any working day.")
    return "\n".join(lines)


def _build_prompt(clash, slots):
    affected = "; ".join(
        f"{c['class']} ({c['subject']}, {c['faculty']}, room {c['room']}, "
        f"{c['start']}-{c['end']})"
        for c in clash["affected"]
    )
    slot_list = "; ".join(
        f"{s['day']} {s['start']}-{s['end']}, room {s['rooms'][0]}"
        for s in slots[:3]
    ) if slots else "none"
    return (
        "You are an expert academic timetable scheduler. The timetable has this "
        f"{clash['kind']} clash on {clash['day']} ({clash['start']}-{clash['end']}) "
        f"for '{clash['shared']}'. Affected classes: {affected}. "
        f"Pre-computed conflict-free alternative slots are: {slot_list}. "
        "Explain in 2-3 short sentences which slot to choose and why it is "
        "conflict-free, considering both room and faculty availability. "
        "Keep it concise and actionable."
    )


def _call_ai(prompt):
    """Call a lightweight OpenAI-compatible chat API."""
    api_key = os.getenv("AI_API_KEY")
    api_url = os.getenv("AI_API_URL", "https://openrouter.ai/api/v1")
    model = os.getenv("AI_MODEL", "openai/gpt-4o-mini")

    if not api_key or api_key == "your_api_key_here":
        return None, "AI_API_KEY not configured."

    endpoint = api_url.rstrip("/") + "/chat/completions"
    try:
        resp = requests.post(
            endpoint,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": "You are a concise academic scheduling assistant."},
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": 200,
                "temperature": 0.2,
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip(), None
    except Exception as exc:  # network, auth, rate-limit, parse errors -> fallback
        return None, str(exc)


def enhance_suggestions(clashes, df):
    """For each clash, compute conflict-free slots and add an explanation.

    Returns a list of dicts:
        { "clash": <clash>, "slots": [...], "explanation": str, "source": "ai"|"rule" }
    The AI is used only to paraphrase the explanation for the suggested fixes.
    Deterministic validation of slots is always done via `find_alternative_slots`.
    """
    results = []
    for clash in clashes:
        slots = find_alternative_slots(clash, df)
        explanation, err = _call_ai(_build_prompt(clash, slots))
        if explanation:
            results.append({"clash": clash, "slots": slots,
                            "explanation": explanation, "source": "ai"})
        else:
            explanation = _rule_based_explanation(clash, slots,
                                                  available=bool(slots))
            results.append({"clash": clash, "slots": slots,
                            "explanation": explanation, "source": "rule"})
    return results

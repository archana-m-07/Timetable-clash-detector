# Timetable Clash Detector

A Python + AI application that reads a department timetable spreadsheet, detects
room and faculty scheduling clashes, suggests conflict-free alternative slots,
and generates a short clash report (TXT + CSV).

## Features

- Reads Excel timetables (`.xlsx` / `.xls`) using **pandas** and **openpyxl**.
- Automatically maps column headers (Day, Start/End time, Subject, Faculty,
  Room, Class/Department) to canonical fields.
- Detects **room clashes** and **faculty clashes**.
- Handles **exact** and **partial** time overlaps correctly.
- Ignores schedules on different days (comparison is day-aware).
- Reports each overlapping group once (no duplicate conflicts).
- Suggests **conflict-free** alternative slots via deterministic Python logic:
  - same day first (nearest to the original slot),
  - then other working days,
  - never suggests a slot that creates another room/faculty conflict.
- Optional lightweight **AI model** (via API) explains each suggested fix;
  falls back to clear **rule-based** explanations when no API key is set or
  the API is unavailable. AI output is always validated by the deterministic
  slot finder before being shown.
- Generates readable **TXT** and **CSV** reports in the `reports/` folder.

## Project Structure

```
timetable-clash-detector/
├── data/
│   ├── sample_timetable.xlsx   # sample timetable with intentional clashes
│   └── generate_sample.py      # script that creates the sample file
├── src/
│   ├── main.py                 # CLI entry point
│   ├── timetable_reader.py     # Excel reading + column mapping
│   ├── clash_detector.py       # room/faculty clash detection
│   ├── slot_finder.py          # conflict-free alternative slot finder
│   ├── ai_suggestions.py       # optional AI explanations + fallback
│   └── report_generator.py     # TXT/CSV report generation
├── tests/
│   └── test_app.py             # automated unit tests
├── reports/                    # generated clash reports (gitignored)
├── .env.example                # copy to .env and add your API key
├── .gitignore
├── requirements.txt
└── README.md
```

## Setup

### 1. Create a virtual environment

```bash
cd timetable-clash-detector
python3 -m venv venv
```

Activate it:

- Linux / macOS:
  ```bash
  source venv/bin/activate
  ```
- Windows:
  ```bash
  venv\Scripts\activate
  ```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

(Or without activating: `venv/bin/python -m pip install -r requirements.txt`)

### 3. Configure the API key (optional)

```bash
cp .env.example .env
# then edit .env and set:
#   AI_API_KEY=your_key_here
#   AI_MODEL=openai/gpt-4o-mini   (lightweight model)
#   AI_API_URL=https://openrouter.ai/api/v1
```

If you skip this step the app still works and uses rule-based explanations.

## Running the application

Generate the sample timetable (once):

```bash
python data/generate_sample.py
```

Run the clash detector:

```bash
python src/main.py
```

Use a custom timetable or output directory:

```bash
python src/main.py --file path/to/timetable.xlsx --outdir my_reports
```

View the generated report:

```bash
cat reports/clash_report.txt
```

## Running the tests

```bash
python -m unittest discover -s tests -v
```

The test suite covers exact/partial overlaps, different days, multiple clashes,
schedules with no clashes, reading/mapping, and verifies that suggested slots
are genuinely conflict-free.

## How clash detection works

- Two classes overlap if their `[start, end)` half-open intervals intersect:
  `a_start < b_end and b_start < a_end`.
- Classes are grouped by `(day, room)` and `(day, faculty)`.
- Within each group, classes connected by overlapping intervals form one clash
  group (transitive overlap via union-find), so each conflict is reported once.

## How alternative slots work

- Candidate hourly windows are tested on the same day first, nearest to the
  original slot, then on other working days.
- A slot is accepted only if **both** the required room and faculty are free
  across the whole timetable (deterministic validation).
- If no suitable slot exists on any working day, the report marks it
  `NO ALTERNATIVE`.

## AI integration

- API key, model, and endpoint are read from `.env`.
- The AI is only used to **paraphrase/explain** the already deterministic
  suggested fixes, keeping cost and credits low.
- All AI-generated content is validated by the rule-based slot finder before
  display. If the API is unreachable or unset, rule-based explanations are used.

## Pushing to GitHub

```bash
cd timetable-clash-detector
git init
git add .
git commit -m "Add Timetable Clash Detector"
git branch -M main
git remote add origin https://github.com/<your-username>/timetable-clash-detector.git
git push -u origin main
```

> **Security:** never commit your real `.env` file. The provided `.gitignore`
> already excludes it.

## Sample report output

The app prints a summary like:

```
Classes analysed      : 15
Classes involved      : 3
Room clashes          : 3
Faculty clashes       : 2
Total clashes         : 5

[!] Room clash: R101 on Monday 09:00-11:00 -> SUGGESTION FOUND
[!] Faculty clash: Dr. Lee on Monday 11:00-13:00 -> SUGGESTION FOUND
...
```

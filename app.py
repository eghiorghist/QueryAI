"""Read the sample sales CSV and preview the first few records."""

import csv
from pathlib import Path

PREVIEW_ROWS = 3


def main():
    sample = Path(__file__).with_name("sample.csv")
    with sample.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        print("Columns:", ", ".join(reader.fieldnames or []))
        rows = list(reader)

    print("Rows:", len(rows))
    for row in rows[:PREVIEW_ROWS]:
        print(row["month"], row["product"], row["revenue"], row["units"])


if __name__ == "__main__":
    main()

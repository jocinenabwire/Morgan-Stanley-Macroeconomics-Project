"""Extract real-time GDP vintages for a range of vintage labels from the Philadelphia Fed ROUTPUT workbook.

Same logic as research_training_20261122/followup/extract_philadelphia_gdp.py, with the vintage range given as
arguments instead of fixed to 2017 Q2 - 2022 Q1. Observations start at 1985 Q1 (as in the frozen file) and each
vintage keeps only observations strictly before its own label (as in the frozen file).

Usage (run with -I from the repository root):
  python3 -I research_regimes_20261126/extended_regimes/scripts/03_extract_gdp_vintages.py \
      <ROUTPUTQvQd.xlsx> <output.csv> "2014 Q2" "2017 Q1"
"""
import csv
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

NS = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
FIRST_OBS = "1985 Q1"


def extract(source, first_vintage, last_vintage):
    with ZipFile(source) as workbook:
        strings = [
            "".join(item.itertext())
            for item in ET.fromstring(workbook.read("xl/sharedStrings.xml"))
        ]
        sheet = ET.fromstring(workbook.read("xl/worksheets/sheet1.xml"))
    raw_rows = sheet.findall("x:sheetData/x:row", NS)

    def cells(row):
        for cell in row.findall("x:c", NS):
            column = re.match(r"[A-Z]+", cell.attrib["r"]).group()
            value = cell.findtext("x:v", namespaces=NS)
            if value is None:
                continue
            yield column, strings[int(value)] if cell.get("t") == "s" else value

    vintages = {}
    for col, cell in cells(raw_rows[0]):
        match = re.fullmatch(r"ROUTPUT(\d{2})Q([1-4])", cell)
        if match:
            year = 2000 + int(match[1])
            label = f"{year} Q{match[2]}"
            if first_vintage <= label <= last_vintage:
                vintages[col] = label
    print(f"vintage columns in range: {sorted(vintages.values())}", file=sys.stderr)

    rows = []
    for row in raw_rows[1:]:
        values = dict(cells(row))
        observation = values.get("A", "").replace(":", " ")
        if not re.fullmatch(r"\d{4} Q[1-4]", observation) or observation < FIRST_OBS:
            continue
        for col, vintage in vintages.items():
            if observation >= vintage or col not in values:
                continue
            try:
                output = float(values[col])
            except ValueError:
                continue
            if output > 0:
                rows.append((vintage, observation, output))
    return rows, sorted(set(vintages.values()))


def main():
    if len(sys.argv) != 5:
        raise SystemExit("usage: 03_extract_gdp_vintages.py <xlsx> <out.csv> <first 'YYYY Qn'> <last 'YYYY Qn'>")
    source, output, first, last = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    rows, labels = extract(source, first, last)
    if not labels:
        raise SystemExit("no vintage columns in range")
    rows.sort()
    with output.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["Vintage", "Quarter", "Real_GDP"])
        writer.writerows(rows)
    print(f"{len(labels)} vintages, {len(rows)} observations saved to {output}")


if __name__ == "__main__":
    main()

"""Extract the 20 origin vintages and only their already observed quarters."""
import argparse
import csv
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

NS = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
FIRST_OBS = "1985 Q1"
FIRST_VINTAGE = "2017 Q2"
LAST_VINTAGE = "2022 Q1"


def extract(source, origin=None):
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
            selected = label == origin if origin else FIRST_VINTAGE <= label <= LAST_VINTAGE
            if selected:
                vintages[col] = label
    expected = 1 if origin else 20
    if len(vintages) != expected:
        raise ValueError(f"Expected {expected} vintages, found {len(vintages)}.")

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
                yield vintage, observation, output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--origin", choices=["2024 Q2"])
    args = parser.parse_args()
    rows = sorted(extract(args.source, args.origin))
    with args.output.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["Vintage", "Quarter", "Real_GDP"])
        writer.writerows(rows)
    print(f"{len(rows)} vintage observations saved.")


if __name__ == "__main__":
    main()

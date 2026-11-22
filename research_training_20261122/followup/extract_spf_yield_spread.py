"""Extract historical median SPF spreads for the fixed forecast origins."""
import csv
import sys
from pathlib import Path
from xml.etree.ElementTree import fromstring
from zipfile import ZipFile

source, destination = map(Path, sys.argv[1:3])
with ZipFile(source) as workbook:
    strings = [
        "".join(t.text or "" for t in word.findall(".//{*}t"))
        for word in fromstring(workbook.read("xl/sharedStrings.xml"))
    ]
    sheet = fromstring(workbook.read("xl/worksheets/sheet1.xml"))

def values(row):
    for cell in row.findall("{*}c"):
        value = cell.findtext("{*}v")
        yield strings[int(value)] if value is not None and cell.get("t") == "s" else value

records = [list(values(row)) for row in sheet.findall(".//{*}row")]
expected = ["YEAR", "QUARTER"] + [f"SPR_Tbond_Tbill{i}" for i in "123456ABCD"]
assert records[0] == expected
rows = []
for row in records[1:]:
    if not row or row[0] is None:
        continue
    quarter = tuple(int(float(value)) for value in row[:2])
    if (2017, 2) <= quarter <= (2022, 1) or quarter == (2024, 2):
        rows.append([*quarter, *(float(v) for v in row[4:])])
assert len(rows) == 21
with destination.open("w", newline="") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["Year", "Quarter"] + [f"SPR{i}" for i in "3456ABCD"])
    writer.writerows(rows)

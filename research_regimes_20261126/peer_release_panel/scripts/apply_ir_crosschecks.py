#!/usr/bin/env python3
"""Apply manually verified issuer IR publication-date/time cross-checks."""
import csv
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def read(name):
    with (ROOT/name).open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))

def write(name, rows):
    fields=[]
    for row in rows:
        for key in row:
            if key not in fields: fields.append(key)
    with (ROOT/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore")
        w.writeheader();w.writerows(rows)

def main():
    cross=read("ir_time_crosschecks.csv")
    lookup={(r["bank"],r["fiscal_quarter"]):r for r in cross}
    for name in ["release_register.csv","peer_release_panel.csv"]:
        rows=read(name)
        for r in rows:
            # Do not carry clocks inferred from conference-call or footer text.
            r["issuer_public_timestamp"]=""
            r["issuer_public_timezone"]=""
            r["timestamp_evidence_url"]=""
            r["issuer_public_date"]=""
            r["ir_release_url"]=""
            r["issuer_public_time_status"]="not verified"
            r["scheduled_release_timestamp"]=""
            r["scheduled_timezone"]=""
            r["scheduled_time_evidence_url"]=""
            x=lookup.get((r["bank"],r["fiscal_quarter"]))
            if not x: continue
            r["ir_release_url"]=x["ir_release_url"]
            r["issuer_public_date"]=x["issuer_public_date"]
            r["issuer_public_time_status"]=x["time_status"]
            r["scheduled_release_timestamp"]=(x["issuer_public_date"]+"T"+x["scheduled_release_time"]+":00"
                                                 if x["scheduled_release_time"] else "")
            r["scheduled_timezone"]=x["scheduled_release_timezone"]
            r["scheduled_time_evidence_url"]=x["time_evidence_url"] if x["scheduled_release_time"] else ""
            if x["issuer_public_time"]:
                r["issuer_public_timestamp"]=x["issuer_public_date"]+"T"+x["issuer_public_time"]+":00"
                r["issuer_public_timezone"]=x["issuer_public_timezone"]
                r["timestamp_evidence_url"]=x["time_evidence_url"]
        write(name,rows)

if __name__=="__main__": main()

#!/bin/bash
# Downloads public FRED series truncated at 2024-06-30 (training-window end).
# Output: one CSV per series in data_public/, with download date in the filename log.
OUT="$1"
DATE_TAG=$(date +%Y-%m-%d)
echo "series_id,download_date,url,rows" > "$OUT/download_log.csv"
for id in DGS3MO DGS10 VIXCLS NASDAQCOM BAA10Y BOGZ1FU103164155Q FEDFUNDS; do
  url="https://fred.stlouisfed.org/graph/fredgraph.csv?id=$id&cosd=2008-01-01&coed=2024-06-30"
  curl -s -m 120 -o "$OUT/${id}.csv" "$url"
  rows=$(wc -l < "$OUT/${id}.csv")
  echo "$id,$DATE_TAG,$url,$rows" >> "$OUT/download_log.csv"
done

# Prints sentences containing 'beta' from a saved HTML page. Usage: python3 -I html_beta_snippets.py <file.html>
import re, html, sys
t = open(sys.argv[1], encoding="utf-8", errors="ignore").read()
t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
t = html.unescape(re.sub(r"<[^>]+>", " ", t)); t = re.sub(r"\s+", " ", t)
for m in re.finditer(r"[^.]{0,200}beta[^.]{0,200}\.", t, flags=re.I):
    print("-", m.group(0).strip()[:400])

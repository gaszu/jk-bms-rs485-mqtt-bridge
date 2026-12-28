"""Optional additional check: python verify_sources.py DIRECTORY containing v1.0.pdf/v1.1.pdf.
Checks exact source hashes and every printed map address on each physical PDF page.
Requires pdftotext; intentional continuation rows are accounted for.
"""
import json,re,hashlib,subprocess,sys
from pathlib import Path
C=json.loads(Path(__file__).with_name('catalog.json').read_text())
source_dir=Path(sys.argv[1])
expected_continuations={('V1.0',9):{0xA0},('V1.1',11):{0xA0},('V1.1',12):{0xD0}}
checked=0
for v,lo,hi in [('V1.0',4,10),('V1.1',6,13)]:
 source=source_dir/(v.lower()+'.pdf')
 assert hashlib.sha256(source.read_bytes()).hexdigest()==C['sources'][v]['sha256'],source
 pages=subprocess.check_output(['pdftotext','-layout',str(source),'-']).decode().split('\f')
 for page in range(lo,hi+1):
  printed={int(x,16) for x in re.findall(r'(?m)^\s*(?:0x(?:1000|1200|1400|1600)\s+)?(0x[0-9A-Fa-f]{4})\s+[0-9]+\b',pages[page-1])}
  catalog={int(r['offset'],16) for r in C['fields'] if r['profile']==v and r['pdf_page']==page}
  assert printed==catalog-expected_continuations.get((v,page),set()),(v,page,printed-catalog,catalog-printed)
  checked+=1
print(f'PASS: exact source hashes and complete printed map-address coverage on {checked} PDF pages; continuation rows verified.')

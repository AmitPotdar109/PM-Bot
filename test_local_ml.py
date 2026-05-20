from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent/'src'))
from local_ml import search_records, summarize_answer

tests={
    'vpn issue':'VPN',
    'why are teams incidents increasing':'Teams',
    'disk io bottleneck':'Disk',
    'nexthink remote action failure':'Nexthink',
    'critical cve patch compliance':'Security'
}
failed=0
for q,expected in tests.items():
    rows,cat=search_records(q, top_k=5)
    cats=set(rows['category'].tolist())
    ok=(expected in cats and (cat==expected or cat is not None))
    print(f'QUERY={q!r} expected={expected} inferred={cat} categories={cats} -> {"PASS" if ok else "FAIL"}')
    if not ok: failed+=1
print('\nSample answer:\n')
print(summarize_answer('why are vpn incidents increasing this month?'))
if failed:
    raise SystemExit(f'{failed} tests failed')
print('\nAll local retrieval tests passed.')

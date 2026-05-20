from __future__ import annotations
import random
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
DATA.mkdir(exist_ok=True)
random.seed(42)
np.random.seed(42)

CATEGORIES = {
    'VPN': {
        'issues': ['VPN login timeout','VPN disconnect','split tunnel failure','MFA prompt loop','AnyConnect crash','VPN gateway saturation'],
        'root': ['VPN gateway saturation','AnyConnect client version mismatch','MFA timeout with identity provider','Split tunnel DNS policy conflict','VPN concentrator certificate nearing expiry'],
        'actions': ['Increase gateway capacity','Rollback/upgrade AnyConnect client','Tune MFA timeout','Validate split tunnel DNS policy','Renew concentrator certificate'],
        'owner': 'Network Ops', 'ci': 'Cisco AnyConnect / VPN Gateway', 'base': 16
    },
    'Teams': {
        'issues': ['Teams memory leak','Teams freeze','Teams audio drops','Teams screen share lag','Teams GPU crash'],
        'root': ['Teams GPU rendering memory leak','High RAM utilization on low-memory endpoints','M365 client cache corruption','Audio driver conflict after Windows update'],
        'actions': ['Deploy Teams patch','Disable GPU acceleration','Clear Teams cache','Update audio drivers','Monitor RAM'],
        'owner': 'Collaboration Support', 'ci': 'Microsoft Teams', 'base': 15
    },
    'Windows': {
        'issues': ['Slow login','Windows driver issue','GPO processing delay','Patch install failure','BitLocker prompt loop'],
        'root': ['GPO processing delay','Windows KB driver regression','Endpoint patch reboot pending','Domain controller latency','Credential provider timeout'],
        'actions': ['Optimize GPO','Rollback impacted driver','Force reboot campaign','Check DC latency','Patch pilot ring'],
        'owner': 'Desktop Support', 'ci': 'Windows 11 Endpoint', 'base': 12
    },
    'Outlook': {
        'issues': ['Outlook search indexing','OST corruption','Mailbox sync delay','Outlook crash','Shared mailbox latency'],
        'root': ['OST cache corruption','Windows search index failure','M365 service throttling','Large shared mailbox sync load'],
        'actions': ['Rebuild OST','Repair search index','Tune mailbox cache mode','Apply Outlook update'],
        'owner': 'Messaging Support', 'ci': 'Outlook 365', 'base': 10
    },
    'SAP': {
        'issues': ['SAP ERP timeout','SAP login failure','SAP transaction latency','SAP memory load issue'],
        'root': ['SAP app server memory pressure','Backend DB connection pool saturation','Network latency to SAP region','Client plugin version mismatch'],
        'actions': ['Increase app server memory','Tune connection pool','Route via nearest region','Upgrade SAP GUI plugin'],
        'owner': 'Application Support', 'ci': 'SAP ERP', 'base': 8
    },
    'Nexthink': {
        'issues': ['Remote Action failure','Campaign delivery failure','Workflow timeout','Collector node offline'],
        'root': ['Remote Action executor timeout','SMTP relay misconfiguration','Workflow API throttling','Collector node CPU saturation'],
        'actions': ['Increase RA timeout','Fix SMTP relay','Tune workflow retry policy','Restart collector service'],
        'owner': 'Nexthink Admin', 'ci': 'Nexthink Infinity', 'base': 6
    },
    'Disk': {
        'issues': ['Disk I/O bottleneck','Low disk space','SSD health degradation','Profile load delay'],
        'root': ['Sustained disk I/O saturation','Large profile cache','Failing SSD health score','Endpoint encryption scan contention'],
        'actions': ['Cleanup disk','Replace failing disks','Reduce startup scans','Schedule hardware refresh'],
        'owner': 'Endpoint Engineering', 'ci': 'Endpoint Storage', 'base': 7
    },
    'Security': {
        'issues': ['Critical CVE exposure','Patch compliance gap','Endpoint protection stale','Vulnerability scan failure'],
        'root': ['Patch ring failure','Device offline during patch window','Endpoint protection update stuck','Scanner credential issue'],
        'actions': ['Emergency patch cycle','Force endpoint protection update','Remediate offline devices','Fix scanner credentials'],
        'owner': 'Security Operations', 'ci': 'Endpoint Security', 'base': 6
    }
}

regions = ['NA','EMEA','ASPAC','LATAM']
priorities = ['P1','P2','P3','P4']
assignment_groups = ['GSD L1','Network Ops','Desktop Support','Collaboration Support','Application Support','Endpoint Engineering','Security Operations','Nexthink Admin','ServiceNow Platform']

rows=[]
start = datetime.today().date() - timedelta(days=89)
inc_counter = 200000
for d in range(90):
    day = start + timedelta(days=d)
    weekday_factor = 1.15 if day.weekday() < 5 else 0.55
    month_ramp = 1 + (d/90)*0.25
    for cat, meta in CATEGORIES.items():
        # Create realistic trend spikes
        cat_factor = meta['base'] * weekday_factor * month_ramp
        if cat == 'VPN' and d > 45: cat_factor *= 1.45
        if cat == 'Teams' and 25 < d < 75: cat_factor *= 1.35
        if cat == 'Security' and d > 60: cat_factor *= 1.30
        n = np.random.poisson(cat_factor)
        for _ in range(max(1, n)):
            inc_counter += 1
            issue = random.choice(meta['issues'])
            root = random.choice(meta['root'])
            action = random.choice(meta['actions'])
            affected = int(max(5, np.random.normal(300 if cat not in ['VPN','Teams','Windows'] else 850, 220)))
            linked = int(max(1, np.random.poisson(4 if cat in ['VPN','Teams','Windows'] else 2)))
            crash_count = int(max(0, np.random.poisson(30 if cat in ['Teams','VPN','Disk'] else 8)))
            sla_breach = random.random() < (0.28 if cat in ['VPN','Teams','Security'] else 0.14)
            risk = min(0.99, 0.25 + linked*0.06 + (0.15 if sla_breach else 0) + (0.18 if affected > 1000 else 0) + (0.12 if cat in ['VPN','Teams','Security'] else 0) + random.random()*0.12)
            priority = 'P1' if risk > .82 else 'P2' if risk > .65 else 'P3' if risk > .45 else 'P4'
            prb = (linked >= 5 and risk > .55) or priority in ['P1','P2'] and random.random() < .55
            rows.append({
                'date': day.isoformat(),
                'incident_id': f'INC{inc_counter}',
                'source': random.choice(['ServiceNow','Nexthink','Both']),
                'category': cat,
                'issue_type': issue,
                'short_description': f'{cat}: {issue} affecting users in {random.choice(regions)}',
                'root_cause': root,
                'recommended_action': action,
                'assignment_group': meta['owner'] if random.random() < .75 else random.choice(assignment_groups),
                'configuration_item': meta['ci'],
                'region': random.choice(regions),
                'priority': priority,
                'affected_users': affected,
                'linked_incidents': linked,
                'crashes_7d': crash_count,
                'avg_cpu': round(float(np.random.normal(78 if cat in ['Teams','Disk','Windows'] else 55, 12)),1),
                'avg_memory': round(float(np.random.normal(84 if cat in ['Teams','SAP'] else 62, 14)),1),
                'sla_breach': int(sla_breach),
                'age_days': int(max(0, np.random.exponential(5) + (6 if sla_breach else 0))),
                'risk_score': round(risk,3),
                'prb_candidate': int(prb),
                'status': random.choice(['New','In Progress','On Hold','Resolved'])
            })

df = pd.DataFrame(rows)
df.to_csv(DATA/'pm_bot_90day_dataset.csv', index=False)
print(f'Generated {len(df)} records -> {DATA/"pm_bot_90day_dataset.csv"}')
print(df.groupby('category').size().sort_values(ascending=False))

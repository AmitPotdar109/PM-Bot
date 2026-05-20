from __future__ import annotations
from pathlib import Path
import re
import yaml
import joblib
import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

ROOT=Path(__file__).resolve().parents[1]

def load_config():
    with open(ROOT/'config'/'config.yaml','r',encoding='utf-8') as f:
        return yaml.safe_load(f)

def load_dataset():
    p=ROOT/'data'/'pm_bot_90day_dataset.csv'
    if not p.exists():
        raise FileNotFoundError('Dataset missing. Run: python src/generate_dataset.py')
    return pd.read_csv(p)

def load_retrieval():
    p=ROOT/'models'/'pm_bot_retrieval.joblib'
    if not p.exists():
        raise FileNotFoundError('Model missing. Run: python src/train_models.py')
    return joblib.load(p)

def infer_category(query:str, cfg=None):
    cfg=cfg or load_config()
    q=query.lower()
    scores={}
    for cat,meta in cfg['categories'].items():
        s=0
        for kw in meta.get('keywords',[]):
            if kw.lower() in q:
                s += len(kw.split()) + 1
        scores[cat]=s
    best=max(scores, key=scores.get)
    return best if scores[best] > 0 else None

def search_records(query:str, top_k:int|None=None, category_filter:str|None=None):
    cfg=load_config(); model=load_retrieval()
    top_k=top_k or int(cfg['ml']['top_k'])
    records=pd.DataFrame(model['records'])
    vec=model['vectorizer'].transform([query])
    scores=cosine_similarity(vec, model['matrix']).ravel()
    records=records.copy(); records['similarity']=scores
    inferred=category_filter or infer_category(query,cfg)
    if inferred:
        filtered=records[records['category'].str.lower()==inferred.lower()].copy()
        if len(filtered) >= 1:
            records=filtered
    threshold=float(cfg['ml']['similarity_threshold'])
    result=records.sort_values(['similarity','risk_score','linked_incidents'], ascending=False)
    # Do not over-filter exact category hits. Keyword filter is more important for relevance.
    if not inferred:
        result=result[result['similarity']>=threshold]
    if result.empty:
        result=records.sort_values(['risk_score','linked_incidents'], ascending=False)
    return result.head(top_k), inferred

def summarize_answer(query:str):
    df,cat=search_records(query)
    if df.empty:
        return 'No matching local records found. Try a clearer category like VPN, Teams, Disk, Windows, Outlook, SAP, Nexthink, or Security.'
    total=len(df); high=int((df['risk_score']>=0.70).sum()); prb=int(df['prb_candidate'].sum())
    cat_text = cat or 'mixed categories'
    affected=int(df['affected_users'].sum())
    linked=int(df['linked_incidents'].sum())
    top_roots=df['root_cause'].value_counts().head(3)
    lines=[]
    lines.append(f'Local ML analyzed {total} relevant {cat_text} records from the 90-day dataset.')
    lines.append(f'High-risk: {high}. PRB recommended: {prb}. Affected users in matched records: {affected:,}. Linked incidents: {linked}.')
    lines.append('')
    lines.append('Top root-cause signals:')
    for root,count in top_roots.items():
        lines.append(f'- {root}: {count} matching records')
    lines.append('')
    lines.append('Most relevant records:')
    for _,r in df.head(5).iterrows():
        lines.append(f"- {r['issue_type']}: {r['priority']} risk {r['risk_score']:.0%}; root cause: {r['root_cause']}; action: {r['recommended_action']}; owner: {r['assignment_group']}; PRB: {'Yes' if r['prb_candidate'] else 'No'}")
    lines.append('')
    if prb:
        grp=df['assignment_group'].mode().iloc[0]
        lines.append(f'Recommendation: Raise/continue a Problem record for {cat_text} with owner {grp}, link the recurring incidents, and track it in Kanban.')
    else:
        lines.append('Recommendation: Monitor trend. PRB threshold not met yet for the matched records.')
    return '\n'.join(lines)

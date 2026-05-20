from __future__ import annotations
import sys
from pathlib import Path
from datetime import datetime, timedelta
import random
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import yaml

ROOT=Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'src'))
from local_ml import load_config, load_dataset, summarize_answer, search_records

st.set_page_config(page_title='PM Bot — Proactive Problem Management', page_icon='PM', layout='wide')

CSS='''
<style>
:root{--blue:#0033A0;--accent:#00AEEF;--g50:#F5F6FA;--g100:#E8EBF3;--g800:#1E2645;}
.main .block-container{padding-top:1rem;max-width:1400px}.stTabs [data-baseweb="tab-list"]{gap:12px}.stTabs [data-baseweb="tab"]{font-weight:700}.pm-header{background:linear-gradient(135deg,#002070,#0033A0 65%,#1A4FBF);border-radius:14px;padding:18px 24px;color:white;margin-bottom:14px;box-shadow:0 4px 18px rgba(0,51,160,.25)}
.pm-logo{width:36px;height:36px;border-radius:10px;background:#00AEEF;display:inline-flex;align-items:center;justify-content:center;font-weight:800;margin-right:12px}.pill{display:inline-block;border:1px solid rgba(255,255,255,.25);border-radius:999px;padding:4px 12px;margin-left:8px;background:rgba(255,255,255,.12);font-size:12px}.kpi{background:white;border:1px solid #E8EBF3;border-radius:14px;padding:16px 18px;box-shadow:0 2px 12px rgba(0,51,160,.08)}.kpi .label{font-size:11px;color:#8892B0;text-transform:uppercase;font-weight:700}.kpi .value{font-size:28px;font-weight:800;color:#1E2645}.kpi .sub{font-size:12px;color:#4A5578}.card{background:white;border:1px solid #E8EBF3;border-radius:14px;padding:16px 18px;box-shadow:0 2px 12px rgba(0,51,160,.08);margin-bottom:14px}.badge{display:inline-block;border-radius:999px;padding:3px 9px;font-size:11px;font-weight:700}.kanban-col{background:#F5F6FA;border:1px solid #E8EBF3;border-radius:14px;padding:12px;min-height:450px}.kanban-card{background:white;border:1px solid #E8EBF3;border-radius:12px;padding:12px;margin-bottom:10px;box-shadow:0 2px 10px rgba(0,51,160,.08)}.small{font-size:12px;color:#4A5578}.risk-high{color:#C0392B;font-weight:800}.risk-med{color:#B45309;font-weight:800}.risk-low{color:#0B8A4C;font-weight:800}
</style>
'''
st.markdown(CSS, unsafe_allow_html=True)

def ensure_files():
    if not (ROOT/'data'/'pm_bot_90day_dataset.csv').exists():
        st.error('Dataset not found. Run: python src/generate_dataset.py')
        st.stop()
    if not (ROOT/'models'/'pm_bot_retrieval.joblib').exists():
        st.error('ML model not found. Run: python src/train_models.py')
        st.stop()

ensure_files()
cfg=load_config(); df=load_dataset()
df['date']=pd.to_datetime(df['date'])

if 'chat' not in st.session_state: st.session_state.chat=[]
if 'query_log' not in st.session_state: st.session_state.query_log=[]
if 'kanban' not in st.session_state:
    top=df.sort_values(['prb_candidate','risk_score','linked_incidents'], ascending=False).head(10)
    stages=[s['key'] for s in cfg['kanban']['stages']]
    st.session_state.kanban={k:[] for k in stages}
    for i,(_,r) in enumerate(top.iterrows()):
        stage=stages[min(i//3, len(stages)-1)]
        st.session_state.kanban[stage].append({
            'id':f"PRB-{random.randint(1000,9999)}", 'title':f"{r['category']}: {r['issue_type']}",
            'owner':r['assignment_group'], 'risk':float(r['risk_score']), 'linked':int(r['linked_incidents']),
            'impact':f"{int(r['affected_users']):,} users · {int(r['crashes_7d'])} crashes/7d", 'summary':r['root_cause'],
            'category':r['category'], 'priority':r['priority'], 'date':r['date'].strftime('%b %d')
        })
if 'portal_url' not in st.session_state: st.session_state.portal_url=''
if 'portal_token' not in st.session_state: st.session_state.portal_token=''

st.markdown(f"""
<div class='pm-header'>
  <div style='display:flex;justify-content:space-between;align-items:center'>
    <div><span class='pm-logo'>PM</span><span style='font-size:24px;font-weight:800'>PM Bot — Proactive Problem Management</span><br><span style='font-size:13px;color:rgba(255,255,255,.75);margin-left:52px'>Local ML · ServiceNow + Nexthink style dashboard · No external API · {cfg['app']['version']}</span></div>
    <div><span class='pill'>● Local ML Ready</span><span class='pill'>● 90-Day Dataset</span><span class='pill'>● Configurable Kanban</span></div>
  </div>
</div>
""", unsafe_allow_html=True)

def kpi(label,value,sub='',color='#0033A0'):
    st.markdown(f"<div class='kpi' style='border-top:4px solid {color}'><div class='label'>{label}</div><div class='value' style='color:{color}'>{value}</div><div class='sub'>{sub}</div></div>", unsafe_allow_html=True)

def risk_class(v):
    return 'risk-high' if v>=.75 else 'risk-med' if v>=.55 else 'risk-low'

# Common aggregations
open_count=len(df[df.status!='Resolved'])
prb_count=int(df.prb_candidate.sum())
high_risk=int((df.risk_score>=.70).sum())
latest=df.date.max().strftime('%d %b %Y')

TABS=['📊 Overall Summary','⚙️ ServiceNow Insights','🔍 Nexthink Insights','🔮 Problem Forecast','💬 PM Bot Chat','📋 Kanban Board','📈 Adoption Monitor','🔗 Integrations']
tabs=st.tabs(TABS)

with tabs[0]:
    st.subheader('Overall Summary — Proactive Problem Management')
    st.caption(f'Cross-system insights from local 90-day dataset · Latest data: {latest}')
    c=st.columns(4)
    with c[0]: kpi('Total Records',f'{len(df):,}','ServiceNow + Nexthink','#0033A0')
    with c[1]: kpi('PRB Candidates',f'{prb_count:,}',f'{prb_count/len(df):.1%} of records','#B45309')
    with c[2]: kpi('High Risk',f'{high_risk:,}','Risk score ≥70%','#C0392B')
    with c[3]: kpi('Affected Users',f'{int(df.affected_users.sum()):,}','Across matched events','#0B8A4C')

    left,right=st.columns(2)
    cat=df.groupby('category').agg(records=('incident_id','count'), risk=('risk_score','mean'), prb=('prb_candidate','sum'), users=('affected_users','sum')).reset_index().sort_values('records', ascending=False)
    with left:
        st.markdown("<div class='card'><b>ServiceNow-style Insights</b><br><span class='small'>Recurring patterns and SLA risk</span></div>", unsafe_allow_html=True)
        st.dataframe(cat[['category','records','prb','risk','users']], width='stretch', hide_index=True)
    with right:
        st.markdown("<div class='card'><b>Nexthink-style Insights</b><br><span class='small'>Endpoint/app telemetry signals</span></div>", unsafe_allow_html=True)
        fig=px.bar(cat.head(8), x='category', y='records', color='risk', title='Top Categories by Volume and Risk')
        st.plotly_chart(fig, width='stretch')

    st.markdown('### Top Problem Candidates')
    top=df.sort_values(['prb_candidate','risk_score','linked_incidents'], ascending=False).head(25)
    st.dataframe(top[['date','category','issue_type','priority','affected_users','linked_incidents','risk_score','root_cause','recommended_action','assignment_group','prb_candidate']], width='stretch', hide_index=True)

with tabs[1]:
    st.subheader('ServiceNow Insights for Proactive Problem Management')
    sn=df[df.source.isin(['ServiceNow','Both'])]
    c=st.columns(4)
    with c[0]: kpi('Open Incidents',f'{len(sn[sn.status!="Resolved"]):,}','Simulated incident records','#C0392B')
    with c[1]: kpi('SLA Breach',f'{int(sn.sla_breach.sum()):,}','Breached or likely breach','#B45309')
    with c[2]: kpi('Recurring/Linked',f'{int(sn.linked_incidents.sum()):,}','Linked incidents','#0033A0')
    with c[3]: kpi('PRB Candidates',f'{int(sn.prb_candidate.sum()):,}','Auto-detected','#0B8A4C')
    ptab=sn.groupby(['priority','category']).size().reset_index(name='count')
    st.plotly_chart(px.bar(ptab, x='category', y='count', color='priority', barmode='group', title='Priority Distribution by Category'), width='stretch')
    st.markdown('### SLA Breach and PRB Candidate Records')
    st.dataframe(sn[(sn.sla_breach==1)|(sn.prb_candidate==1)].sort_values('risk_score', ascending=False).head(40)[['incident_id','date','category','issue_type','priority','age_days','sla_breach','linked_incidents','risk_score','root_cause','assignment_group']], width='stretch', hide_index=True)

with tabs[2]:
    st.subheader('Nexthink Insights for Proactive Problem Management')
    nx=df[df.source.isin(['Nexthink','Both'])]
    c=st.columns(4)
    with c[0]: kpi('Device/App Events',f'{len(nx):,}','Nexthink-style events','#6D28D9')
    with c[1]: kpi('Crashes 7d',f'{int(nx.crashes_7d.sum()):,}','Generated telemetry','#B45309')
    with c[2]: kpi('High CPU Avg',f'{nx.avg_cpu.mean():.1f}%','Dataset average','#C0392B')
    with c[3]: kpi('High Memory Avg',f'{nx.avg_memory.mean():.1f}%','Dataset average','#0B8A4C')
    app=nx.groupby('category').agg(crashes=('crashes_7d','sum'), memory=('avg_memory','mean'), cpu=('avg_cpu','mean'), events=('incident_id','count')).reset_index().sort_values('crashes', ascending=False)
    st.plotly_chart(px.bar(app, x='category', y='crashes', color='memory', title='Top Crashing/Impacted Categories'), width='stretch')
    st.markdown('### Endpoint/App Health Records')
    st.dataframe(nx.sort_values(['crashes_7d','risk_score'], ascending=False).head(40)[['date','category','issue_type','crashes_7d','avg_cpu','avg_memory','affected_users','root_cause','recommended_action']], width='stretch', hide_index=True)

with tabs[3]:
    st.subheader('Problem Forecast — Predictive Analysis')
    horizon=st.selectbox('Forecast horizon', [7,14,30], index=1)
    daily=df.groupby(df.date.dt.date).size().reset_index(name='incidents')
    daily['date']=pd.to_datetime(daily['date'])
    last=daily.incidents.iloc[-1]
    recent=daily.incidents.tail(14).mean(); older=daily.incidents.tail(28).head(14).mean(); velocity=(recent-older)/max(older,1)
    future_dates=[daily.date.max()+timedelta(days=i) for i in range(1,horizon+1)]
    future=[max(0, int(last*(1+velocity*(i/horizon))+random.randint(-5,5))) for i in range(1,horizon+1)]
    fdf=pd.DataFrame({'date':future_dates,'incidents':future,'type':'Forecast'})
    hdf=daily.copy(); hdf['type']='Historical'
    chart=pd.concat([hdf.tail(45),fdf])
    st.plotly_chart(px.line(chart,x='date',y='incidents',color='type',title='Historical + Forecast Incident Volume'), width='stretch')
    risky=df.groupby('category').agg(risk=('risk_score','mean'), prb=('prb_candidate','sum'), linked=('linked_incidents','sum'), users=('affected_users','sum')).reset_index()
    risky['forecast_score']=risky['risk']*0.55 + (risky['prb']/max(risky['prb'].max(),1))*0.25 + (risky['linked']/max(risky['linked'].max(),1))*0.20
    st.markdown('### High-Confidence Problem Predictions')
    st.dataframe(risky.sort_values('forecast_score', ascending=False), width='stretch', hide_index=True)
    for _,r in risky.sort_values('forecast_score', ascending=False).head(5).iterrows():
        st.markdown(f"<div class='card'><b>{r.category}</b> — forecast confidence <span class='{risk_class(r.forecast_score)}'>{r.forecast_score:.0%}</span><br><span class='small'>PRB candidates: {int(r.prb)} · Linked incidents: {int(r.linked)} · Affected users: {int(r.users):,}</span></div>", unsafe_allow_html=True)

with tabs[4]:
    st.subheader('PM Bot Chat — Local ML Only')
    st.caption('No external API. Answers come from the generated 90-day CSV + local TF-IDF retrieval model.')
    examples=['Why are VPN incidents increasing this month?','Why are Teams incidents increasing?','Show disk I/O bottleneck issues','Which incidents are PRB candidates?','Forecast next 14 days','Show SLA breach risk','Why are Nexthink Remote Actions failing?']
    cols=st.columns(4)
    for i,e in enumerate(examples):
        if cols[i%4].button(e, key=f'ex{i}'):
            st.session_state.pending_query=e
    q=st.chat_input('Ask PM Bot... e.g. Why are VPN incidents increasing?')
    if 'pending_query' in st.session_state:
        q=st.session_state.pop('pending_query')
    if q:
        ans=summarize_answer(q)
        st.session_state.chat.append(('user',q)); st.session_state.chat.append(('assistant',ans))
        st.session_state.query_log.append({'time':datetime.now(),'query':q})
    for role,msg in st.session_state.chat[-20:]:
        with st.chat_message(role): st.text(msg)

with tabs[5]:
    st.subheader('Problem Management Kanban')
    st.caption('Configurable board: add ticket, raise PRB, advance stages, portal config simulation.')
    p1,p2,p3=st.columns([4,2,1])
    st.session_state.portal_url=p1.text_input('Kanban Portal URL', value=st.session_state.portal_url, placeholder='https://your-jira.atlassian.net or Azure DevOps / ServiceNow')
    st.session_state.portal_token=p2.text_input('API token / PAT', value=st.session_state.portal_token, type='password')
    if p3.button('Test Connection'):
        st.success('Connection verified in simulated local mode')

    with st.expander('+ Add Ticket / Kanban Card', expanded=False):
        with st.form('add_card'):
            cc=st.columns(3)
            title=cc[0].text_input('Problem title')
            category=cc[1].selectbox('Category', list(cfg['categories'].keys()))
            stage=cc[2].selectbox('Stage', [s['key'] for s in cfg['kanban']['stages']], format_func=lambda x: next(s['label'] for s in cfg['kanban']['stages'] if s['key']==x))
            impact=st.text_input('Impact / Quantification', 'Users impacted · crashes/7d')
            summary=st.text_area('Summary / Root cause')
            push=st.checkbox('Also push to connected Kanban Portal (simulated)')
            if st.form_submit_button('Create Card') and title:
                st.session_state.kanban[stage].append({'id':f'PRB-{random.randint(1000,9999)}','title':title,'owner':cfg['categories'][category]['owner'],'risk':.70,'linked':0,'impact':impact,'summary':summary,'category':category,'priority':'P2','date':datetime.now().strftime('%b %d')})
                st.success('Kanban card created' + (' and pushed to portal simulation' if push else ''))
                st.rerun()

    cols=st.columns(len(cfg['kanban']['stages']))
    for idx,s in enumerate(cfg['kanban']['stages']):
        key=s['key']
        with cols[idx]:
            st.markdown(f"<div class='kanban-col'><b style='color:{s['color']}'>● {s['label']}</b> <span class='small'>({len(st.session_state.kanban[key])})</span>", unsafe_allow_html=True)
            for card in list(st.session_state.kanban[key]):
                st.markdown(f"<div class='kanban-card'><span class='badge' style='background:#E8EDF8;color:#0033A0'>{card['category']}</span> <span class='small'>{card['date']}</span><br><b>{card['id']}</b><br>{card['title']}<br><span class='small'>Owner: {card['owner']}<br>Risk: {card['risk']:.0%} · Linked: {card['linked']}<br>{card['impact']}<br>{card['summary']}</span></div>", unsafe_allow_html=True)
                c1,c2=st.columns(2)
                if c1.button('Raise PRB', key=f"raise-{key}-{card['id']}"):
                    card['id']='PRB'+str(random.randint(1000000,9999999)); st.success(f"Problem raised: {card['id']}")
                if idx < len(cfg['kanban']['stages'])-1 and c2.button('Advance →', key=f"adv-{key}-{card['id']}"):
                    st.session_state.kanban[key].remove(card); st.session_state.kanban[cfg['kanban']['stages'][idx+1]['key']].append(card); st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

with tabs[6]:
    st.subheader('Adoption Monitor & Query Analytics')
    c=st.columns(4)
    with c[0]: kpi('Queries This Session',len(st.session_state.query_log),'Chat usage','#0033A0')
    total_cards=sum(len(v) for v in st.session_state.kanban.values())
    with c[1]: kpi('Kanban Cards',total_cards,'Across stages','#B45309')
    with c[2]: kpi('Resolved',len(st.session_state.kanban.get('resolved',[])),'Validated cards','#0B8A4C')
    with c[3]: kpi('Active Users',1,'Current session','#6D28D9')
    if st.session_state.query_log:
        qdf=pd.DataFrame(st.session_state.query_log)
        st.dataframe(qdf, width='stretch', hide_index=True)
    else: st.info('No queries yet. Ask something in PM Bot Chat.')
    funnel=pd.DataFrame({'stage':[s['label'] for s in cfg['kanban']['stages']], 'cards':[len(st.session_state.kanban[s['key']]) for s in cfg['kanban']['stages']]})
    st.plotly_chart(px.bar(funnel,x='stage',y='cards',title='PM Ticket Funnel'), width='stretch')

with tabs[7]:
    st.subheader('Integration Architecture')
    st.caption('Local simulated connectors with production endpoint guidance. Credentials are not required for local testing.')
    integrations=[]
    for name,meta in cfg['integrations'].items():
        integrations.append({
            'Integration': name,
            'Mode': meta.get('mode', 'simulated'),
            'Endpoint': meta.get('endpoint', 'Configurable / local simulated connector')
        })
    st.dataframe(pd.DataFrame(integrations), width='stretch', hide_index=True)
    st.markdown('### Local Architecture')
    st.code('Browser/Streamlit UI → Local CSV Dataset → Local TF-IDF Retrieval Model → Local Risk Classifier → Configurable Kanban State', language='text')
    # st.markdown('### Original Files Included')
    # st.write('- original/pm-bot-v3.html')
    # st.write('- original/pm-bot-portable.zip')
    # st.write('- original/PPM-Bot-Infrastructure-Checklist.xlsx')

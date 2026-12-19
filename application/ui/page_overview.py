import streamlit as st
from application.ui.theme import hero,card,section,workspace,empty
from application.ui.charts import pipeline_chart,language_bar
from application.services.metrics_engine import language_share

def render():
    ws=workspace();jobs=ws.jobs();apps=[a for a in ws.applications() if a['current_stage']!='Rejected'];candidates=ws.candidates()
    hero('Workspace overview','Your jobs, candidates, and recruitment pipeline.','GITHIRE')
    cols=st.columns(4)
    for col,(label,value,help_) in zip(cols,[('Saved developers',len(candidates),'Public GitHub snapshots'),('Open opportunities',sum(j['status']=='Open' for j in jobs),'Your active requisitions'),('In your pipeline',len(apps),'Candidate–job applications'),('In interviews',sum(a['current_stage']=='Interview' for a in apps),'Ready for a conversation')]):
        col.metric(label,value,help=help_)
    st.write('')
    left,right=st.columns([1.12,1])
    with left,st.container(border=True):
        section('Your recruitment pipeline','A live view of where each application stands.')
        if apps:st.plotly_chart(pipeline_chart(apps),width='stretch')
        else:empty('Source a developer to start building your pipeline.')
    with right,st.container(border=True):
        section('Technology landscape','Language bytes across all saved candidate snapshots.')
        repos=[r for c in candidates for r in ws.analysis(c['candidate_id'])['repositories']]
        rows=language_share(repos)
        if rows:st.plotly_chart(language_bar(rows[:5]),width='stretch')
        else:empty('Analyze a GitHub profile to reveal its language mix.')
    section('Active opportunities','')
    if jobs:
        for start in range(0,len(jobs),3):
            for col,job in zip(st.columns(3),jobs[start:start+3]):
                with col:
                    card(job['title'],f"{sum(a['req_id']==job['req_id'] for a in apps)} active candidates · Created {job['created_at']:%d %b %Y}",[(job['role_track'],'purple'),(job['status'],'' if job['status']=='Open' else 'grey')])
    else:empty('Create your first job on the Opportunities page.')
    section('Recently sourced','')
    if apps:
        st.dataframe([{'Developer':a['display_name'] or a['github_username'],'GitHub':a['github_username'],'Opportunity':a['title'],'Stage':a['current_stage'],'Indicator':float(a['readiness_score']) if a['readiness_score'] is not None else None} for a in apps[:10]],hide_index=True,width='stretch',column_config={'Indicator':st.column_config.ProgressColumn(min_value=0,max_value=10,format='%.2f / 10')})
    else:empty('Saved candidates will appear here when assigned to a job.')

if __name__=='__main__':render()

from application.services.portfolio_review import ordered_repos
import streamlit as st
from application.ui.theme import hero,workspace,person,pill,empty,error
from application.ui.charts import language_pie,language_bar,activity_timeline,score_ring

def candidate_detail(analysis,ws,req_id=None,preview=False):
    profile=analysis['profile'];repos=analysis['repositories'];indicator=analysis['indicator']
    if not preview:
        jobs=ws.jobs('Open')
        if jobs:
            with st.container(border=True):
                st.subheader('Add this developer to an opportunity')
                rid=st.selectbox('Assign to role',[j['req_id'] for j in jobs],index=next((i for i,j in enumerate(jobs) if j['req_id']==req_id),0),format_func=lambda v:next(j['title'] for j in jobs if j['req_id']==v),key=f'source_role_{req_id}_{profile["candidate_id"]}')
                existing=next((a for a in ws.applications(rid) if a['candidate_id']==profile['candidate_id']),None)
                if existing and existing['current_stage']=='Rejected':st.caption('Archived for this role. Restore from Pipeline & compare.')
                if st.button(('Archived' if existing['current_stage']=='Rejected' else 'Already in pipeline') if existing else 'Save to recruitment pipeline',type='primary',disabled=bool(existing)):
                    try:
                        ws.source(profile['candidate_id'],rid);st.rerun()
                    except Exception as exc:error(exc)
        else:st.info('Create an open opportunity to shortlist this candidate.')
    
    left,right=st.columns([2.2,1])
    with left,st.container(border=True):
        person(profile);st.write('');st.write(profile.get('bio') or 'No public biography provided.')
        st.markdown(pill(analysis['track'],'purple')+pill('Public GitHub snapshot'),unsafe_allow_html=True)
        a,b,c=st.columns(3)
        a.metric('Analyzed repos',len(repos));b.metric('Analyzed repo stars',sum(r['stars_count'] for r in repos));c.metric('Public followers',profile.get('followers',0))
        st.caption(f"{profile['public_repos']} total public repositories · snapshot {profile['last_synced_at']:%d %b %Y %H:%M} UTC")
        st.link_button('Open GitHub profile','https://github.com/'+profile['github_username'])
    with right,st.container(border=True):
        st.caption('READINESS & ACTIVITY INDICATOR')
        st.plotly_chart(score_ring(indicator['total']),width='stretch',key='scan_indicator')
        st.caption('Transparent portfolio evidence. This indicator is not a hiring recommendation.')
    if not req_id:st.info('Select an opportunity above to calculate its role evidence match. Without a role, that component is 0/4.')
    tabs=st.tabs(['Technical footprint','Source evidence','Indicator explained'])
    with tabs[0]:
        left,right=st.columns([1,1.5])
        with left,st.container(border=True):
            st.subheader('Language composition')
            if analysis['languages']:st.plotly_chart(language_pie(analysis['languages']),width='stretch',key='scan_pie')
            else:empty('No language bytes reported in the analyzed repositories.')
        with right,st.container(border=True):
            st.subheader('Repository activity')
            st.caption('Latest push date per analyzed repository. Marker size represents stars; this is not a contribution history.')
            if repos:st.plotly_chart(activity_timeline(repos),width='stretch',key='scan_timeline')
            else:empty('This profile has no analyzable non-fork repositories.')
        st.subheader('Repository explorer')
        for repo in ordered_repos(repos,indicator):
            with st.expander(f"{repo['repo_name']}   ·   ★ {repo['stars_count']}   ·   {len({e['skill_id'] for e in repo['evidence']})} detected skills"):
                st.markdown(''.join(pill(n,'grey') for n in sorted({e['skill_name'] for e in repo['evidence']})) or 'No catalogued technologies detected.',unsafe_allow_html=True)
                st.caption(f"Default branch: {repo['default_branch']} · Forks: {repo['forks_count']} · Latest push: {repo['last_pushed_at'] or 'Not available'}")
                if repo['html_url']:st.link_button('View repository',repo['html_url'],key=f"repo_{repo['repo_id']}")
                st.dataframe(repo['languages'],hide_index=True,width='stretch')
    with tabs[1]:
        st.caption('Detected skills with links to their repository evidence.')
        if req_id:
            for label,items,kind in [('Matched requirements',indicator['matched'],''),('Evidence not found',indicator['missing'],'amber')]:
                st.markdown('**'+label+'**')
                st.markdown(''.join(pill(s['skill_name'],kind) for s in items) or 'None.',unsafe_allow_html=True)
        rows=[{'Repository':r['repo_name'],'Skill':e['skill_name'],'Artifact':e['artifact_type'],'File':e['file_path'],'Source':e['github_file_url']} for r in repos for e in r['evidence']]
        if rows:
            options=sorted({r['Skill'] for r in rows});selected=st.multiselect('Filter evidence by technology',options,key='evidence_filter')
            visible=[r for r in rows if not selected or r['Skill'] in selected]
            st.dataframe(visible,hide_index=True,width='stretch',column_config={'Source':st.column_config.LinkColumn('Source',display_text='Open file')})
        else:empty('No supported evidence was found in these repositories.')
    with tabs[2]:
        cols=st.columns(4)
        for col,(key,part) in zip(cols,indicator['breakdown'].items()):
            with col,st.container(border=True):
                st.caption(key.upper());st.markdown(f"### {part['points']:.2f} / {part['maximum']}");st.caption(part['explanation'])
        st.info('The month component uses distinct months represented by each repository’s most recent push. It does not measure regular contribution history. Tests, Docker, and CI are scored for presence only.')
def render():
    ws=workspace()
    hero('Talent explorer','Search GitHub and analyze developer profiles.','GITHIRE')
    with st.expander('Discover developers',expanded=False):
        with st.form('search_github'):
            query=st.text_input('GitHub search',placeholder='e.g. location:Pakistan language:Python',key='discovery_query')
            searched=st.form_submit_button('Search public profiles')
        if searched:
            try:
                with st.spinner('Searching profiles…'):st.session_state['search_results']=ws.search(query)
            except Exception as exc:error(exc)
        for item in st.session_state.get('search_results',[]):
            col1,col2=st.columns([4,1])
            col1.write('@'+item['username'])
            if col2.button('Select',key='discover_'+item['username']):st.session_state['scan_username']=item['username']
    left,right=st.columns([2,1])
    with left,st.form('scan_profile'):
        value=st.text_input('GitHub username',placeholder='octocat',key='scan_username')
        submitted=st.form_submit_button('Analyze profile',type='primary')
    with right:
        st.caption('Scan coverage')
        st.write('Up to 15 recently pushed non-fork repositories')
        with st.expander('What is included?'):st.write('Profiles, language bytes, dependency manifests and source paths.')
    if submitted:
        st.session_state.pop('candidate_preview', None)
        progress=st.progress(0,text='Loading profile…')
        try:
            snapshot=ws.preview(value,lambda i,total,name:progress.progress(i/max(total,1),text=f'Inspecting {name} ({i+1}/{total})'))
            st.session_state['candidate_preview']=snapshot
            progress.progress(1.0,text='Preview ready')
        except Exception as exc:error(exc)
        finally:progress.empty()
    snapshot=st.session_state.get('candidate_preview')
    if snapshot is not None:
        st.subheader('Developer preview')
        st.caption('Not saved. Save this developer to keep the profile or add it to an opportunity.')
        save_col,discard_col=st.columns(2)
        if save_col.button('Save candidate',type='primary',key='save_preview'):
            try:
                cid=ws.save_preview(snapshot)
                st.session_state['active_candidate']=cid
                st.session_state['saved_candidate_selector']=cid
                st.session_state.pop('candidate_preview',None)
                st.rerun()
            except Exception as exc:error(exc)
        if discard_col.button('Discard preview',key='discard_preview'):
            st.session_state.pop('candidate_preview',None)
            st.rerun()
        jobs=ws.jobs();job_ids=[None]+[j['req_id'] for j in jobs]
        rid=st.selectbox('Evaluate preview against an opportunity',job_ids,format_func=lambda v:'No opportunity selected' if v is None else next(j['title'] for j in jobs if j['req_id']==v),key='preview_eval_role')
        from application.services.recruitment_service import analyze_snapshot
        candidate_detail(analyze_snapshot(snapshot,ws.job(rid) if rid else None),ws,rid,preview=True)
        return
    candidates=ws.candidates()
    role_filter=st.selectbox('Filter saved developers by role',['All','Frontend','Backend','Full-Stack','Unclassified'],key='saved_role_filter')
    if role_filter!='All':
        candidates=[c for c in candidates if ws.analysis(c['candidate_id'])['track']==role_filter]
    if not candidates:empty('No saved developers match this view. Search a GitHub username or choose another role filter.');return
    ids=[c['candidate_id'] for c in candidates]
    cid=st.selectbox('Saved developer',ids,index=ids.index(st.session_state['active_candidate']) if st.session_state.get('active_candidate') in ids else 0,format_func=lambda v:next((c.get('display_name') or c['github_username'])+' · @'+c['github_username'] for c in candidates if c['candidate_id']==v),key='saved_candidate_selector')
    jobs=ws.jobs();job_ids=[None]+[j['req_id'] for j in jobs]
    rid=st.selectbox('Evaluate against an opportunity',job_ids,format_func=lambda v:'No opportunity selected' if v is None else next(j['title'] for j in jobs if j['req_id']==v),key='scan_eval_role')
    candidate_detail(ws.analysis(cid,rid),ws,rid)

if __name__=='__main__':render()

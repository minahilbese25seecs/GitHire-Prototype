from application.services.portfolio_review import comparison_languages
from html import escape
import streamlit as st
from application.services.recruitment_service import STAGES, export_applications
from application.ui.theme import hero,workspace,pill,empty,error,moneyless_score,person
from application.ui.charts import language_bar

def render():
    ws=workspace();jobs=ws.jobs()
    hero('Pipeline & compare','Manage stages, notes, and candidate comparisons.','GITHIRE')
    if not jobs:empty('Create an opportunity and source candidates to build a pipeline.');return
    rid=st.selectbox('Opportunity',[j['req_id'] for j in jobs],format_func=lambda v:next(j['title'] for j in jobs if j['req_id']==v),key='pipeline_role')
    all_apps=ws.applications(rid)
    apps=[a for a in all_apps if a['current_stage'] != 'Rejected']
    archived=[a for a in all_apps if a['current_stage'] == 'Rejected']
    if st.button('Recalculate indicators',help='Recalculate after refreshing snapshots or editing job skills.'):
        try:ws.refresh_scores(rid);st.rerun()
        except Exception as exc:error(exc)
    tabs=st.tabs(['Pipeline board','Compare developers','Recruiter notebook','Evidence report'])
    with tabs[0]:
        if not apps:empty('No candidates assigned to this role yet.')
        for start in (0,3):
            for col,stage in zip(st.columns(3),STAGES[:-1][start:start+3]):
                rows=[a for a in apps if a['current_stage']==stage]
                with col:
                    st.markdown(f'<div class="pipeline-head">{escape(stage)} · {len(rows)}</div>',unsafe_allow_html=True)
                    for a in rows:
                        st.markdown(f'<div class="pipeline-card"><strong>{escape(a["display_name"] or a["github_username"])}</strong><p>@{escape(a["github_username"])}</p>'+pill(moneyless_score(a['readiness_score']))+'</div>',unsafe_allow_html=True)
                    if not rows:st.caption('No applications at this stage.')
        if apps:
            with st.form('stage_change',border=False):
                aid=st.selectbox('Application',[a['app_id'] for a in apps],format_func=lambda v:next((a['display_name'] or a['github_username'])+' · '+a['current_stage'] for a in apps if a['app_id']==v))
                stage=st.selectbox('Move to stage',list(STAGES),index=None,placeholder='Choose a stage',help='Rejected archives this application; you can restore or delete it below.')
                move=st.form_submit_button('Update stage',type='primary')
            if move and stage:
                try:
                    ws.stage(aid,stage)
                    st.rerun()
                except Exception as exc:error(exc)
        with st.expander(f'Rejected candidates ({len(archived)})'):
            if not archived:st.caption('No archived candidates for this opportunity.')
            else:
                by_id={a['app_id']:a for a in archived}
                target=st.selectbox('Archived candidate',list(by_id),format_func=lambda v:(by_id[v]['display_name'] or by_id[v]['github_username'])+' · @'+by_id[v]['github_username'],key=f'archived_{rid}')
                a,b=st.columns(2)
                if a.button('Restore candidate',key=f'restore_{target}'):
                    try:ws.restore(target);st.rerun()
                    except Exception as exc:error(exc)
                with b.popover('Permanently delete'):
                    st.warning('Deletes this application, notes, stage history, drafts and interview questions. The saved profile is also removed if no other applications reference it.')
                    confirmed=st.checkbox('I understand this cannot be undone.',key=f'confirm_rejected_{target}')
                    if st.button('Confirm permanent deletion',disabled=not confirmed,key=f'delete_rejected_{target}'):
                        try:
                            ws.delete_rejected(target)
                            for k in list(st.session_state):
                                if k.startswith((f'interview_{ws.owner}_{target}_',f'drafts_{ws.owner}_{target}_')):
                                    st.session_state.pop(k,None)
                            st.rerun()
                        except Exception as exc:error(exc)
    with tabs[1]:
        if len(apps)<2:empty('Source at least two different developers for a side-by-side comparison.')
        else:
            if f'compare_{rid}' in st.session_state:
                st.session_state[f'compare_{rid}']=[v for v in st.session_state[f'compare_{rid}'] if v in {a['app_id'] for a in apps}]
            selected=st.multiselect('Compare 2–4 developers',[a['app_id'] for a in apps],default=[a['app_id'] for a in apps[:2]],max_selections=4,format_func=lambda v:next(a['display_name'] or a['github_username'] for a in apps if a['app_id']==v),key=f'compare_{rid}')
            if len(selected)<2:st.info('Select at least two candidates.')
            else:
                for col,aid in zip(st.columns(len(selected)),selected):
                    app=ws.application(aid);analysis=ws.analysis(app['candidate_id'],rid);ind=analysis['indicator']
                    with col,st.container(border=True):
                        person(analysis['profile']);st.write('');st.markdown(pill(analysis['track'],'purple'),unsafe_allow_html=True)
                        st.metric('Portfolio indicator',f"{ind['total']:.2f}/10")
                        st.caption(f"{len(ind['matched'])}/{len(ws.job(rid)['skills'])} requirements with evidence")
                        st.markdown('**Evidence found**')
                        st.markdown(''.join(pill(s['skill_name']) for s in ind['matched']) or 'None',unsafe_allow_html=True)
                        st.markdown('**Evidence not found**')
                        st.markdown(''.join(pill(s['skill_name'],'amber') for s in ind['missing']) or 'None',unsafe_allow_html=True)
                        st.plotly_chart(language_bar(comparison_languages(analysis)[:4]).update_traces(hovertemplate='%{y}: %{x:.1f}% weighted usage<extra></extra>'),width='stretch',key=f'compare_chart_{aid}')
                st.caption('Candidates are shown in your selected order. Missing evidence and public activity do not determine suitability.')
    with tabs[2]:
        if not apps:empty('Assign a candidate to this role to add recruitment notes.')
        else:
            aid=st.selectbox('Candidate notebook',[a['app_id'] for a in apps],format_func=lambda v:next(a['display_name'] or a['github_username'] for a in apps if a['app_id']==v),key='notebook_app')
            left,right=st.columns([1.2,1])
            with left:
                st.subheader('Recruiter notes')
                with st.form(f'add_note_{aid}',clear_on_submit=True):
                    text=st.text_area('Add a note',key=f'note_{aid}',placeholder='Questions to ask, evidence to verify, or next steps…',max_chars=12000)
                    add=st.form_submit_button('Save note',type='primary')
                if add:
                    try:ws.add_note(aid,text);st.rerun()
                    except Exception as exc:error(exc)
                for note in ws.notes(aid):
                    with st.container(border=True):
                        st.write(note['note_text']);st.caption(f"{note['full_name']} · {note['created_at']:%d %b %Y %H:%M} UTC")
            with right:
                st.subheader('Stage history')
                history=ws.audit(aid)
                if history:st.dataframe(history,hide_index=True,width='stretch')
                else:st.caption('No stage changes recorded yet.')
    with tabs[3]:
        st.subheader('Requisition evidence matrix')
        rows=[r for r in ws.matrix(rid) if r['app_id'] in {a['app_id'] for a in apps}]
        if rows:st.dataframe(rows,hide_index=True,width='stretch')
        else:empty('No applications to report.')
        st.download_button('Export pipeline CSV',export_applications(apps),file_name=f'githire_pipeline_{rid}.csv',mime='text/csv')

if __name__=='__main__':render()

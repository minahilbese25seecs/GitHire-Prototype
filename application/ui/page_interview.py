"""Interview preparation for candidates explicitly moved to Interview."""
from copy import deepcopy
import hashlib
import json
import streamlit as st
from application.services.interviews import (interview_context, interview_settings,
    generate_interview, validate_questions, canonical, previous_questions)
from application.ui.theme import hero, workspace, empty, error, pill

def render():
    ws=workspace()
    hero('Interview studio','Prepare technical questions from saved GitHub evidence.','GITHIRE')
    apps=ws.applications(stage='Interview')
    if not apps:
        empty('Move a candidate to Interview on the Pipeline Board to prepare questions.')
        return
    jobs={j['req_id']:j for j in ws.jobs() if any(a['req_id']==j['req_id'] for a in apps)}
    rid=st.selectbox('Opportunity',list(jobs),format_func=lambda v:jobs[v]['title'],key='interview_role')
    options={a['app_id']:a for a in apps if a['req_id']==rid}
    aid=st.selectbox('Candidate',list(options),format_func=lambda v:(options[v]['display_name'] or options[v]['github_username'])+' · @'+options[v]['github_username'],key=f'interview_app_{rid}')
    app=options[aid]; job=ws.job(rid)
    analysis=ws.analysis(app['candidate_id'],rid)
    data=interview_context(analysis,job)
    saved=ws.interview(aid)
    state=st.session_state
    prefix=f'interview_{ws.owner}_{aid}_'
    if prefix+'editor' not in state:
        state[prefix+'editor']=deepcopy(saved)
        state[prefix+'base']=deepcopy(saved)
        state[prefix+'version']=0
    def reset(rows,base):
        state[prefix+'editor']=deepcopy(rows)
        state[prefix+'base']=deepcopy(base)
        state[prefix+'version']+=1
        st.rerun()
    left,right=st.columns([1,2])
    with left,st.container(border=True):
        st.subheader('Candidate evidence')
        st.write(app['display_name'] or app['github_username'])
        st.caption('@'+app['github_username'])
        st.metric('Portfolio indicator',f"{analysis['indicator']['total']:.2f}/10")
        st.markdown('**Role evidence**')
        st.markdown(''.join(pill(s['skill_name']) for s in analysis['indicator']['matched']) or 'No matching evidence found.',unsafe_allow_html=True)
        st.markdown('**Repositories used for generation**')
        repo_urls={r['repo_name']:r.get('html_url') for r in analysis['repositories']}
        for repo in data['repositories']:
            with st.expander(repo['name']+' · ★ '+str(repo['stars'])):
                st.write(', '.join(repo['languages']) or 'No language data')
                if repo_urls.get(repo['name']):st.link_button('View repository',repo_urls[repo['name']])
                for e in repo['evidence']:st.caption(e['skill']+' · '+e['path'])
        if not data['repositories']:st.caption('No usable repository evidence. Refresh the GitHub snapshot in Talent explorer.')
    with right:
        st.subheader('Interview questions')
        if prefix+'message' in state:st.success(state.pop(prefix+'message'))
        cfg=interview_settings()
        editor=state[prefix+'editor']
        baseline=state[prefix+'base']
        stale=canonical(saved)!=canonical(baseline)
        if stale:
            st.warning('The saved questions changed in another session.')
            if st.button('Reload saved questions',key=prefix+'reload'):reset(saved,saved)
            return
        if not cfg.ai_api_key:st.caption('AI generation requires a key in application/.env. Saved questions remain editable.')
        can_generate=bool(cfg.ai_api_key and data['repositories'])
        cols=st.columns(2)
        generate=cols[0].button('Generate questions',type='primary',disabled=not can_generate or bool(editor),key=prefix+'generate')
        with cols[1]:
            with st.popover('Regenerate questions',disabled=not can_generate or not editor):
                st.write('Replace the current preview? Saved questions will not change until you save.')
                regenerate=st.button('Confirm regeneration',key=prefix+'regenerate')
        if generate or regenerate:
            # Cache only successful previews, scoped to this recruiter/application and model.
            signature=hashlib.sha256(json.dumps([cfg.ai_provider,cfg.ai_model,data],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
            cached=state.get(prefix+'cache')
            try:
                if not regenerate and cached and cached[0]==signature:
                    result=deepcopy(cached[1])
                else:
                    with st.spinner('Preparing interview questions…'):
                        prior=previous_questions(state.get(prefix+'history'),saved,editor,
                                                 cached[1] if cached and cached[0]==signature else None) if regenerate else None
                        result=generate_interview(data,cfg,previous=prior)
                    state[prefix+'history']=previous_questions(state.get(prefix+'history'),saved,editor,result)
                    state[prefix+'cache']=(signature,deepcopy(result))
                reset(result,saved)
            except Exception as exc:error(exc)
        if not editor:
            empty('Generate questions to review, edit and save an interview pack.')
            return
        st.caption('Questions are based on detected public repository evidence. Expected answers are guidance to verify in conversation.')
        version=state[prefix+'version']
        edited=[]
        for i,row in enumerate(editor):
            with st.expander(f"{i+1}. {row['question'][:90]}",expanded=i==0):
                st.caption('Repository: '+row['repository'])
                question=st.text_area('Question',row['question'],height=90,max_chars=700,key=f'{prefix}{version}_{i}_q')
                answer=st.text_area('Expected answer',row['expected_answer'],height=125,max_chars=1400,key=f'{prefix}{version}_{i}_a')
                edited.append(dict(repository=row['repository'],question=question,expected_answer=answer))
        state[prefix+'editor']=edited
        dirty=canonical(edited)!=canonical(saved)
        try:validate_questions(edited);valid=True
        except ValueError as exc:
            valid=False;st.caption(str(exc))
        st.caption('Unsaved preview' if dirty else 'Saved interview pack')
        a,b,c=st.columns(3)
        if a.button('Save questions' if not saved else 'Save changes',type='primary',disabled=not dirty or not valid,key=prefix+'save'):
            try:
                ws.save_interview(aid,edited,baseline)
                state[prefix+'message']='Interview questions saved.'
                reset(edited,edited)
            except Exception as exc:error(exc)
        if b.button('Discard changes',disabled=not dirty,key=prefix+'discard'):
            reset(saved,saved)
        if saved:
            with c.popover('Delete saved pack'):
                st.write('Permanently delete the saved interview questions?')
                if st.button('Confirm deletion',key=prefix+'delete'):
                    try:
                        ws.delete_interview(aid,baseline)
                        state.pop(prefix+'cache',None)
                        state.pop(prefix+'history',None)
                        state[prefix+'message']='Interview questions deleted.'
                        reset(None,None)
                    except Exception as exc:error(exc)
        copy_text='\n\n'.join(f"{i+1}. {r['question']}\nRepository: {r['repository']}\nExpected answer: {r['expected_answer']}" for i,r in enumerate(edited))
        with st.expander('Copy or download questions'):
            st.code(copy_text,language=None,wrap_lines=True)
            st.download_button('Download questions',copy_text,file_name=f'interview-{aid}.txt',mime='text/plain',key=prefix+'download')

if __name__=='__main__':render()

import streamlit as st
from application.ui.theme import hero,workspace,pill,empty,error
from application.services.ai_assistant import context,prompts
from application.services.portfolio_review import ordered_repos


from application.config.settings import get_settings

from application.services.validation import draft_key

FIELDS = ('candidate_summary', 'email_subject', 'email_body')


def values(row):
    return tuple(row.get(k) or '' for k in FIELDS)



def editor(ws, aid, kind):
    email = kind == 'Email'
    state = st.session_state
    prefix = f'drafts_{ws.owner}_{aid}_{kind}'
    rows = [d for d in ws.drafts(aid) if bool(d.get('email_body') or d.get('email_subject')) == email]
    labels = {0: 'New '+kind.lower()}
    for d in rows:
        title = d.get('email_subject') or d.get('email_body') or d.get('candidate_summary') or ''
        labels[d['draft_id']] = f"{title.strip()[:55]} · {d['generated_at']:%d %b %H:%M} · #{d['draft_id']}"
    picker = prefix+'_picker'
    if prefix+'_next' in state:
        state[picker] = state.pop(prefix+'_next')
    if state.get(picker) not in labels:
        state[picker] = 0
    did = st.selectbox('Saved drafts', list(labels), format_func=labels.get, key=picker) if rows else 0
    current = next((r for r in rows if r['draft_id'] == did), {})
    base = values(current)
    key = f'{prefix}_{did}'
    buf = state.setdefault(key, base)
    version = state.setdefault(key+'_version', 0)
    def reset(content, target=did):
        state[key] = content
        state[key+'_version'] += 1
        state[prefix+'_next'] = target
        st.rerun()
    if prefix+'_message' in state:
        st.success(state.pop(prefix+'_message'))
    actions = st.container()
    widget = f'{key}_{version}_'
    summary, subject, body = buf
    if summary or not email:
        summary = st.text_area('Candidate summary', summary, height=165, key=widget+'summary')
    if email:
        subject = st.text_input('Subject', subject, max_chars=255, key=widget+'subject')
        body = st.text_area('Email body', body, height=195, key=widget+'body')
    content = (summary, subject, body)
    state[key] = content
    normalized = draft_key(*content)
    duplicate = next((r for r in rows if r['draft_id'] != did and draft_key(*values(r)) == normalized), None)
    changed = normalized != draft_key(*base)
    valid = bool(body.strip() if email else summary.strip())
    if duplicate:
        st.info(f"Already saved as draft #{duplicate['draft_id']}.")
    elif changed:
        st.caption('Unsaved changes')
    with actions.container(horizontal=True):
        if st.button('Save changes' if did else 'Save draft', type='primary',
                     disabled=not valid or not changed or bool(duplicate), key=key+'_save'):
            try:
                fields = tuple(x.strip() or None for x in content)
                if did:
                    ws.edit_draft(aid, did, *fields)
                    target = did
                else:
                    target = ws.save_draft(aid, *fields)
                state[prefix+'_message'] = 'Changes saved.' if did else 'Draft saved.'
                reset(tuple(x or '' for x in fields) if did else ('','',''), target)
            except Exception as exc:
                error(exc)
        if st.button('Undo changes' if did else 'Discard', disabled=content == base, key=key+'_discard'):
            reset(base)
        if valid:
            text = (summary+'\n\n' if summary else '') + (f'Subject: {subject}\n\n{body}' if email else '')
            st.download_button('Download', text.strip(), f'{kind}-{aid}.txt', 'text/plain')
    if did:
        with st.popover('Delete draft'):
            st.write('Permanently remove this draft?')
            if st.button('Confirm deletion', key=key+'_delete'):
                try:
                    ws.delete_draft(aid, did)
                    state[prefix+'_message'] = 'Draft removed.'
                    reset(('','',''), 0)
                except Exception as exc:
                    error(exc)

def render():
    ws=workspace();apps=[a for a in ws.applications() if a['current_stage']!='Rejected']
    hero('Outreach studio','Generate, review, and save summaries and email drafts.','GITHIRE')
    cfg=get_settings()
    if not apps:empty('Source a candidate to an opportunity first. Drafts use that candidate’s saved evidence and job requirements.');return
    aid=st.selectbox('Candidate and opportunity',[a['app_id'] for a in apps],format_func=lambda v:next((a['display_name'] or a['github_username'])+' → '+a['title'] for a in apps if a['app_id']==v),key='outreach_app')
    app=ws.application(aid);left,right=st.columns([1,1.65])
    with left,st.container(border=True):
        st.subheader('Candidate evidence')
        analysis=ws.analysis(app['candidate_id'],app['req_id']);job=ws.job(app['req_id'])
        st.write(app['display_name'] or app['github_username']);st.caption('@'+app['github_username'])
        st.markdown(pill(job['role_track'],'purple'),unsafe_allow_html=True)
        st.markdown('**Evidence for this role**')
        st.markdown(''.join(pill(s['skill_name']) for s in analysis['indicator']['matched']) or 'No matching evidence found.',unsafe_allow_html=True)
        st.markdown('**Repositories in context**')
        for r in ordered_repos(analysis['repositories'],analysis['indicator'])[:4]:st.write('↳ '+r['repo_name'])
        with st.expander('Inspect predefined prompts'):
            data=context(analysis,job)
            for kind in ('summary','email'):
                system,user=prompts(data,kind);st.caption(kind.title());st.code(system+'\n\n'+user,language=None)
    with right:
        col1,col2=st.columns(2)
        summary=col1.button('Generate candidate summary',type='primary',width='stretch')
        email=col2.button('Generate email draft',width='stretch')
        state = st.session_state
        selector = f'outreach_type_{aid}'
        if summary or email:
            kind = 'Summary' if summary else 'Email'
            state[selector] = kind
            prefix = f'drafts_{ws.owner}_{aid}_{kind}'
            key = prefix+'_0'
            state[prefix+'_next'] = 0
            if any(state.get(key, ())):
                st.warning('Your unsaved preview is below. Save or discard it before generating another.')
            elif not cfg.ai_api_key:
                st.warning('Set AI_API_KEY in application/.env and restart GitHire.')
            else:
                try:
                    with st.spinner('Generating '+kind.lower()+'…'):
                        result = ws.draft(aid,kind.lower())
                    state[key] = values(result)
                    state[key+'_version'] = state.get(key+'_version',0)+1
                except Exception as exc:
                    error(exc)
        kind = st.radio('Editor',['Summary','Email'],horizontal=True,key=selector,label_visibility='collapsed')
        editor(ws,aid,kind)
        st.caption('Only saved drafts are retained. GitHire does not send emails.')


if __name__=='__main__':render()

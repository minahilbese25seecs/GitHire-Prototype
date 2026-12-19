import streamlit as st
from application.ui.theme import hero,workspace,card,pill,empty,error

def _fields(skills,prefix,job=None):
    job=job or {};lookup={s['skill_id']:s['skill_name'] for s in skills};initial=job.get('skills',[])
    title=st.text_input('Opportunity title',value=job.get('title',''),placeholder='e.g. Python Backend Developer',max_chars=200,key=prefix+'title')
    tracks=['Frontend','Backend','Full-Stack']
    track=st.selectbox('Role track',tracks,index=tracks.index(job.get('role_track','Frontend')),key=prefix+'track')
    left,right=st.columns(2)
    with left:mandatory=st.multiselect('Mandatory skills',list(lookup),help='Mandatory skills count 1.5 times as much as preferred skills.',default=[s['skill_id'] for s in initial if s['priority']=='Mandatory'],format_func=lookup.get,key=prefix+'mandatory')
    with right:preferred=st.multiselect('Preferred skills',list(lookup),default=[s['skill_id'] for s in initial if s['priority']=='Preferred'],format_func=lookup.get,key=prefix+'preferred')
    return title,track,mandatory,preferred

def _requirements(mandatory,preferred):
    if set(mandatory)&set(preferred):raise ValueError('A skill cannot be both mandatory and preferred.')
    return [{'skill_id':sid,'priority':priority} for values,priority in [(mandatory,'Mandatory'),(preferred,'Preferred')] for sid in values]

@st.dialog('Opportunity', width='large')
def role_form(rid=None):
    ws=workspace()
    job=ws.job(rid) if rid else {}
    with st.form(f'role_{rid}',border=False):
        title,track,mandatory,preferred=_fields(ws.skills(),f'role_{rid}_',job)
        status=st.radio('Status',['Open','Closed'],horizontal=True,index=int(job.get('status')=='Closed')) if rid else 'Open'
        left,right=st.columns(2)
        save=left.form_submit_button('Save changes' if rid else 'Create role',type='primary')
        cancel=right.form_submit_button('Cancel')
    if cancel:
        st.rerun()
    if save:
        try:
            skills=_requirements(mandatory,preferred)
            if status=='Open' and any(r['req_id']!=rid and r['title'].casefold().strip()==title.casefold().strip() and r['role_track']==track for r in ws.jobs('Open')):
                raise ValueError('This role is already open. Edit it on the board.')
            if rid:
                ws.edit_job(rid,title,track,status,skills)
            else:
                ws.create_job(title,track,skills)
            st.session_state['role_notice']='Role updated.' if rid else 'Role created.'
            st.session_state['next_filter']=status
            st.rerun()
        except Exception as exc:
            error(exc)
    if rid:
        with st.expander('Delete empty role'):
            confirm=st.checkbox('Permanently delete this role')
            if st.button('Delete role',disabled=not confirm):
                try:
                    ws.delete_job(rid)
                    st.rerun()
                except Exception as exc:
                    error(exc)


def render():
    ws=workspace()
    hero('Opportunities','Create jobs and select required skills.','GITHIRE')
    if 'role_notice' in st.session_state:
        st.success(st.session_state.pop('role_notice'))
    if 'next_filter' in st.session_state:
        st.session_state['job_filter']=st.session_state.pop('next_filter')
    left,right=st.columns([4,1],vertical_alignment='bottom')
    status=left.segmented_control('Show roles',['All','Open','Closed'],default='All',key='job_filter')
    if right.button('+ New role',type='primary',width='stretch'):
        role_form()
    jobs=ws.jobs(None if status=='All' else status)
    if not jobs:
        empty('No roles here. Choose New role to create one.')
    for start in range(0,len(jobs),3):
        for col,row in zip(st.columns(3),jobs[start:start+3]):
            job=ws.job(row['req_id'])
            with col,st.container(border=True):
                st.markdown(pill(job['role_track'],'purple')+pill(job['status'],'' if job['status']=='Open' else 'grey'),unsafe_allow_html=True)
                st.subheader(job['title'])
                st.caption(f"{row['candidate_count']} candidates")
                for priority,color in [('Mandatory',''),('Preferred','grey')]:
                    tags=''.join(pill(s['skill_name'],color) for s in job['skills'] if s['priority']==priority)
                    if tags:
                        st.caption(priority)
                        st.markdown(tags,unsafe_allow_html=True)
                if st.button('Edit role',key=f"edit_{row['req_id']}"):
                    role_form(row['req_id'])


if __name__=='__main__':render()

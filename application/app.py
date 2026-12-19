"""Run from the project root: python -m streamlit run application/app.py"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import streamlit as st
from application.runtime import missing_dependencies, install_dependencies

st.set_page_config(page_title='GitHire | Developer Recruitment',page_icon='◈',layout='wide',initial_sidebar_state='expanded')

# Direct `streamlit run` must not bypass dependency setup. Run this before
# importing services, repositories, MySQL, chart pages or the theme.
missing = missing_dependencies()
if missing:
    with st.spinner('Installing missing application packages…'):
        result = install_dependencies(missing)
    if result:
        st.error('Required packages could not be installed. The terminal contains the installation error. Check internet access and restart the app to retry.')
        st.stop()
    remaining = missing_dependencies()
    if remaining:
        st.error('Packages were installed, but this Python process cannot load them yet. Stop Streamlit with Ctrl+C and run python start.py to restart.')
        st.stop()

from application.config.settings import get_settings
from application.services.recruitment_service import Workspace,authenticate,register
from application.ui.theme import install,hero,error

install();get_settings()

def auth_screen():
    hero('Welcome to GitHire','Sign in to manage jobs and discover developers.','GITHIRE')
    col1,col2=st.columns([1.15,1])
    with col1:
        st.subheader('Developer recruitment')
        st.write('Explore GitHub profiles, compare skills, and manage your shortlist.')
    with col2,st.container(border=True):
        login,signup=st.tabs(['Sign in','Create account'])
        with login,st.form('login'):
            email=st.text_input('Email',key='login_email');password=st.text_input('Password',type='password',key='login_password')
            submitted=st.form_submit_button('Open workspace',type='primary',width='stretch')
        if submitted:
            try:
                user=authenticate(email,password)
                if user:
                    st.session_state['user']=user;st.session_state['workspace']=Workspace(user);st.rerun()
                else:st.error('Email or password is incorrect.')
            except Exception as exc:error(exc)
        with signup,st.form('register'):
            name=st.text_input('Full name');new_email=st.text_input('Email address');new_password=st.text_input('Choose a password',type='password',help='At least 10 characters.')
            confirmation=st.text_input('Confirm password',type='password')
            create=st.form_submit_button('Create recruiter account',width='stretch')
        if create:
            try:
                if new_password!=confirmation:raise ValueError('Passwords do not match.')
                register(name,new_email,new_password);st.success('Account created. Sign in to open your workspace.')
            except Exception as exc:error(exc)

with st.sidebar:
    st.markdown('<div class="brand">Git<b>Hire</b><span style="font-size:14px"> ◈</span></div><div class="brand-small">Evidence-led recruitment</div>',unsafe_allow_html=True)

if 'user' not in st.session_state:
    auth_screen();st.stop()
if 'workspace' not in st.session_state:
    st.session_state['workspace']=Workspace(st.session_state['user'])

with st.sidebar:
    st.divider();st.caption('YOUR WORKSPACE');st.write(st.session_state['workspace'].recruiter['full_name'])

pages=st.navigation([
    st.Page('ui/page_overview.py',title='Workspace overview',icon=':material/space_dashboard:',default=True),
    st.Page('ui/page_requisitions.py',title='Opportunities',icon=':material/work_outline:'),
    st.Page('ui/page_candidate_scan.py',title='Talent explorer',icon=':material/person_search:'),
    st.Page('ui/page_compare_pipeline.py',title='Pipeline & compare',icon=':material/view_kanban:'),
    st.Page('ui/page_interview.py',title='Interview studio',icon=':material/quiz:'),
    st.Page('ui/page_outreach.py',title='Outreach studio',icon=':material/edit_note:'),
])
with st.sidebar:
    st.divider()
    settings=get_settings()
    st.caption('GitHub: token configured' if settings.github_token else 'GitHub: public access')
    if st.button('Sign out',width='stretch'):
        st.session_state.clear();st.rerun()
try:pages.run()
except Exception as exc:error(exc)

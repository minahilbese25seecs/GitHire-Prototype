"""Shared visual language. Escape all external strings before HTML rendering."""
from html import escape
import streamlit as st

CSS='''
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
html,body,[class*="css"],[data-testid="stApp"] {font-family:'DM Sans',sans-serif;}
h1,h2,h3,h4 {font-family:'Manrope',sans-serif!important;letter-spacing:-.035em;}
.block-container {max-width:1460px;padding:3.8rem 2.5rem 1.8rem;}
[data-testid="stSidebar"] {background:#11283c;}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3,[data-testid="stSidebar"] p,[data-testid="stSidebar"] label,[data-testid="stSidebar"] span,[data-testid="stSidebar"] a {color:#e7f0f7!important;}
[data-testid="stSidebar"] [data-baseweb="select"] span {color:#11283c!important;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {color:#a8c0d0!important;}
[data-testid="stSidebarNav"] a {border-radius:10px;margin:4px 0;padding:10px!important;}
[data-testid="stSidebarNav"] a[aria-current="page"] {background:#22495b!important;}
[data-testid="stSidebar"] button {background:#23485c;color:white;border-color:#3f6375;}
[data-testid="stMetric"] {background:#fff;border:1px solid #e3eaf0;border-radius:16px;padding:12px 16px;box-shadow:0 4px 18px #213b5010;}
[data-testid="stMetricLabel"] p {font-size:.78rem!important;text-transform:uppercase;letter-spacing:.09em;color:#6b7e8d;}
[data-testid="stMetricValue"] {font-family:'Manrope',sans-serif;font-weight:800;color:#173247;}
[data-testid="stVerticalBlockBorderWrapper"]>div {border-radius:16px!important;}
.stButton>button,.stDownloadButton>button {border-radius:9px;font-weight:600;min-height:42px;}
button[kind="primary"] {background:#087f76!important;border-color:#087f76!important;}
[data-testid="stTabs"] [role="tablist"] {gap:22px;border-bottom:1px solid #dce6ee;margin-bottom:5px;}
[data-testid="stTabs"] [role="tab"] {font-weight:600;padding:12px 3px;}
.hero {position:relative;overflow:hidden;background:linear-gradient(115deg,#142f45 0%,#154e60 72%,#116c6a 100%);padding:17px 25px;border-radius:15px;color:#fff;margin-bottom:8px;}
.hero:after {content:'';position:absolute;width:300px;height:300px;border:45px solid #ffffff09;border-radius:50%;right:-60px;top:-120px;pointer-events:none;}
.eyebrow {font-size:10px;font-weight:800;letter-spacing:.19em;text-transform:uppercase;color:#90dfd2;margin-bottom:5px;}
.hero h1 {color:white;font-size:1.8rem;line-height:1.15;margin:0 0 4px;font-weight:800;}
.hero p {color:#c7dae5;max-width:760px;font-size:.95rem;margin:0;line-height:1.65;}
.brand {font-family:'Manrope',sans-serif;font-size:28px;font-weight:800;letter-spacing:-1px;color:white;padding:3px 0;}
.brand b {color:#5bd9bf;}.brand-small {color:#9eb9ca;font-size:11px;text-transform:uppercase;letter-spacing:.15em;margin-bottom:25px;}
.card {background:white;border:1px solid #e1e9f0;border-radius:16px;padding:14px;margin-bottom:6px;min-height:100px;}
.card h3 {font-size:1.1rem;margin:12px 0 10px;line-height:1.4;color:#183649;}
.card p {font-size:13px;color:#718391;margin:6px 0;}
.pill {display:inline-block;padding:5px 10px;border-radius:6px;background:#e2f4ef;color:#097868;font-size:10px;letter-spacing:.04em;font-weight:700;margin:3px 5px 3px 0;}
.pill.purple {background:#eeeafb;color:#6d51a6;}.pill.amber {background:#fff1db;color:#9c641c;}.pill.grey {background:#edf1f5;color:#637489;}
.section-kicker {font-size:11px;letter-spacing:.14em;color:#8c9eab;text-transform:uppercase;font-weight:700;margin-bottom:5px;}
.person {display:flex;gap:18px;align-items:center;}.avatar {width:68px;height:68px;border-radius:18px;display:flex;align-items:center;justify-content:center;background:linear-gradient(140deg,#b9e8dd,#d6e4f7);color:#17536a;font-size:23px;font-weight:800;flex-shrink:0;}
.person>div:last-child {min-width:0;flex:1;}.person h2 {overflow-wrap:anywhere;font-size:23px;margin:0;color:#15364b;}.person p {color:#78909f;margin:4px 0;font-size:13px;}
.micro {font-size:12px;color:#7d8c9a;line-height:1.6;}.subscore {font-size:25px;font-weight:800;color:#0c8079;}
.empty {border:1px dashed #bdcdd9;border-radius:16px;text-align:center;padding:18px;color:#6c8293;}
.pipeline-head {font-size:11px;font-weight:800;text-transform:uppercase;letter-spacing:.06em;border-top:3px solid #1a9d91;padding:13px 0;color:#36566c;}
.pipeline-card {border:1px solid #e1e9f0;background:#fff;border-radius:10px;padding:13px;margin:8px 0;min-height:90px;}
.pipeline-card strong {font-size:13px;color:#1c3a50;}.pipeline-card p {font-size:11px;color:#8a9ba8;margin:5px 0;}
.footer {text-align:center;color:#8e9eaa;font-size:11px;letter-spacing:.03em;padding:35px 0 0;}
@media(max-width:760px){.block-container{padding:3.8rem 1rem 1rem;}.hero{padding:24px;}.hero h1{font-size:1.7rem;}}
[data-testid="stVerticalBlock"]{gap:.72rem}
[data-testid="stForm"]{padding:16px;border-radius:12px}
[data-testid="stTabs"] [role="tab"]{padding:7px 3px}
[data-testid="stTabs"] [role="tablist"]{overflow-x:auto}
.pipeline-card{min-height:0;padding:9px 12px}
.pipeline-card p{margin:2px 0}
</style>
'''

def install():st.markdown(CSS,unsafe_allow_html=True)
def hero(title,description,kicker='THE DEVELOPER RECRUITMENT WORKSPACE'):
    st.markdown(f'<div class="hero"><div class="eyebrow">{escape(kicker)}</div><h1>{escape(title)}</h1><p>{escape(description)}</p></div>',unsafe_allow_html=True)
def pill(text,kind=''):return f'<span class="pill {kind}">{escape(str(text))}</span>'
def card(title,subtitle='',badges=()):
    st.markdown(f'<div class="card">'+''.join(pill(t,k) for t,k in badges)+f'<h3>{escape(title)}</h3><p>{escape(subtitle)}</p></div>',unsafe_allow_html=True)
def section(title,caption=''):
    st.subheader(title)
    if caption:st.caption(caption)
def empty(text):st.markdown(f'<div class="empty">{escape(text)}</div>',unsafe_allow_html=True)
def person(profile):
    name=profile.get('display_name') or profile['github_username'];initials=''.join(w[0] for w in name.split()[:2]).upper()
    st.markdown(f'<div class="person"><div class="avatar">{escape(initials)}</div><div><h2>{escape(name)}</h2><p>@{escape(profile["github_username"])} · {escape(profile.get("location") or "Location not provided")}</p></div></div>',unsafe_allow_html=True)
def workspace():return st.session_state['workspace']
def moneyless_score(value):return 'Recalculate' if value is None else f'{float(value):.2f}/10'
def error(exc):
    if type(exc).__module__.startswith('mysql.'):
        st.error('Could not connect to or update MySQL. Check the database service and your .env settings.')
    else:st.error(str(exc))

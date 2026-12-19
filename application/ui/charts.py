"""Plotly charts consume normalized service output, never GitHub responses."""
from collections import Counter
import plotly.graph_objects as go
from application.services.metrics_engine import _date

COLORS=['#11998e','#6480d5','#a185c9','#efb158','#6cbbcf','#e18994','#7f9aab']

def _style(fig,height=250):
    fig.update_layout(height=height,margin=dict(t=20,b=20,l=10,r=10),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(family='Arial',size=12,color='#6d8293'),legend=dict(orientation='h',y=-.12),colorway=COLORS)
    return fig

def language_pie(rows):
    fig=go.Figure(go.Pie(labels=[r['language_name'] for r in rows],values=[r['total_bytes'] for r in rows],hole=.70,sort=False,textinfo='none',marker=dict(colors=COLORS,line=dict(color='#fff',width=3)),hovertemplate='%{label}<br>%{percent}<extra></extra>'))
    fig.add_annotation(text='LANGUAGES',x=.5,y=.5,showarrow=False,font=dict(size=11,color='#607e91'))
    return _style(fig)

def language_bar(rows):
    fig=go.Figure(go.Bar(x=[float(r['language_percentage'] or 0) for r in rows],y=[r['language_name'] for r in rows],orientation='h',marker_color=COLORS,hovertemplate='%{y}: %{x:.1f}%<extra></extra>'))
    fig.update_xaxes(range=[0,100],ticksuffix='%',gridcolor='#e8eef3');fig.update_yaxes(autorange='reversed')
    return _style(fig,max(220,len(rows)*36))

def activity_timeline(repositories):
    points=sorted([(_date(r['last_pushed_at']),r['repo_name'],r['stars_count']) for r in repositories if r.get('last_pushed_at')],key=lambda x:x[0])
    fig=go.Figure(go.Scatter(x=[p[0] for p in points],y=[p[1] for p in points],mode='markers',marker=dict(size=[min(25,9+p[2]**.5) for p in points],color='#149f92',line=dict(color='white',width=2)),hovertemplate='%{y}<br>Latest push: %{x|%d %b %Y}<extra></extra>'))
    fig.update_xaxes(gridcolor='#e8eef3');return _style(fig,225)

def score_ring(score):
    fig=go.Figure(go.Pie(values=[score,max(0,10-score)],hole=.82,marker=dict(colors=['#0d9488','#e7eef3']),textinfo='none',hoverinfo='skip',sort=False,direction='clockwise',rotation=0,showlegend=False))
    fig.add_annotation(text=f'<b>{score:.2f}</b><br><span style="font-size:11px">OUT OF 10</span>',x=.5,y=.5,showarrow=False,font=dict(size=35,color='#163c50'))
    return _style(fig,190)

def pipeline_chart(applications):
    from application.services.recruitment_service import STAGES
    STAGES=STAGES[:-1]
    counts=Counter(a['current_stage'] for a in applications)
    fig=go.Figure(go.Bar(x=[counts[s] for s in STAGES],y=list(STAGES),orientation='h',marker=dict(color=COLORS),text=[counts[s] for s in STAGES],textposition='outside',hovertemplate='%{y}: %{x}<extra></extra>'))
    fig.update_yaxes(autorange='reversed');fig.update_xaxes(dtick=1,gridcolor='#e8eef3');return _style(fig,245)

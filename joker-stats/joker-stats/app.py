from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).parent
st.set_page_config(page_title='Joker Stats | ჯოკერი', page_icon='♠', layout='wide')
st.title('♠ JOKER STATS | ჯოკერი')
st.caption('Paper scoresheets. Real rivalries. All-time statistics.')
r = pd.read_csv(ROOT / 'data/results.csv')
h = pd.read_csv(ROOT / 'data/hands.csv')
if r.duplicated(['game_id','player']).any() or h.duplicated(['game_id','hand','player']).any():
    st.error('Duplicate game or hand records. Correct the CSV files.'); st.stop()
r['win'] = r.placement.eq(1).astype(int)
# Explicit team membership: never infer teams from equal scores.
TEAMS = {
    5: {'Giorgi': 'Tsevans', 'Daylin': 'Tsevans'},
    8: {'Daylin': 'Naylin', 'Natalie': 'Naylin', 'Rowan': 'Groomers', 'Sofia': 'Groomers'},
}
r['side'] = [TEAMS.get(g, {}).get(p, p) for g, p in zip(r.game_id, r.player)]
r['players'] = r.groupby('game_id').side.transform('nunique')
r['last'] = r.placement.eq(r.groupby('game_id').placement.transform('max')).astype(int)
formats = st.sidebar.multiselect('Game format', sorted(r.players.unique()), default=sorted(r.players.unique()), format_func=lambda x:f'{x} competing sides')
ids = sorted(r.loc[r.players.isin(formats),'game_id'].unique())
selected = st.sidebar.multiselect('Games', ids, default=ids)
r = r[r.game_id.isin(selected)].copy(); h = h[h.game_id.isin(selected)].copy()
include = st.sidebar.checkbox('Include provisional hand records', value=True)
if not include: h = h[h.status.eq('verified')]
if r.empty: st.info('Select at least one game.'); st.stop()
if h.status.eq('provisional').any(): st.warning('Hand transcription and penalty counts are provisional. Final scores are taken directly from the paper.')
players = sorted(r.player.unique())
a = r.groupby('player').agg(Games=('game_id','nunique'), Wins=('win','sum'), Average=('final_score','mean'), Best=('final_score','max'), Worst=('final_score','min'), Placement=('placement','mean'), Last=('last','sum'))
a['Win rate %'] = 100*a.Wins/a.Games
p = h.groupby('player').agg(Penalties=('penalty','sum'), Hands=('hand','count'))
a = a.join(p)
a['Penalty rate %'] = 100*a.Penalties/a.Hands
a['Penalties/game'] = a.Penalties/a.Games
# Missing hand data stays unknown; game totals are never recomputed from transcription.
a = a.sort_values(['Wins','Win rate %','Average'],ascending=False)
cols = ['Games','Wins','Win rate %','Average','Best','Worst','Placement','Last','Penalties','Penalty rate %','Penalties/game']
fmt = {c:'%.1f' for c in ['Win rate %','Average','Best','Worst','Placement','Penalty rate %','Penalties/game']}
page = st.sidebar.radio('Navigate',['Leaderboard','Player profiles','Compare players','Game archive','Hall of Fame'])

def show_table(df):
    st.dataframe(df, use_container_width=True, column_config={k:st.column_config.NumberColumn(format=v) for k,v in fmt.items() if k in df.columns})

def chart(df,x,y,kind='bar',**kwargs):
    fig = (px.bar if kind=='bar' else px.line)(df,x=x,y=y,**kwargs)
    fig.update_layout(margin=dict(l=10,r=10,t=35,b=10),legend_title_text='')
    st.plotly_chart(fig,use_container_width=True)

if page=='Leaderboard':
    c=st.columns(4)
    c[0].metric('Games recorded',r.game_id.nunique()); c[1].metric('Players',len(players)); c[2].metric('Highest score',f'{r.final_score.max():.1f}'); c[3].metric('Recorded ხიშტი',int(h.penalty.sum()) if len(h) else '—')
    st.subheader('All-time standings'); show_table(a[cols])
    left,right=st.columns(2)
    with left: chart(a.reset_index(),'player','Win rate %',title='Win percentage')
    with right: chart(a.reset_index(),'player','Penalties',title='ხიშტი leaderboard')
    st.caption('Wins and win rates count shared first places as wins. Penalty rates use available hand records only.')
elif page=='Player profiles':
    name=st.selectbox('Player',players); s=a.loc[name]; d=r[r.player.eq(name)].sort_values('game_id')
    c=st.columns(4); c[0].metric('Games',int(s.Games)); c[1].metric('Wins',int(s.Wins)); c[2].metric('Win rate',f'{s["Win rate %"]:.1f}%'); c[3].metric('Average score',f'{s.Average:.1f}')
    show_table(a.loc[[name],cols]); chart(d,'game_id','final_score','line',markers=True,title='Score history')
    places=d.placement.value_counts().sort_index().rename_axis('Place').reset_index(name='Games'); chart(places,'Place','Games',title='Finishing positions')
    pulkas=[x for x in d.columns if x.startswith('pulka_')]; means=d[pulkas].mean().rename_axis('Pulka').reset_index(name='Average score'); chart(means,'Pulka','Average score',title='Average pulka performance')
elif page=='Compare players':
    names=st.multiselect('Players',players,default=players[:2]); show_table(a.loc[names,cols])
    if len(names)>=2:
        shared=r[r.player.isin(names)].groupby('game_id').player.nunique(); common=shared[shared.eq(len(names))].index
        d=r[r.game_id.isin(common)&r.player.isin(names)]
        st.metric('Games together',len(common))
        if not d.empty:
            chart(d.sort_values('game_id'),'game_id','final_score','line',color='player',markers=True,title='Head-to-head scores')
            show_table(d.groupby('player').agg(Wins=('win','sum'),Average=('final_score','mean'),Placement=('placement','mean')))
        else: st.info('No shared games in this selection.')
elif page=='Game archive':
    gid=st.selectbox('Game',sorted(r.game_id.unique()),format_func=lambda v:f'Game #{v:03d}'); d=r[r.game_id.eq(gid)].sort_values('placement'); hh=h[h.game_id.eq(gid)]
    show_table(d.drop(columns=['win','last','players']).set_index('player'))
    pulkas=sorted([c for c in d if c.startswith('pulka_')],key=lambda v:int(v.split('_')[1]))
    progress=[]
    for _,row in d.iterrows():
        total=0; progress.append(dict(player=row.player,stage='Start',score=0))
        for col in pulkas:
            if pd.notna(row[col]):
                total+=row[col]; progress.append(dict(player=row.player,stage=col.replace('pulka_','Pulka '),score=round(total,1)))
    chart(pd.DataFrame(progress),'stage','score','line',color='player',markers=True,title='Game progression')
    if not hh.empty:
        st.subheader('Individual hands'); stage=st.selectbox('Pulka',['All']+sorted(hh.pulka.unique().tolist()))
        if stage!='All': hh=hh[hh.pulka.eq(stage)]
        hh=hh.copy(); hh['Entry']=hh.apply(lambda x:f'{x.bid:g} → '+('ხიშტი' if x.penalty==1 else (f'{x.recorded_points:.1f}' if pd.notna(x.recorded_points) else '?')),axis=1)
        st.dataframe(hh.pivot(index=['pulka','hand'],columns='player',values='Entry'),use_container_width=True)
    st.caption('Bonus statistics (პრემია) are not tracked.')
else:
    st.subheader('Hall of Fame')
    best=r.loc[r.final_score.idxmax()]; worst=r.loc[r.final_score.idxmin()]
    c=st.columns(2); c[0].metric(f'Highest score · {best.player}',f'{best.final_score:.1f}'); c[1].metric(f'Lowest score · {worst.player}',f'{worst.final_score:.1f}')
    st.write('Most wins: **'+', '.join(a.index[a.Wins.eq(a.Wins.max())])+'**')
    if a.Penalties.notna().any(): st.write('ხიშტის მეფე: **'+', '.join(a.index[a.Penalties.eq(a.Penalties.max())])+'**')
    margins=[]
    for gid,d in r.groupby('game_id'):
        sides = d.groupby('side', as_index=False).agg(
            final_score=('final_score', 'max'),
            members=('player', lambda names: ' & '.join(names))
        ).sort_values('final_score', ascending=False)
        if len(sides) > 1:
            first, second = sides.iloc[0], sides.iloc[1]
            margin = round(first.final_score - second.final_score, 1)
            margins.append({'Game': gid, 'Player': first.members if margin > 0 else 'Tie', 'Margin': margin})
    if margins: st.subheader('Winning margins'); st.dataframe(pd.DataFrame(margins).sort_values('Margin',ascending=False),hide_index=True,use_container_width=True)
st.sidebar.caption('Read-only dashboard · No live score entry')

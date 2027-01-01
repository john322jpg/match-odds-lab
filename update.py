import csv,io,os,json,math,datetime as dt,urllib.request
L={'en.1':'Premier League','es.1':'La Liga','it.1':'Serie A','de.1':'Bundesliga','fr.1':'Ligue 1'}
D=dt.date.fromisoformat
BASE=os.environ.get('BASE','https://www.football-data.co.uk')
CODE={'en.1':'E0','es.1':'SP1','it.1':'I1','de.1':'D1','fr.1':'F1'}
TODAY=dt.date.today(); Y=TODAY.year-(TODAY.month<7)
SEASONS=[f'{y%100:02d}{(y+1)%100:02d}' for y in (Y-2,Y-1,Y)]
def rows(path):
    q=urllib.request.Request(f'{BASE}/{path}',headers={'User-Agent':'Mozilla/5.0'})
    text=urllib.request.urlopen(q,timeout=60).read().decode('utf-8-sig','replace')
    return [r for r in csv.DictReader(io.StringIO(text)) if r.get('HomeTeam')]
def day(x): return dt.datetime.strptime(x,'%d/%m/%Y' if len(x)==10 else '%d/%m/%y').date()
UP=rows('fixtures.csv')
def fit(ms,now):
    T={t for m in ms for t in m[1:3]}; a={t:1. for t in T}; d=dict(a)
    W=[(0.5**((now-m[0]).days/240),*m[1:]) for m in ms]
    tw=sum(w[0] for w in W); h=sum(w[0]*w[3] for w in W)/tw; v=sum(w[0]*w[4] for w in W)/tw
    for _ in range(25):
        for side in (0,1):
            n={t:3*1.35 for t in T}; q=dict(n)
            for w,x,y,g,k in W:
                if side==0:
                    n[x]+=w*g; q[x]+=w*h*d[y]; n[y]+=w*k; q[y]+=w*v*d[x]
                else:
                    n[y]+=w*g; q[y]+=w*h*a[x]; n[x]+=w*k; q[x]+=w*v*a[y]
            (a if side==0 else d).update({t:n[t]/q[t] for t in T})
    return h,v,a,d
def blend(ms,w):
    c=sum(m[3]+m[4] for m in ms)/max(1,sum(m[5]+m[6] for m in ms))
    return [(*m[:3],(1-w)*m[3]+w*c*m[5],(1-w)*m[4]+w*c*m[6]) for m in ms]
def probs(h,v,a,d,x,y):
    l=h*a.get(x,.85)*d.get(y,1.15); m=v*a.get(y,.85)*d.get(x,1.15); r=[0,0,0]
    P=lambda k,u:math.exp(-u)*u**k/math.factorial(k)
    for i in range(11):
        for j in range(11): r[0 if i>j else 1 if i==j else 2]+=P(i,l)*P(j,m)
    return r
out={};hit=n=home=sn=sh=0
for c,name in L.items():
    done=[];cur=set()
    for season in SEASONS:
        for r in rows(f'mmz4281/{season}/{CODE[c]}.csv'):
            if season==SEASONS[-1]: cur|={r['HomeTeam'],r['AwayTeam']}
            if r.get('FTHG') and r.get('FTAG'): done.append((day(r['Date']),r['HomeTeam'],r['AwayTeam'],int(r['FTHG']),int(r['FTAG']),float(r.get('HST') or r['FTHG']),float(r.get('AST') or r['FTAG'])))
    fx=[[str(day(r['Date'])),r['HomeTeam'],r['AwayTeam']] for r in UP if r['Div']==CODE[c] and day(r['Date'])>=TODAY]
    cur|={t for f in fx for t in f[1:]}
    done.sort()
    if not done: continue
    best=None
    for w in (0,.3,.6):
        cache={};err=0;res_=[]
        for m in done[-250:]:
            wk=m[0]-dt.timedelta(m[0].weekday())
            if wk not in cache: cache[wk]=fit(blend([z for z in done if z[0]<wk],w),wk)
            p=probs(*cache[wk],m[1],m[2]); res=0 if m[3]>m[4] else 1 if m[3]==m[4] else 2
            err-=math.log(max(p[res]/sum(p),1e-9))
            res_.append((p.index(max(p))==res,res==0,max(p)/sum(p)))
        if not best or err<best[0]: best=(err,w,res_)
    _,w,res_=best; print(name,'shots weight',w)
    for ok,hw,top in res_:
        hit+=ok; home+=hw; n+=1
        if top>=.6: sn+=1; sh+=ok
    h,v,a,d=fit(blend(done,w),TODAY)
    out[name]={'h':h,'v':v,'last':str(done[-1][0]),'season':bool(cur),'t':{t:[round(a.get(t,.85),3),round(d.get(t,1.15),3)] for t in sorted(cur or a)},'fx':sorted(fx)}
    print(name,len(done),done[-1][0],len(fx),bool(cur))
S={'n':n,'hit':round(100*hit/n),'home':round(100*home/n),'sn':sn,'sh':round(100*sh/max(1,sn))}
print(S)
os.makedirs('site',exist_ok=True)
HTML='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>Match Odds Lab</title>
<meta name="claude:search" content="A football match predictor for five European leagues. Pick two teams to see win, draw and loss chances and likely scores from a goals model, with its tested hit rate. A soccer prediction calculator.">
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Barlow:wght@400;600&display=swap" rel="stylesheet">
<style>:root{--bg:#0d1b14;--fg:#e8f1eb;--card:#15291f;--turf:#3fae6d;--away:#e8ab2d;--draw:#8b9a91;color-scheme:dark;background:var(--bg);box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 Barlow,sans-serif}main{max-width:620px;margin:auto;padding:20px 16px}
h1,h2,.big{font-family:"Barlow Condensed",sans-serif;line-height:1.1}h1{font-size:2.6rem;margin:0 0 8px}
select,button{min-height:46px;font:inherit;color:var(--fg);background:var(--card);border:1px solid var(--draw);border-radius:6px;padding:10px;width:100%;margin:4px 0}
button{cursor:pointer;text-align:left}.two{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.bar{display:flex;height:22px;margin:8px 0}.big{font-size:2.4rem}.nav{display:grid;grid-template-columns:52px 1fr 52px;gap:8px;align-items:center;text-align:center}.nav button{text-align:center}*{box-sizing:border-box}.o{display:grid;grid-template-columns:1fr 1fr 1fr;text-align:center}</style></head><body><main>
<h1>Match Odds Lab</h1><p id="rec"></p>
<h2>Strongest picks of the day</h2><div class="nav"><button id="prev" aria-label="Previous day">‹</button><b id="dayname"></b><button id="next" aria-label="Next day">›</button></div><div id="picks"></div><h2>Check a match</h2><label>League<select id="l"></select></label><div class="two"><label>Home team<select id="h"></select></label><label>Away team<select id="a"></select></label></div>
<div id="out" aria-live="polite"></div><h2>Fixtures in this league</h2><div id="fx"></div><p id="note"></p></main>
<script>const D=__D__,S=__S__,$=i=>document.getElementById(i);
const opt=(e,a)=>e.replaceChildren(...a.map(x=>new Option(x)));
const l=$('l'),h=$('h'),a=$('a'),rec=$('rec'),note=$('note');
rec.textContent=`Tested on ${S.n} past matches, the top pick was right ${S.hit}% of the time. Always picking the home side would have scored ${S.home}%. Picks rated 60% or higher won ${S.sh}% of ${S.sn} tests.`;
const pois=(k,u)=>{let p=Math.exp(-u);for(let i=1;i<=k;i++)p*=u/i;return p};
function show(){const L=D[l.value],x=h.value,y=a.value,o=$('out');if(x===y){o.textContent='Choose two different teams.';return}
const X=L.t[x],Y=L.t[y],m=L.h*X[0]*Y[1],n=L.v*Y[0]*X[1];let r=[0,0,0],over=0,both=0,s=[],t=0;
for(let i=0;i<11;i++)for(let j=0;j<11;j++){const p=pois(i,m)*pois(j,n);t+=p;r[i>j?0:i<j?2:1]+=p;if(i+j>2)over+=p;if(i&&j)both+=p;s.push([p,i+'–'+j])}
const pc=v=>Math.round(100*v/t)+'%';s.sort((a,b)=>b[0]-a[0]);
o.innerHTML=`<div class="o">${['Home win','Draw','Away win'].map((k,i)=>`<div><div class="big">${pc(r[i])}</div>${k}</div>`).join('')}</div><div class="bar">${['turf','draw','away'].map((c,i)=>`<span style="flex:${r[i]};background:var(--${c})"></span>`).join('')}</div><p>Likeliest scores: ${s.slice(0,3).map(q=>q[1]+' ('+pc(q[0])+')').join(', ')}<br>Over 2.5 goals: ${pc(over)}<br>Both teams score: ${pc(both)}</p>`}
function league(){const L=D[l.value],T=Object.keys(L.t);opt(h,T);opt(a,T);a.selectedIndex=1;
$('fx').replaceChildren(...L.fx.map(f=>{const b=document.createElement('button');b.textContent=`${f[0]}: ${f[1]} v ${f[2]}`;b.onclick=()=>{h.value=f[1];a.value=f[2];show();$('out').scrollIntoView()};return b}));
if(!L.fx.length)$('fx').textContent='No upcoming fixtures in this data. Choose two teams above.';
note.textContent=`Results up to ${L.last}${L.season?'':' (current season not available, so the team list is out of date)'}. Data: football-data.co.uk. The model uses goals only, not injuries, line-ups or transfers, and is rebuilt once a day. Don’t bet money you can’t afford to lose.`;show()}
opt(l,Object.keys(D));l.onchange=league;h.onchange=a.onchange=show;league();
const ALL=Object.entries(D).flatMap(([name,L])=>L.fx.map(([date,x,y])=>{const X=L.t[x],Y=L.t[y],m=L.h*X[0]*Y[1],n=L.v*Y[0]*X[1],r=[0,0,0];for(let i=0;i<11;i++)for(let j=0;j<11;j++)r[i>j?0:i<j?2:1]+=pois(i,m)*pois(j,n);const t=r[0]+r[1]+r[2],k=r.indexOf(Math.max(...r));return{name,date,x,y,p:r[k]/t,tip:[x+' to win','Draw',y+' to win'][k]}}));
const now=new Date().toLocaleDateString('en-CA'),days=[...new Set(ALL.map(m=>m.date))].filter(d=>d>=now).sort();let di=0;
function day(){const d=days[di];$('prev').disabled=di<=0;$('next').disabled=di>=days.length-1;
$('dayname').textContent=d?new Date(d+'T12:00').toDateString():'No upcoming fixtures yet';
$('picks').replaceChildren(...ALL.filter(m=>m.date===d).sort((a,b)=>b.p-a.p).slice(0,10).map(m=>{const b=document.createElement('button');b.textContent=`${m.x} v ${m.y} (${m.name}): ${m.tip}, ${Math.round(100*m.p)}%`;b.onclick=()=>{l.value=m.name;league();h.value=m.x;a.value=m.y;show();$('out').scrollIntoView()};return b}))}
$('prev').onclick=()=>{di--;day()};$('next').onclick=()=>{di++;day()};day();</script></body></html>'''
open('site/index.html','w').write(HTML.replace('__D__',json.dumps(out,ensure_ascii=False)).replace('__S__',json.dumps(S)))

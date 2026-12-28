"""Render a public contribution calendar. Keep the last good file if GitHub is unavailable."""
import datetime as dt
import json, os, urllib.request
from pathlib import Path
from collections import Counter
from html import escape

def render(user):
    weeks=user['contributionsCollection']['contributionCalendar']['weeks']
    days=[d for w in weeks for d in w['contributionDays']]
    today=dt.datetime.now(dt.timezone.utc).date()
    active={dt.date.fromisoformat(d['date']) for d in days if d['contributionCount']}
    end=today if today in active else today-dt.timedelta(days=1)
    streak=0
    while end-dt.timedelta(days=streak) in active:
        streak+=1
    counts=Counter(r['primaryLanguage']['name'] for r in user['repositories']['nodes'] if r['primaryLanguage'])
    top=' · '.join(k for k,n in counts.most_common(3)) or '—'
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="300" viewBox="0 0 1080 300"><rect width="1080" height="300" rx="20" fill="#14162f"/>']
    def label(x,y,size,value,color):
        out.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-family="Arial,sans-serif">{escape(str(value))}</text>')
    for x,name,val in [(30,'Contributions',sum(d['contributionCount'] for d in days)),(292,'Streak (UTC)',str(streak)+' days'),(547,'Top languages by repo',top)]:
        label(x,38,22,name,'#c3bfff')
        label(x,79,28,val,'#fff4d4')
    for i,w in enumerate(weeks):
        for day in w['contributionDays']:
            n=day['contributionCount']
            color=['#303359','#6853aa','#ae63ce','#ff8595','#ffcf84'][sum(n>=t for t in (1,3,6,10))]
            out.append(f'<rect x="{30+i*19}" y="{103+day["weekday"]*19}" width="16" height="16" rx="4" fill="{color}"><title>{day["date"]} · {n}</title></rect>')
    label(30,273,20,days[0]['date']+'  —  '+days[-1]['date'],'#c3bfff')
    # Follow the calendar from week to week in alternating directions.
    path='M38 111'+''.join((' V225' if i%2==0 else ' V111')+(' h19' if i<len(weeks)-1 else '') for i in range(len(weeks)))
    for i in reversed(range(9)):
        out.append(f'<circle r="{7-i*.38}" fill="#70ffe1" opacity="{1-i*.085}"><animateMotion path="{path}" begin="-{1.2-i*.07}s" dur="34s" repeatCount="indefinite"/></circle>')
    out.append('</svg>')
    return ''.join(out)

if __name__=='__main__':
    query='''{user(login:"mithun-26"){contributionsCollection{contributionCalendar{weeks{contributionDays{weekday date contributionCount}}}} repositories(first:100,privacy:PUBLIC,ownerAffiliations:[OWNER],isFork:false,orderBy:{field:PUSHED_AT,direction:DESC}){nodes{primaryLanguage{name}}}}}'''
    req=urllib.request.Request('https://api.github.com/graphql',data=json.dumps({'query':query}).encode(),headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=30) as response:
        payload=json.load(response)
    if payload.get('errors'):
        raise RuntimeError(payload['errors'])
    Path('assets/activity.svg').write_text(render(payload['data']['user']))

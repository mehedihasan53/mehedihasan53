"""Generate a public-only GitHub activity card. No third-party services."""
import datetime as dt
import json
import os
import urllib.request
from collections import Counter
from html import escape
from pathlib import Path

def query(data):
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": data}).encode(),
        headers={"Authorization":"Bearer "+os.environ["GH_TOKEN"],"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if payload.get("errors"):
        raise RuntimeError(payload["errors"][0]["message"])
    return payload["data"]["user"]

def fetch():
    data=query("""{user(login:"mehedihasan53"){
      contributionsCollection {
        totalCommitContributions
        contributionCalendar {totalContributions weeks {contributionDays {date contributionCount weekday}}}
      }
    }}""")
    cursor="null"
    repos=[]
    while True:
        page=query("""{user(login:"mehedihasan53"){
            repositories(first:80,after:%s,privacy:PUBLIC,ownerAffiliations:[OWNER],isFork:false){
              nodes {primaryLanguage {name}}
              pageInfo {hasNextPage endCursor}
            }}}""" % cursor)["repositories"]
        repos.extend(page["nodes"])
        if not page["pageInfo"]["hasNextPage"]:
            return data["contributionsCollection"],repos
        cursor=json.dumps(page["pageInfo"]["endCursor"])

def render(stats,repos):
    cal=stats["contributionCalendar"]
    weeks=cal["weeks"]
    days=[d for w in weeks for d in w["contributionDays"]]
    assert days and len(weeks)<=54
    streak=best=0
    for d in days:
        streak=streak+1 if d["contributionCount"] else 0
        best=max(streak,best)
    langs=Counter(r["primaryLanguage"]["name"] for r in repos if r["primaryLanguage"])
    def label(x,y,size,text,color="#e9f2ff"):
        return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}">{escape(str(text))}</text>'
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="284" viewBox="0 0 900 284" font-family="Arial,sans-serif"><rect width="900" height="284" fill="#0c1527" rx="22"/>']
    svg.append(label(30,40,24,'GITHUB   /   '+days[0]['date']+'   —   '+days[-1]['date'],'#77deff'))
    for i,(k,v) in enumerate([("Contributions",cal["totalContributions"]),("Commits",stats["totalCommitContributions"]),("Public repos",len(repos)),("Streak · days",streak),("Best · days",best)]):
        svg.extend([label(30+i*173,110,43,v),label(30+i*173,149,23,k,"#b7c7e2")])
    svg.append(label(30,205,21,'Primary language by public repository · excludes forks','#abbfea'))
    svg.append(label(30,253,25,'     ·     '.join(f'{k[:14]} ({v})' for k,v in langs.most_common(3))))
    return ''.join(svg)+'</svg>'

def isometric(stats):
    """Draw seven rows of day columns, with height scaled by activity."""
    weeks=stats["contributionCalendar"]["weeks"]
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="345" viewBox="0 0 1080 345"><rect width="1080" height="345" rx="22" fill="#0c1527"/>',
           '<text x="36" y="42" font-family="Arial,sans-serif" font-size="19" fill="#9bdeff">CONTRIBUTIONS   /   ONE COLUMN PER DAY</text>']
    route=[]
    for i,week in enumerate(weeks):
        row=[]
        for d in week['contributionDays']:
            n=d['contributionCount']
            x=145+i*17-d['weekday']*17
            y=140+i*2+d['weekday']*10
            h=min(85,3+n*5)
            top=['#344566','#4578c8','#51c2ff','#8a9cff','#a4f5e0'][min(n.bit_length(),4)]
            parts.append(f'<g transform="translate({x} {y-h})"><path fill="#213554" d="M-15 0l15 5v{h}l-15 -5Z"/><path fill="#395ca0" d="M15 0L0 5v{h}l15 -5Z"/><path fill="{top}" d="M-15 0L0 -5L15 0L0 5Z"/></g>')
            row.append(f'{x} {y-h}')
        route.extend(row[::-1] if i%2 else row)
    line='M'+'L'.join(route)
    parts.append(f'<path d="{line}" pathLength="1000" fill="none" stroke="#e6faff" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="16 1000"><animate attributeName="stroke-dashoffset" from="16" to="-1000" dur="42s" repeatCount="indefinite"/></path>')
    return ''.join(parts)+'</svg>'

if __name__=="__main__":
    stats,repos=fetch()
    Path("assets/activity.svg").write_text(render(stats,repos), encoding="utf-8")
    Path("assets/contributions-3d.svg").write_text(isometric(stats), encoding="utf-8")

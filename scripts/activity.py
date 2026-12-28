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
        totalCommitContributions totalPullRequestContributions
        contributionCalendar {totalContributions weeks {contributionDays {date contributionCount weekday}}}
      }
    }}""")
    cursor="null"
    repos=[]
    while True:
        page=query("""{user(login:"mehedihasan53"){
            repositories(first:80,after:%s,privacy:PUBLIC,ownerAffiliations:[OWNER],isFork:false){
              nodes {stargazerCount primaryLanguage {name}}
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
    stars=sum(r["stargazerCount"] for r in repos)
    def label(x,y,size,text,color="#e9f2ff"):
        return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}">{escape(str(text))}</text>'
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 390" font-family="Arial,sans-serif"><rect width="1080" height="390" fill="#0c1527" rx="22"/>']
    svg.append(label(36,38,18,'GITHUB   /   '+days[0]['date']+'   —   '+days[-1]['date'],'#77deff'))
    for i,(k,v) in enumerate([("Contributions",cal["totalContributions"]),("Commits",stats["totalCommitContributions"]),("Pull requests",stats["totalPullRequestContributions"]),("Streak · days",streak),("Best · days",best)]):
        svg.extend([label(36+i*205,92,35,v),label(36+i*205,119,18,k,"#b7c7e2")])
    for i,w in enumerate(weeks):
        for d in w["contributionDays"]:
            n=d["contributionCount"]
            color=["#1d3049","#265da5","#407fea","#60c7fa","#89f8db"][min(n.bit_length(),4)]
            svg.append(f'<rect x="{36+i*18.8:.1f}" y="{148+18*d["weekday"]}" width="15" height="15" rx="3" fill="{color}"/>')
    svg.append('<rect x="32" y="144" width="4" height="130" rx="2" fill="#e2fcff" opacity=".48"><animate attributeName="x" values="32;1044;32" dur="18s" repeatCount="indefinite"/></rect>')
    svg.append(label(36,312,19,f'{len(repos)} public, non-fork repositories   /   {stars} stars   /   Primary languages by repository','#abbfea'))
    svg.append(label(36,354,21,'     ·     '.join(f'{k} ({v})' for k,v in langs.most_common(4))))
    return ''.join(svg)+'</svg>'

if __name__=="__main__":
    Path("assets/activity.svg").write_text(render(*fetch()), encoding="utf-8")

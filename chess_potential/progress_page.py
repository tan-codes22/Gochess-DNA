"""Student progress tracking page (/progress).

Shows real saved Chess DNA reports as a rating-progress timeline, plus an
interactive weekly-goals / streak tracker persisted in the browser
(localStorage) so a student keeps their momentum between visits.
"""

from __future__ import annotations

import json
from . import ui


def render_progress(reports: list[dict]) -> str:
    # newest first already; build a small rating timeline from saved reports
    pts = [(r.get("player", "—"), r.get("estimate"), r.get("saved_at"))
           for r in reports if r.get("estimate")]
    have = len(pts) > 0

    if have:
        latest = pts[0][1]
        first = pts[-1][1]
        delta = latest - first
        delta_txt = (f'+{delta}' if delta >= 0 else f'{delta}')
        rows = "".join(
            f'<tr><td>{p}</td><td class="num">{e}</td>'
            f'<td><a class="btn btn-ghost btn-sm" href="/report/{r.get("id","")}">Open</a></td></tr>'
            for (p, e, _), r in zip(pts, reports)
        )
        history_card = f"""
<div class="card pad-lg">
  <h2>Rating history</h2>
  <p class="desc">Every saved Chess DNA report, newest first.</p>
  <div class="kpis" style="margin-bottom:16px">
    <div class="kpi"><div class="label">Latest strength</div><div class="val">{latest}</div></div>
    <div class="kpi"><div class="label">Since first report</div><div class="val">{delta_txt}</div><div class="sub">Elo change</div></div>
    <div class="kpi"><div class="label">Reports saved</div><div class="val">{len(pts)}</div></div>
  </div>
  <table><thead><tr><th>Player / report</th><th class="num">Est. strength</th><th></th></tr></thead>
  <tbody>{rows}</tbody></table>
</div>"""
    else:
        history_card = """
<div class="card pad-lg">
  <div class="empty">
    <div class="ico">📈</div>
    <h3>No saved reports yet</h3>
    <p>Analyze a player and hit <b>Save report</b> to start tracking progress over time.</p>
    <div style="margin-top:16px"><a class="btn btn-primary" href="/#search">Analyze a player</a></div>
  </div>
</div>"""

    body = f"""
<section class="pagehero"><div class="container">
  <div class="eyebrow reveal">Student progress</div>
  <h1 class="reveal">Track your improvement</h1>
  <p class="reveal">Your saved reports, weekly goals and study streak — all in one place. Consistency beats
     intensity: small daily progress compounds into rating gains.</p>
</div></section>

<section class="section"><div class="container">
  <div class="grid2">
    {history_card}
    <div class="stack">
      <div class="card pad-lg">
        <h2>Study streak</h2>
        <p class="desc">Tick a day when you train. Keep the chain alive!</p>
        <div class="prog-hd">
          <div class="ring" id="ring"><div class="inner"><b id="streakNum">0</b><span>day streak</span></div></div>
          <div>
            <div class="streak" id="week"></div>
            <p class="muted" style="font-size:12.5px;margin-top:10px">This week · click a day to mark it done</p>
          </div>
        </div>
      </div>
      <div class="card pad-lg">
        <h2>This week's goals</h2>
        <p class="desc">A balanced training week. Check them off as you go.</p>
        <div id="goals"></div>
        <div style="margin-top:14px"><a class="btn btn-primary btn-sm" href="/join#form">Join a class to get a plan →</a></div>
      </div>
    </div>
  </div>
</div></section>
<script>{PROGRESS_JS}</script>
"""
    return ui.page("My Progress · Gochess", body, active="progress")


PROGRESS_JS = """
const DAYS=['M','T','W','T','F','S','S'];
const GOALS=['Solve 20 tactics puzzles','Review one of your own games','Study a key endgame position',
  'Play 2 longer games (15+ min)','Watch/read one lesson','Spend 15 min on opening prep'];
const wk=document.getElementById('week');
let done=JSON.parse(localStorage.getItem('gc_days')||'[]');
let goals=JSON.parse(localStorage.getItem('gc_goals')||'[]');
function streak(){let s=0;for(let i=6;i>=0;i--){if(done.includes(i))s++;else if(i<new Date().getDay()||true)break;}
  // simple: count consecutive from latest marked
  s=0;for(let i=6;i>=0;i--){if(done.includes(i))s++;else break;}return s;}
function renderDays(){wk.innerHTML='';DAYS.forEach((d,i)=>{
  const el=document.createElement('div');el.className='d'+(done.includes(i)?' on':'');el.textContent=d;
  el.onclick=()=>{done.includes(i)?done=done.filter(x=>x!==i):done.push(i);
    localStorage.setItem('gc_days',JSON.stringify(done));renderDays();updateRing();};
  wk.appendChild(el);});}
function updateRing(){const n=done.length;document.getElementById('streakNum').textContent=n;
  document.getElementById('ring').style.setProperty('--p',Math.round(n/7*100));}
function renderGoals(){const g=document.getElementById('goals');g.innerHTML='';
  GOALS.forEach((t,i)=>{const on=goals.includes(i);
    const row=document.createElement('div');row.className='goal'+(on?' done':'');
    row.innerHTML=`<div class="chk${on?' done':''}">✓</div><div class="gt">${t}</div>`;
    row.querySelector('.chk').onclick=()=>{goals.includes(i)?goals=goals.filter(x=>x!==i):goals.push(i);
      localStorage.setItem('gc_goals',JSON.stringify(goals));renderGoals();};
    g.appendChild(row);});}
renderDays();updateRing();renderGoals();
"""

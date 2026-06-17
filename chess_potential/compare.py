"""Compare Two Players — a two-player search form and a side-by-side report
(KPIs, DNA radar overlay, head-to-head skill bars and a verdict)."""

from __future__ import annotations

import json
from . import ui


def render_compare_form(prefill_platform: str = "lichess", prefill_user: str = "") -> str:
    body = f"""
<section class="section">
  <div class="container" style="max-width:760px">
    <div class="eyebrow">Head-to-head</div>
    <h2 class="big">Compare two players</h2>
    <p class="lead">Pull both profiles live and see who's stronger, axis by axis.</p>

    <div class="searchcard" style="margin-top:22px">
      <div class="grid2" style="gap:16px">
        <div>
          <h4 style="font-size:13px;color:var(--muted);margin-bottom:8px">Player 1</h4>
          <div class="seg" data-seg="1">
            <button type="button" data-p="lichess" class="active">Lichess</button>
            <button type="button" data-p="chesscom">Chess.com</button>
          </div>
          <input id="u1" placeholder="Username" value="{prefill_user}" autocomplete="off" style="width:100%;padding:13px 15px;border:1px solid var(--border);border-radius:11px;font-size:15px;font-family:var(--font)"/>
        </div>
        <div>
          <h4 style="font-size:13px;color:var(--muted);margin-bottom:8px">Player 2</h4>
          <div class="seg" data-seg="2">
            <button type="button" data-p="lichess" class="active">Lichess</button>
            <button type="button" data-p="chesscom">Chess.com</button>
          </div>
          <input id="u2" placeholder="Username" autocomplete="off" style="width:100%;padding:13px 15px;border:1px solid var(--border);border-radius:11px;font-size:15px;font-family:var(--font)"/>
        </div>
      </div>
      <div class="field" style="margin-top:16px">
        <input id="maxg" type="number" value="60" min="10" max="200" style="max-width:140px"/>
        <button class="btn btn-primary" id="goCmp" style="flex:1">Compare players →</button>
      </div>
      <div class="err" id="err"></div>
    </div>
  </div>
</section>
<script>
const seg1=document.querySelector('[data-seg="1"]'),seg2=document.querySelector('[data-seg="2"]');
let p1='{prefill_platform}',p2='lichess';
function wire(seg,set){{seg.addEventListener('click',e=>{{const b=e.target.closest('button');if(!b)return;
  [...seg.children].forEach(x=>x.classList.remove('active'));b.classList.add('active');set(b.dataset.p);}});}}
wire(seg1,v=>p1=v);wire(seg2,v=>p2=v);
[...seg1.children].forEach(x=>x.classList.toggle('active',x.dataset.p===p1));
async function run(){{
  const a=document.getElementById('u1').value.trim(),b=document.getElementById('u2').value.trim();
  const err=document.getElementById('err');err.style.display='none';
  if(!a||!b){{err.textContent='Enter both usernames.';err.style.display='block';return;}}
  document.getElementById('ovMsg').textContent='Comparing players…';
  document.getElementById('ovSub').textContent='Fetching both profiles';
  document.getElementById('overlay').classList.add('show');
  const q=new URLSearchParams({{platform:p1,username:a,platform2:p2,username2:b,max:document.getElementById('maxg').value||'60'}});
  try{{const r=await fetch('/compare?'+q.toString());const t=await r.text();
    if(!r.ok){{let m=t;try{{m=JSON.parse(t).error;}}catch(e){{}}throw new Error(m||('Error '+r.status));}}
    document.open();document.write(t);document.close();
  }}catch(e){{document.getElementById('overlay').classList.remove('show');err.textContent=e.message;err.style.display='block';}}
}}
document.getElementById('goCmp').addEventListener('click',run);
</script>
"""
    return ui.page("Compare players · Gochess Chess DNA", body, active="compare", with_charts=False)


_AXES = ["Tactics", "Calculation", "Positional", "Openings", "Endgames", "Time Mgmt", "Consistency", "Activity"]


def render_compare(a: dict, b: dict) -> str:
    payload = json.dumps({"a": a, "b": b}, default=float)
    head = "<script>window.__CMP__=" + payload + ";</script>"

    body = """
<div class="container">
  <div class="toolbar">
    <a class="btn btn-ghost btn-sm" href="/">← Home</a>
    <a class="btn btn-ghost btn-sm" href="/compare">New comparison</a>
    <span class="spacer"></span>
    <button class="btn btn-ghost btn-sm" onclick="window.print()">📄 PDF</button>
  </div>
  <div style="margin:8px 0 22px"><span class="pill teal">⚖ Head-to-head</span>
    <h1 style="font-size:30px;margin-top:10px" id="cmpTitle"></h1></div>

  <div class="grid2"><div class="card" id="cardA"></div><div class="card" id="cardB"></div></div>

  <div class="card" style="margin-top:20px"><h2>DNA Overlay</h2>
    <p class="desc">Skill fingerprints superimposed.</p>
    <div class="chartbox"><canvas id="radar"></canvas></div></div>

  <div class="card" style="margin-top:20px"><h2>Axis-by-Axis</h2>
    <p class="desc">Who leads on each competency.</p><div id="axisBars"></div></div>

  <div class="card simple" style="margin-top:20px"><h2>📖 Verdict</h2><div id="verdict"></div></div>
</div>
<script>
const {a,b}=window.__CMP__;
const C={teal:'#14B8CC',slate:'#2B4A54',good:'#15A47A',bad:'#E0544B',grid:'#EEF2F4',muted:'#5C6B72',ink:'#15303A'};
Chart.defaults.color=C.muted;Chart.defaults.font.family="Inter,sans-serif";
const AX=__AXES__;
function pcard(r){return `<h2>${r.player}</h2>
  <div class="kpis" style="margin-top:10px;grid-template-columns:1fr 1fr">
   <div class="kpi"><div class="label">Estimated</div><div class="val">${r.current_strength.estimate}</div><div class="sub">CI ${r.current_strength.ci_low}–${r.current_strength.ci_high}</div></div>
   <div class="kpi"><div class="label">Ceiling</div><div class="val">${r.potential_model.potential_ceiling}</div><div class="sub">peak potential</div></div>
   <div class="kpi"><div class="label">Velocity</div><div class="val">${r.features.improvement_velocity_elo_per_month}<span class="unit"> /mo</span></div><div class="sub">improvement</div></div>
   <div class="kpi"><div class="label">Style</div><div class="val" style="font-size:18px">${(r.gm_comparison&&r.gm_comparison[0]?r.gm_comparison[0].name.split(' ').pop():'—')}</div><div class="sub">GM match</div></div>
  </div>`;}
document.getElementById('cardA').innerHTML=pcard(a);
document.getElementById('cardB').innerHTML=pcard(b);
document.getElementById('cmpTitle').textContent=`${a.player}  vs  ${b.player}`;

new Chart(document.getElementById('radar'),{type:'radar',data:{labels:Object.keys(a.features.dna),datasets:[
  {label:a.player,data:Object.values(a.features.dna),backgroundColor:'rgba(20,184,204,.16)',borderColor:C.teal,borderWidth:2,pointBackgroundColor:C.teal},
  {label:b.player,data:Object.values(b.features.dna),backgroundColor:'rgba(43,74,84,.12)',borderColor:C.slate,borderWidth:2,pointBackgroundColor:C.slate}]},
  options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{position:'top',labels:{usePointStyle:true,boxWidth:8}}},
   scales:{r:{min:0,max:100,grid:{color:C.grid},angleLines:{color:C.grid},pointLabels:{color:C.ink,font:{size:11}},ticks:{display:false}}}}});

let aw=0,bw=0;
document.getElementById('axisBars').innerHTML=AX.map(ax=>{
  const va=a.features.dna[ax]||0,vb=b.features.dna[ax]||0;if(va>vb)aw++;else if(vb>va)bw++;
  const lead=va>=vb?C.teal:C.slate;
  return `<div class="rowbar"><div class="lab">${ax}</div>
   <div class="track" style="display:flex"><div style="width:${va}%;background:${C.teal};height:100%;opacity:${va>=vb?1:.5}"></div></div>
   <div class="pct" style="width:90px;color:${lead}">${va} v ${vb}</div></div>`;}).join('');

const stronger = a.current_strength.estimate>=b.current_strength.estimate?a:b;
const faster = a.features.improvement_velocity_elo_per_month>=b.features.improvement_velocity_elo_per_month?a:b;
document.getElementById('verdict').innerHTML=
  `<p style="font-size:15.5px;line-height:1.7"><b>${stronger.player}</b> is currently stronger
   (${stronger.current_strength.estimate} vs ${(stronger===a?b:a).current_strength.estimate}).
   <b>${faster.player}</b> is improving faster (${faster.features.improvement_velocity_elo_per_month} Elo/month).
   On the 8 skill axes, ${a.player} leads ${aw}, ${b.player} leads ${bw}.</p>`;
</script>
"""
    body = body.replace("__AXES__", json.dumps(_AXES))
    return ui.page(f"Compare · {a.get('player','A')} vs {b.get('player','B')}",
                   body, active="compare", head_extra=head, with_charts=True)

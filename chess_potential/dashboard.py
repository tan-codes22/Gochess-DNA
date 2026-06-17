"""Render the analysis results into the premium Chess DNA report (light SaaS UI).

Produces the full report body (toolbar + all advanced report sections + the
mandatory "In Simple English") wrapped in the shared app shell from `ui.py`.
Every toolbar button is wired to a real action / route.
"""

from __future__ import annotations

import json
from . import ui

_REPORT_JS = r"""
const DATA = window.__DATA__;
const C = {teal:'#14B8CC', tealStrong:'#0E97A8', slate:'#2B4A54', good:'#15A47A',
           warn:'#C98A12', bad:'#E0544B', grid:'#EEF2F4', muted:'#5C6B72', ink:'#15303A'};
Chart.defaults.color = C.muted;
Chart.defaults.font.family = "Inter,-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif";
Chart.defaults.font.size = 12;

const $ = id => document.getElementById(id);
function pcolor(p){return p>0.66?C.good:p>0.33?C.warn:C.bad;}
function bar(label,pct,color,valText){
  return `<div class="rowbar"><div class="lab">${label}</div>
    <div class="track"><div class="fill" style="width:${Math.max(2,Math.min(100,pct))}%;background:${color}"></div></div>
    <div class="pct">${valText}</div></div>`;
}
function toast(msg){const t=$('toast');t.textContent=msg||'Done';t.classList.add('show');setTimeout(()=>t.classList.remove('show'),1800);}

// ---------------- header / source ----------------
$('pname').textContent = DATA.player;
$('psub').textContent = `${DATA.features.n_games} games analyzed · listed rating ${DATA.features.current_rating} · ${DATA.features.improvement_velocity_elo_per_month} Elo/month trend`;
(function(){
  const notes=[...(DATA.analysis_notes||[]),...((DATA.weaknesses&&DATA.weaknesses.notes)||[])];
  if(!DATA.data_source && notes.length===0){return;}
  const el=$('srcbanner');el.style.display='block';
  el.innerHTML=(DATA.data_source?`<span class="pill teal">Live: ${DATA.data_source}</span>${DATA.rating_pool?` &nbsp;rating pool: <b>${DATA.rating_pool}</b>`:''}`:'')
    +(notes.length?`<ul style="margin:10px 0 0;padding-left:18px;color:var(--muted);font-size:12.5px">${notes.map(n=>`<li>${n}</li>`).join('')}</ul>`:'');
})();

// ---------------- KPIs ----------------
const cs=DATA.current_strength, pm=DATA.potential_model, fp=DATA.future_predictor;
function kpi(label,val,sub){return `<div class="kpi reveal"><div class="label">${label}</div><div class="val">${val}</div><div class="sub">${sub||''}</div></div>`;}
$('kpis').innerHTML=[
  kpi('Estimated Strength',cs.estimate,`95% CI ${cs.ci_low}–${cs.ci_high}`),
  kpi('Performance Rating',cs.performance_rating,`recent ${cs.components.recent_games} games`),
  kpi('Potential Ceiling',pm.potential_ceiling,`CI ${pm.ceiling_ci[0]}–${pm.ceiling_ci[1]}`),
  kpi('Projected (12mo)',fp.m12.median,`${fp.m12.low}–${fp.m12.high}`),
  kpi('Learning Quality',Math.round(pm.learning_quality*100)+'%','study→rating efficiency'),
].join('');

// ---------------- toolbar actions ----------------
(function(){
  const share=DATA.share||{}; let savedId=null;
  $('tbBack').onclick=()=>{if(history.length>1)history.back();else location.href='/';};
  $('tbAnother').onclick=()=>location.href='/#search';
  $('tbCompare').onclick=()=>{const q=share.username?`?platform=${share.platform}&username=${encodeURIComponent(share.username)}`:'';location.href='/compare'+q;};
  $('tbTrain').onclick=()=>$('roadmap').scrollIntoView({behavior:'smooth'});
  $('tbScout').onclick=()=>{if(share.username&&share.platform&&share.platform!=='fide')location.href=`/scout?platform=${share.platform}&username=${encodeURIComponent(share.username)}`;else toast('Opponent scouting needs a Lichess/Chess.com account');};
  $('tbCoach').onclick=()=>location.href='/coach';
  $('tbPdf').onclick=()=>window.print();
  $('tbSave').onclick=async()=>{
    try{const r=await fetch('/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(DATA)});
      const j=await r.json();savedId=j.id;toast('Saved to coach dashboard ✓');}
    catch(e){toast('Save failed');}
  };
  $('tbShare').onclick=async()=>{
    let url=location.href;
    if(savedId){url=`${location.origin}/report/${savedId}`;}
    else if(share.username){url=`${location.origin}/analyze?platform=${share.platform||'lichess'}&username=${encodeURIComponent(share.username)}`;}
    try{await navigator.clipboard.writeText(url);}catch(e){}
    if(navigator.share){try{await navigator.share({title:'My Chess DNA',url});}catch(e){}}
    toast('Link copied ✓');
  };
})();

// ---------------- future predictor ----------------
(function(){
  const f=DATA.future_predictor;
  const step=(t,o,cls='')=>`<div class="fp-step ${cls}"><div class="t">${t}</div><div class="v">${o.median}</div><div class="r">${o.low}–${o.high}</div></div>`;
  $('fpSteps').innerHTML=`<div class="fp-step"><div class="t">Now</div><div class="v">${f.current}</div><div class="r">estimated</div></div>`
    +step('3 Months',f.m3)+step('6 Months',f.m6)+step('12 Months',f.m12)+step('Peak',f.peak,'peak');
  $('fpConf').innerHTML=`Projection confidence: <b style="color:var(--teal-strong)">${f.confidence_pct}%</b>`;
})();

// ---------------- readiness ----------------
(function(){
  const r=DATA.tournament_readiness;
  $('readScore').innerHTML=`${r.score}<small>/100</small>`;
  $('readComps').innerHTML=Object.entries(r.components).map(([k,v])=>bar(k,v,v>66?C.good:v>45?C.warn:C.bad,v.toFixed(0))).join('');
  $('readVerdict').textContent=r.verdict;
})();

// ---------------- badges ----------------
$('badges').innerHTML=(DATA.badges||[]).map(x=>`<div class="badge ${x.tier}"><div class="bn">${x.name}</div><div class="bd">${x.desc}</div></div>`).join('');

// ---------------- trajectory chart ----------------
(function(){
  const tr=DATA.trajectory;const labels=tr.months.map(m=>'M+'+m);
  new Chart($('trajChart'),{type:'line',data:{labels,datasets:[
    {label:'p05',data:tr.p05,borderColor:'transparent',pointRadius:0,fill:false},
    {label:'90% band',data:tr.p95,borderColor:'transparent',backgroundColor:'rgba(20,184,204,.10)',pointRadius:0,fill:'-1'},
    {label:'p25',data:tr.p25,borderColor:'transparent',pointRadius:0,fill:false},
    {label:'50% band',data:tr.p75,borderColor:'transparent',backgroundColor:'rgba(20,184,204,.20)',pointRadius:0,fill:'-1'},
    {label:'Median projection',data:tr.median,borderColor:C.teal,borderWidth:2.5,pointRadius:0,tension:.25},
  ]},options:{responsive:true,maintainAspectRatio:false,interaction:{mode:'index',intersect:false},
    plugins:{legend:{labels:{filter:i=>['Median projection','90% band','50% band'].includes(i.text),usePointStyle:true,boxWidth:8}}},
    scales:{y:{grid:{color:C.grid},title:{display:true,text:'Elo'}},x:{grid:{display:false},title:{display:true,text:'Months from now'}}}}});
})();

// ---------------- milestone probabilities ----------------
(function(){
  const mp=DATA.milestone_probabilities;
  const ci={id:'ci',afterDatasetsDraw(ch){const{ctx,scales:{y}}=ch;const m=ch.getDatasetMeta(0);
    ctx.save();ctx.strokeStyle=C.slate;ctx.lineWidth=1.5;mp.forEach((d,i)=>{const b=m.data[i];if(!b)return;
    const x=b.x,yl=y.getPixelForValue(d.ci_low*100),yh=y.getPixelForValue(d.ci_high*100);
    ctx.beginPath();ctx.moveTo(x,yl);ctx.lineTo(x,yh);ctx.moveTo(x-5,yl);ctx.lineTo(x+5,yl);ctx.moveTo(x-5,yh);ctx.lineTo(x+5,yh);ctx.stroke();});ctx.restore();}};
  new Chart($('probChart'),{type:'bar',data:{labels:mp.map(m=>m.target),datasets:[{data:mp.map(m=>+(m.probability*100).toFixed(1)),
    backgroundColor:mp.map(m=>pcolor(m.probability)),borderRadius:6}]},
    options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false},
      tooltip:{callbacks:{label:c=>{const m=mp[c.dataIndex];return [`P(reach ${m.target}) = ${(m.probability*100).toFixed(1)}%`,
        `95% CI ${(m.ci_low*100).toFixed(1)}–${(m.ci_high*100).toFixed(1)}%`,m.median_months_to_reach!=null?`median ${m.median_months_to_reach} mo`:''].filter(Boolean);}}}},
      scales:{y:{beginAtZero:true,max:100,grid:{color:C.grid},title:{display:true,text:'Probability %'}},x:{grid:{display:false},title:{display:true,text:'Target rating'}}}},plugins:[ci]});
})();

// ---------------- DNA radar ----------------
(function(){
  const dna=DATA.features.dna;
  new Chart($('dnaChart'),{type:'radar',data:{labels:Object.keys(dna),datasets:[{label:'Competency',data:Object.values(dna),
    backgroundColor:'rgba(20,184,204,.18)',borderColor:C.teal,borderWidth:2,pointBackgroundColor:C.teal}]},
    options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},
      scales:{r:{min:0,max:100,grid:{color:C.grid},angleLines:{color:C.grid},pointLabels:{color:C.ink,font:{size:11.5}},ticks:{display:false}}}}});
})();

// ---------------- training table ----------------
(function(){
  const te=DATA.training_requirements;const mp=DATA.milestone_probabilities;
  const pf=t=>{const m=mp.find(x=>x.target===t);return m?(m.probability*100).toFixed(0)+'%':'-';};
  $('trainTable').innerHTML=`<thead><tr><th>Target</th><th class="num">Hours</th><th class="num">Range</th>
    <th class="num">Weeks @${te.weekly_hours_budget}h</th><th class="num">Months</th><th class="num">Probability</th></tr></thead><tbody>`
    +te.estimates.map(e=>e.already_there?`<tr><td>${e.target}</td><td class="num" colspan="5" style="color:var(--good)">✓ already at or above</td></tr>`
      :`<tr><td><b>${e.target}</b></td><td class="num">${e.hours.toLocaleString()}</td><td class="num">${e.hours_low.toLocaleString()}–${e.hours_high.toLocaleString()}</td>
        <td class="num">${e.weeks_at_budget}</td><td class="num">${e.months_at_budget}</td><td class="num"><span class="pill ${pf(e.target).replace('%','')>=50?'good':'warn'}">${pf(e.target)}</span></td></tr>`).join('')+`</tbody>`;
})();

// ---------------- title probabilities ----------------
$('titleBars').innerHTML=(DATA.title_probabilities||[]).map(x=>{const p=x.probability;
  const txt=x.already?'achieved':`${(p*100).toFixed(0)}%`;
  return bar(`${x.label} — ${x.description}`,x.already?100:p*100,x.already?C.good:pcolor(p),txt);}).join('');

// ---------------- GM comparison ----------------
(function(){const g=DATA.gm_comparison||[];
  $('gmBars').innerHTML=g.map(x=>bar(x.name,x.similarity_pct,C.teal,x.similarity_pct+'%')).join('');
  $('gmWhy').innerHTML=g.length?`<b>${g[0].name}:</b> ${g[0].why}`:'';})();

// ---------------- mistakes ----------------
$('mistakes').innerHTML=(DATA.mistake_predictions||[]).map(x=>
  `<div style="margin:14px 0">${bar(x.error,x.probability*100,pcolor(x.probability),(x.probability*100).toFixed(0)+'%')}
   <div class="why">Why: ${x.why}</div></div>`).join('');

// ---------------- category heatmap ----------------
(function(){const c=DATA.category_heatmap;
  $('catHeat').innerHTML=c.categories.map((cat,i)=>{const loss=c.rating_loss[i];
    const col=loss>20?C.bad:loss>8?C.warn:C.good;return bar(cat+(cat===c.worst_category?' ⚠':''),loss/75*100,col,'−'+loss);}).join('')
    +`<div class="muted" style="font-size:12.5px;margin-top:10px">Biggest leak: <b>${c.worst_category}</b>. Longer bars = bigger gap below solid (75) proficiency.</div>`;})();

// ---------------- phase heatmap ----------------
(function(){const hm=DATA.weaknesses.heatmap;const el=$('phaseHeat');
  function col(v){const t=v/100;const r=Math.round(224+(21-224)*t),g=Math.round(84+(164-84)*t),b=Math.round(75+(122-75)*t);return `rgba(${r},${g},${b},.16)`;}
  function tcol(v){return v<45?C.bad:v<65?C.warn:C.good;}
  el.style.gridTemplateColumns=`120px repeat(${hm.cols.length},1fr)`;
  let h=`<div class="hhead"></div>`+hm.cols.map(c=>`<div class="hhead">${c}</div>`).join('');
  hm.rows.forEach((row,ri)=>{h+=`<div class="hlabel">${row}</div>`;hm.matrix[ri].forEach(v=>{h+=`<div class="hcell" style="background:${col(v)};color:${tcol(v)}">${v}</div>`;});});
  el.innerHTML=h;})();

// ---------------- weakness tables ----------------
(function(){const w=DATA.weaknesses;
  $('predTable').innerHTML=`<thead><tr><th>Pattern</th><th class="num">Miss rate</th><th class="num">Risk</th></tr></thead><tbody>`
    +w.predicted_mistakes.map(p=>`<tr><td>${p.motif}</td><td class="num">${(p.miss_rate*100).toFixed(0)}%</td><td class="num">${p.risk_score}</td></tr>`).join('')+`</tbody>`;
  $('motifTable').innerHTML=w.recurring_motifs.length?`<thead><tr><th>Motif</th><th class="num">Miss rate</th><th class="num">Missed</th><th class="num">Seen</th></tr></thead><tbody>`
    +w.recurring_motifs.map(p=>`<tr><td>${p.motif}</td><td class="num">${(p.miss_rate*100).toFixed(0)}%</td><td class="num">${p.times_missed}</td><td class="num">${p.exposure}</td></tr>`).join('')+`</tbody>`
    :`<div class="empty"><div class="ico">🧩</div>Per-motif data needs engine analysis for this source.</div>`;
  $('openTable').innerHTML=w.opening_weaknesses.length?`<thead><tr><th>Opening</th><th class="num">Games</th><th class="num">Score</th><th>Issue</th></tr></thead><tbody>`
    +w.opening_weaknesses.map(o=>`<tr><td>${o.opening}</td><td class="num">${o.games}</td><td class="num">${o.score_pct}%</td><td>${o.issue}</td></tr>`).join('')+`</tbody>`
    :`<div class="empty"><div class="ico">📖</div>No clear opening weaknesses detected.</div>`;
  $('egTable').innerHTML=w.endgame_weaknesses.length?`<thead><tr><th>Endgame</th><th class="num">Positions</th><th class="num">Conversion</th></tr></thead><tbody>`
    +w.endgame_weaknesses.map(e=>`<tr><td>${e.endgame_type}</td><td class="num">${e.winning_positions}</td><td class="num"><span class="pill bad">${e.conversion_pct}%</span></td></tr>`).join('')+`</tbody>`
    :`<div class="empty"><div class="ico">♟</div>Endgame conversion looks solid.</div>`;
  $('psychTable').innerHTML=`<thead><tr><th>Pattern</th><th>Severity</th><th>Evidence</th><th>Remedy</th></tr></thead><tbody>`
    +w.psychological.map(p=>`<tr><td><b>${p.pattern}</b></td><td><span class="pill ${p.severity==='high'?'bad':p.severity==='moderate'?'warn':'good'}">${p.severity}</span></td>
      <td class="muted">${p.evidence}</td><td class="muted">${p.remedy}</td></tr>`).join('')+`</tbody>`;})();

// ---------------- roadmap ----------------
(function(){const rm=DATA.roadmap;const body=$('roadBody');
  function render(k){body.innerHTML=(rm[k]||[]).map(i=>`<div class="ri"><div class="ra">${i.area}</div><div class="rt">${i.task}</div></div>`).join('');}
  document.querySelectorAll('#roadTabs button').forEach(b=>b.onclick=()=>{document.querySelectorAll('#roadTabs button').forEach(x=>x.classList.remove('active'));b.classList.add('active');render(b.dataset.k);});
  render('day30');})();

// ---------------- simple english ----------------
(function(){const s=DATA.simple_english;
  $('simpleParas').innerHTML=(s.paragraphs||[]).map(p=>`<p>${p}</p>`).join('');
  $('simpleQA').innerHTML=Object.entries(s.q_and_a||{}).map(([q,a])=>`<div><div class="q">${q}</div><div class="a">${a}</div></div>`).join('');})();
"""


def _body() -> str:
    return """
<div class="container">
  <div class="toolbar">
    <button class="btn btn-ghost btn-sm" id="tbBack">← Back</button>
    <button class="btn btn-ghost btn-sm" id="tbAnother">Analyze Another</button>
    <button class="btn btn-ghost btn-sm" id="tbCompare">Compare</button>
    <button class="btn btn-ghost btn-sm" id="tbTrain">Training Plan</button>
    <button class="btn btn-ghost btn-sm" id="tbScout">Opponent Analysis</button>
    <button class="btn btn-ghost btn-sm" id="tbCoach">Coach Dashboard</button>
    <span class="spacer"></span>
    <span class="toast" id="toast"></span>
    <button class="btn btn-ghost btn-sm" id="tbSave">💾 Save</button>
    <button class="btn btn-ghost btn-sm" id="tbPdf">📄 PDF</button>
    <button class="btn btn-primary btn-sm" id="tbShare">🔗 Share</button>
  </div>

  <div style="margin:8px 0 20px">
    <h1 style="font-size:30px">♟ Chess DNA — <span id="pname"></span></h1>
    <div class="muted" id="psub" style="margin-top:4px"></div>
    <div id="srcbanner" class="card" style="display:none;margin-top:14px;padding:14px 16px"></div>
  </div>

  <div class="kpis" style="margin-bottom:20px" id="kpis"></div>

  <div class="grid2">
    <div class="card"><h2>Future Rating Predictor</h2><p class="desc">Where your rating is headed if you keep your current habits.</p>
      <div class="fp-grid" id="fpSteps"></div><div class="muted" id="fpConf" style="margin-top:12px;font-size:13px"></div></div>
    <div class="card"><h2>Tournament Readiness</h2><p class="desc">How match-tough you are right now.</p>
      <div style="display:flex;gap:22px;align-items:center;flex-wrap:wrap"><div class="gauge" id="readScore"></div>
      <div style="flex:1;min-width:220px" id="readComps"></div></div><div class="muted" id="readVerdict" style="margin-top:12px;font-size:13px"></div></div>
  </div>

  <div class="card" style="margin-top:20px"><h2>🏅 Achievements</h2><div class="badges" id="badges" style="margin-top:8px"></div></div>

  <div class="card" style="margin-top:20px"><h2>Rating Trajectory</h2>
    <p class="desc">Projected FIDE rating with 50% (inner) and 90% (outer) confidence bands from Monte-Carlo simulation.</p>
    <div class="chartbox"><canvas id="trajChart"></canvas></div></div>

  <div class="grid2" style="margin-top:20px">
    <div class="card"><h2>Probability of Reaching Targets</h2><p class="desc">Odds of crossing each milestone, with 95% CI whiskers.</p>
      <div class="chartbox"><canvas id="probChart"></canvas></div></div>
    <div class="card"><h2>Player DNA</h2><p class="desc">Your 8-axis skill fingerprint (0–100).</p>
      <div class="chartbox"><canvas id="dnaChart"></canvas></div></div>
  </div>

  <div class="card" style="margin-top:20px"><h2>Training Requirement Calculator</h2>
    <p class="desc">Study hours, timeline and success probability for each target.</p>
    <table id="trainTable"></table></div>

  <div class="card" style="margin-top:20px"><h2>Title &amp; Milestone Probability</h2>
    <p class="desc">Long-term (career) odds of reaching each level and FIDE title, with confidence intervals.</p>
    <div id="titleBars"></div></div>

  <div class="grid2" style="margin-top:20px">
    <div class="card"><h2>♛ Which Grandmaster Are You?</h2><p class="desc">Style similarity to famous players.</p>
      <div id="gmBars"></div><div class="muted" id="gmWhy" style="margin-top:12px;font-size:13px"></div></div>
    <div class="card mist"><h2>Mistake Prediction Engine</h2><p class="desc">Most likely errors next game — with the human reasoning behind each.</p>
      <div id="mistakes"></div></div>
  </div>

  <div class="grid2" style="margin-top:20px">
    <div class="card"><h2>Category Weakness Heatmap</h2><p class="desc">Where rating is leaking across the whole game.</p>
      <div id="catHeat"></div></div>
    <div class="card"><h2>Phase × Competency Heatmap</h2><p class="desc">Proficiency by game phase.</p>
      <div class="heat" id="phaseHeat" style="margin-top:6px"></div></div>
  </div>

  <div class="grid2" style="margin-top:20px">
    <div class="card"><h2>Predicted Future Mistakes</h2><p class="desc">Ranked by risk (miss-rate × frequency × severity).</p><table id="predTable"></table></div>
    <div class="card"><h2>Recurring Tactical Motifs</h2><p class="desc">How often each tactic is missed when it appears.</p><div id="motifTable"></div></div>
  </div>

  <div class="grid2" style="margin-top:20px">
    <div class="card"><h2>Opening Weaknesses</h2><div id="openTable"></div></div>
    <div class="card"><h2>Endgame Weaknesses</h2><div id="egTable"></div></div>
  </div>

  <div class="card" style="margin-top:20px"><h2>Psychological Patterns</h2><table id="psychTable"></table></div>

  <div class="card" id="roadmap" style="margin-top:20px"><h2>🗺️ Personalized Improvement Roadmap</h2>
    <div class="tabs" id="roadTabs"><button data-k="day30" class="active">30-Day</button><button data-k="day90">90-Day</button><button data-k="year1">1-Year</button></div>
    <div class="road" id="roadBody"></div></div>

  <div class="card simple" style="margin-top:20px"><h2>📖 In Simple English</h2>
    <p class="desc">Your whole report explained like a coach would — no jargon.</p>
    <div id="simpleParas"></div><div class="qa" id="simpleQA"></div></div>

  <p class="report-note">Note: This report provides an estimated profile based on your current chess data.
     Your future progress is determined by your training, effort, consistency, and learning approach.
     Chess improvement is dynamic, and any player can develop new strengths over time.</p>
</div>
"""


def render_dashboard(results: dict) -> str:
    payload = json.dumps(results, default=float)
    head = "<script>window.__DATA__ = " + payload + ";</script>"
    body = _body() + "<script>" + _REPORT_JS + "</script>"
    return ui.page(f"Chess DNA · {results.get('player','Report')}", body,
                   active="", head_extra=head, with_charts=True)


def write_dashboard(results: dict, path: str) -> None:
    with open(path, "w") as f:
        f.write(render_dashboard(results))

"""Landing / homepage: hero + prominent player search, how-it-works,
feature grid (advanced reports) and the Gochess About Us section."""

from __future__ import annotations

from . import ui

# Reusable search widget + client logic (also used on the compare page).
SEARCH_WIDGET = """
<div class="searchcard" id="search">
  <div class="seg" id="seg">
    <button type="button" data-p="lichess" class="active">Lichess</button>
    <button type="button" data-p="chesscom">Chess.com</button>
  </div>
  <div class="field">
    <input id="username" placeholder="Enter a Lichess username…" autocomplete="off" autofocus/>
    <button class="btn btn-primary" id="go">Analyze player →</button>
  </div>
  <div class="field" style="margin-top:10px">
    <input id="maxg" type="number" value="80" min="10" max="300" style="max-width:150px" title="Games to analyze"/>
    <input id="token" placeholder="Lichess API token (optional)" autocomplete="off"/>
  </div>
  <div class="hint" id="hint">Chess.com needs no key. A Lichess token is optional (higher rate limit).</div>
  <div class="err" id="err"></div>
</div>
"""

SEARCH_JS = """
let platform='lichess';
const seg=document.getElementById('seg');
const ph={lichess:'Enter a Lichess username…',chesscom:'Enter a Chess.com username…'};
seg.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;
  [...seg.children].forEach(x=>x.classList.remove('active'));b.classList.add('active');platform=b.dataset.p;
  document.getElementById('username').placeholder=ph[platform];
  const li=platform==='lichess';
  document.getElementById('token').style.display=li?'':'none';
});
function showOverlay(msg,sub){document.getElementById('ovMsg').textContent=msg||'Analyzing games…';
  if(sub)document.getElementById('ovSub').textContent=sub;document.getElementById('overlay').classList.add('show');}
function hideOverlay(){document.getElementById('overlay').classList.remove('show');}
async function runAnalyze(){
  const u=document.getElementById('username').value.trim();
  const err=document.getElementById('err');err.style.display='none';
  if(!u){err.textContent='Please enter a username.';err.style.display='block';return;}
  showOverlay('Fetching games & analyzing…','This usually takes 5–20 seconds');
  const q=new URLSearchParams({platform,username:u,max:document.getElementById('maxg').value||'80',
        token:document.getElementById('token').value.trim()});
  const url='/analyze?'+q.toString();
  try{
    const r=await fetch(url);const text=await r.text();
    if(!r.ok){let m=text;try{m=JSON.parse(text).error;}catch(e){}throw new Error(m||('Error '+r.status));}
    document.open();document.write(text);document.close();
  }catch(e){hideOverlay();err.textContent=e.message;err.style.display='block';}
}
document.getElementById('go').addEventListener('click',runAnalyze);
document.getElementById('username').addEventListener('keydown',e=>{if(e.key==='Enter')runAnalyze();});
"""

_FEATURES = [
    ("📊", "Estimated FIDE Strength", "A calibrated strength estimate with a confidence interval, blending your results, accuracy and skill profile."),
    ("📈", "Future Rating Projection", "Where your rating is heading in 3, 6 and 12 months — plus your realistic peak."),
    ("🎯", "Strengths & Weaknesses", "A precise breakdown of what you do well and exactly where you're leaking rating points."),
    ("🧠", "Mistake Prediction", "The errors you're most likely to make next game, with the human thought process behind each."),
    ("🛡️", "Opponent Preparation", "Scout any player: their repertoire, weak spots, and a 'how to beat them' plan."),
    ("🗺️", "Training Roadmap", "A personalized 30 / 90 / 365-day plan: tactics, openings, endgames and game review."),
    ("♛", "Grandmaster Style Match", "Discover which legendary player your style most resembles — and why."),
    ("📖", "In Simple English", "Every report ends with a plain-language summary a beginner can act on."),
]

_STEPS = [
    ("Search", "Enter a Chess.com or Lichess username."),
    ("Fetch", "We pull recent games live from the public APIs."),
    ("Analyze", "Engine extracts accuracy, tactics, endgames, time use."),
    ("Generate DNA", "Your 8-axis skill fingerprint & strength estimate."),
    ("Weaknesses", "Recurring mistakes and rating leaks surfaced."),
    ("Improvement Plan", "A prioritized roadmap to your next milestone."),
    ("Save Report", "Store it and track progress in the coach dashboard."),
]

_CAPABILITIES = [
    ("♟️", "Chess.com profile analysis", "Pull your Chess.com games and turn them into a full Chess DNA report."),
    ("🌐", "Lichess profile analysis", "Analyze your Lichess history — strength, weaknesses and trajectory."),
    ("🎓", "Personalized coaching", "1-on-1 mentorship with verified coaches who tailor sessions to you."),
    ("🏆", "Tournament preparation", "Opponent scouting and a game plan for your next event."),
    ("📊", "Performance tracking", "Monitor rating growth, weaknesses and progress over time."),
    ("🗺️", "Improvement roadmaps", "Personalized 30 / 90 / 365-day plans built around your gaps."),
    ("♛", "Grandmaster-level guidance", "Training informed by elite methods and structured learning paths."),
]

_CORE_VALUES = [
    ("Excellence", "We provide the highest-quality chess education through rigorous standards and continuous improvement."),
    ("Accessibility", "Chess education should be available to everyone, regardless of location, age or background."),
    ("Integrity", "We operate with honesty, transparency and ethical conduct in every interaction."),
    ("Innovation", "We continuously seek better ways to teach chess, embracing technology and creative methods."),
]


def render_landing() -> str:
    feats = "".join(
        f'<div class="feat reveal"><div class="ico">{i}</div><h3>{t}</h3><p>{d}</p></div>'
        for i, t, d in _FEATURES
    )
    steps = "".join(
        f'<div class="step-c"><div class="n">{n+1}</div><h4>{t}</h4><p>{d}</p></div>'
        for n, (t, d) in enumerate(_STEPS)
    )
    caps = "".join(
        f'<div class="feat reveal"><div class="ico">{i}</div><h3>{t}</h3><p>{d}</p></div>'
        for i, t, d in _CAPABILITIES
    )
    corevals = "".join(
        f'<div class="val"><h4>✓ {t}</h4><p>{d}</p></div>'
        for t, d in _CORE_VALUES
    )

    body = f"""
<section class="hero">
  <div class="container">
    <div class="eyebrow reveal">Gochess · Chess DNA</div>
    <h1 class="reveal">Decode your chess.<br/><span class="grad">Then beat your ceiling.</span></h1>
    <p class="sub reveal">Enter your username and get an instant, coach-grade report: your true strength,
       future rating, hidden weaknesses, and a personalized plan to improve — built from your real games.</p>
    <div class="searchwrap reveal">
      {SEARCH_WIDGET}
    </div>
    <p class="hint" style="margin-top:14px;color:var(--muted-2);font-size:12.5px">
      Try <a style="color:var(--teal-strong);font-weight:600" href="#" onclick="document.getElementById('username').value='DrNykterstein';document.getElementById('go').click();return false">DrNykterstein</a> (Lichess)
      or <a style="color:var(--teal-strong);font-weight:600" href="#" onclick="[...seg.children].forEach(x=>x.classList.remove('active'));seg.children[1].classList.add('active');platform='chesscom';document.getElementById('username').value='hikaru';document.getElementById('go').click();return false">hikaru</a> (Chess.com).
    </p>
  </div>
</section>

<section class="section" id="how">
  <div class="container">
    <div class="eyebrow">Workflow</div>
    <h2 class="big">From username to game plan in one click</h2>
    <p class="lead">A complete end-to-end pipeline runs the moment you hit analyze.</p>
    <div class="steps" style="margin-top:24px">{steps}</div>
  </div>
</section>

<section class="section" id="features">
  <div class="container">
    <div class="eyebrow">Advanced reports</div>
    <h2 class="big">Everything a coach would tell you</h2>
    <p class="lead">Eight reports in one Chess DNA profile — rigorous models, explained simply.</p>
    <div class="grid3" style="margin-top:24px">{feats}</div>
  </div>
</section>

<section class="about section" id="about">
  <div class="container">
    <div class="eyebrow">About Gochess</div>
    <h2 class="big">A chess coaching &amp; player-development company</h2>
    <p class="lead">Gochess is your premier chess coaching platform for students and tutors alike. We help players
       improve through personalized training, analysis and mentorship — combining verified coaches with the
       Chess DNA engine so every student gets a clear, data-driven path to improvement.</p>

    <div class="grid2" style="margin-top:26px">
      <div class="card"><h3 style="font-size:16px">Our Mission</h3>
        <p class="muted" style="font-size:14px;margin-top:8px">To democratize access to quality chess education. We believe chess is not
        just a game but a powerful tool for developing critical thinking, strategic planning and mental discipline —
        and we create a nurturing environment where students of all levels learn and excel under verified coaches.</p></div>
      <div class="card"><h3 style="font-size:16px">Our Vision</h3>
        <p class="muted" style="font-size:14px;margin-top:8px">A world where chess is recognized as an educational tool in schools and
        communities worldwide. We aim to build the most comprehensive and accessible chess coaching platform that
        serves students, tutors and institutions with equal effectiveness and excellence.</p></div>
    </div>

    <h3 style="margin-top:34px;font-size:20px">What Gochess offers</h3>
    <p class="muted" style="font-size:14px;margin-top:4px">From profile analysis to grandmaster-level guidance.</p>
    <div class="grid3" style="margin-top:18px">{caps}</div>

    <h3 style="margin-top:34px;font-size:20px">Our Core Values</h3>
    <div class="about" style="border:none;background:none"><div class="vals" style="margin-top:14px">{corevals}</div></div>

    <div class="card" style="margin-top:30px">
      <div class="eyebrow">Our Founder</div>
      <h3 style="font-size:18px;margin-top:6px">Tanisha Gotadke</h3>
      <p class="muted" style="font-size:14px;margin-top:8px">Founded and grew Gochess, delivering professional coaching to individuals,
      corporates and academies across India, USA, UK and Singapore. Built a network of skilled tutors, developed
      structured training programs, and led operations, marketing and client relations across 4+ years of consistent
      growth and impact in both educational and corporate spaces.</p>
      <p class="muted" style="font-size:13px;margin-top:8px"><b>Achievements:</b> Participated at 2 Commonwealth Games (2018, 2019)
      and 9 National Championships · Captained the VTU Chess Team for 4 consecutive years · State Champion for 3 consecutive years.</p>
    </div>

    <div style="margin-top:26px;display:flex;gap:12px;flex-wrap:wrap">
      <a class="btn btn-primary" href="#search">Get your free Chess DNA</a>
      <a class="btn btn-ghost" href="/join#form">Join as a Student</a>
    </div>
  </div>
</section>

<script>{SEARCH_JS}</script>
"""
    return ui.page("Gochess · Chess DNA — know your game, beat your ceiling",
                   body, active="home", with_charts=False)

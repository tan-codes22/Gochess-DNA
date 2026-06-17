"""Gochess platform pages beyond the Chess DNA analyzer:

  * /join     — "Join as a Student" lead-generation form (primary conversion)
  * /contact  — contact form + enrollment details
  * /about    — standalone About Gochess page

Forms POST to JSON endpoints in server.py and are persisted via store.py.
Every CTA routes to the real phone/email or the /join form. No placeholders.
"""

from __future__ import annotations

from . import ui

MAIL = f"mailto:{ui.CONTACT_EMAIL}"
TEL = f"tel:{ui.CONTACT_PHONE_TEL}"


# --------------------------------------------------------------------------
# Join as a Student — lead generation
# --------------------------------------------------------------------------
def render_join() -> str:
    why = [
        ("🎯", "The right program for you", "We match each student to a training path that fits their level and goals — no one-size-fits-all."),
        ("🧑‍🏫", "Verified coaches", "Learn from experienced, vetted coaches passionate about teaching the game."),
        ("📊", "Data-driven progress", "Track improvement with Chess DNA reports so every session targets real weaknesses."),
        ("🌍", "Flexible &amp; online", "Students across India, USA, UK and Singapore — learn from anywhere, on your schedule."),
    ]
    whyrows = "".join(
        f'<div class="iconrow"><div class="ic">{i}</div><div><h4>{t}</h4><p>{d}</p></div></div>'
        for i, t, d in why
    )

    body = f"""
<section class="pagehero"><div class="container">
  <div class="eyebrow reveal">Join Gochess</div>
  <h1 class="reveal">Interested in Chess Classes? Get in Touch</h1>
  <p class="reveal">Fill out the form below and our team will contact you to understand your requirements and help you
     find the right chess training program.</p>
  <div class="reveal" style="margin-top:18px;display:flex;gap:10px;flex-wrap:wrap">
    <a class="btn btn-primary" href="#form">Fill out the form ↓</a>
    <a class="btn btn-ghost" href="{TEL}">📞 Call {ui.CONTACT_PHONE}</a>
  </div>
</div></section>

<section class="section"><div class="container">
  <div class="grid2" style="align-items:start">
    <div class="card pad-lg" id="form">
      <h2>Student inquiry form</h2>
      <p class="desc">Takes under a minute. Fields marked <span style="color:var(--bad)">*</span> are required.</p>
      <div class="formok" id="ok">✓ Thank you! Your details have been received — our team will contact you shortly to help you
         find the right chess training program.</div>
      <form class="form two" id="joinForm" novalidate onsubmit="return submitForm(event,'/api/join','ok','joinForm')">
        <div class="fg"><label>Student name <span class="req">*</span></label><input name="student_name" required/><div class="ferr">Please enter the student's name.</div></div>
        <div class="fg"><label>Phone number <span class="req">*</span></label><input name="phone" required placeholder="e.g. +91 98765 43210"/><div class="ferr">Please enter a phone number.</div></div>
        <div class="fg"><label>City / Location <span class="req">*</span></label><input name="city" required/><div class="ferr">Please enter your city.</div></div>
        <div class="fg"><label>Age <span class="req">*</span></label><input name="age" type="number" min="3" max="99" required placeholder="e.g. 12"/><div class="ferr">Please enter the student's age.</div></div>
        <div class="fg"><label>Current chess level <span class="req">*</span></label>
          <select name="level" required>
            <option value="">Select a level…</option>
            <option>Beginner</option><option>Intermediate</option><option>Advanced</option>
          </select><div class="ferr">Please select a level.</div></div>
        <div class="fg"><label>Preferred time slots <span class="req">*</span></label><input name="time_slots" required placeholder="e.g. weekday evenings, weekend mornings"/><div class="ferr">Please share your preferred timing.</div></div>
        <div class="fg full"><label>Additional notes <span class="muted" style="font-weight:400">(optional)</span></label><textarea name="notes" placeholder="Anything else we should know? Goals, prior experience, scheduling needs…"></textarea><div class="ferr"></div></div>
        <div class="fg full"><button class="btn btn-primary btn-block" type="submit">Submit inquiry →</button></div>
        <div class="fg full"><p class="muted" style="font-size:12.5px;text-align:center;margin:0">
          Prefer to talk? Call <a href="{TEL}" style="color:var(--teal-strong);font-weight:600">{ui.CONTACT_PHONE}</a>
          or email <a href="{MAIL}" style="color:var(--teal-strong);font-weight:600">{ui.CONTACT_EMAIL}</a>.</p></div>
      </form>
    </div>

    <div class="stack">
      <div class="card pad-lg">
        <h2>Why families choose Gochess</h2>
        <div style="margin-top:8px">{whyrows}</div>
      </div>
      <div class="card pad-lg" style="background:linear-gradient(120deg,var(--slate),#173842);color:#fff">
        <h2 style="color:#fff">To enroll for classes</h2>
        <p style="color:rgba(255,255,255,.85);font-size:14px;margin-top:6px">Our team is quick to respond. Reach us directly:</p>
        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:14px">
          <a class="btn btn-primary" href="{TEL}">📞 {ui.CONTACT_PHONE}</a>
          <a class="btn btn-ghost" style="background:rgba(255,255,255,.12);color:#fff;border-color:rgba(255,255,255,.3)" href="{MAIL}">✉️ Email us</a>
        </div>
      </div>
    </div>
  </div>
</div></section>
<script>{FORM_JS}</script>
"""
    return ui.page("Join as a Student · Gochess", body, active="join")


# --------------------------------------------------------------------------
# Contact
# --------------------------------------------------------------------------
def render_contact() -> str:
    body = f"""
<section class="pagehero"><div class="container">
  <div class="eyebrow reveal">Contact</div>
  <h1 class="reveal">Get in touch with Gochess</h1>
  <p class="reveal">Questions about classes or enrollment? We'd love to help you start your chess journey.</p>
</div></section>

<section class="section"><div class="container">
  <div class="grid2">
    <div class="card pad-lg">
      <h2>Send us a message</h2>
      <div class="formok" id="ok">✓ Message sent! We'll reply to your email as soon as possible.</div>
      <form class="form" id="contactForm" novalidate onsubmit="return submitForm(event,'/api/contact','ok','contactForm')">
        <div class="fg"><label>Name <span class="req">*</span></label><input name="name" required/><div class="ferr">Please enter your name.</div></div>
        <div class="fg"><label>Email <span class="req">*</span></label><input name="email" type="email" required/><div class="ferr">Enter a valid email.</div></div>
        <div class="fg"><label>Subject</label>
          <select name="subject"><option>Class enquiry</option><option>Enrollment</option><option>Tournament preparation</option><option>Partnership</option><option>Other</option></select><div class="ferr"></div></div>
        <div class="fg"><label>Message <span class="req">*</span></label><textarea name="message" required placeholder="How can we help?"></textarea><div class="ferr">Please enter a message.</div></div>
        <div class="fg"><button class="btn btn-primary" type="submit">Send message →</button></div>
      </form>
    </div>
    <div class="stack">
      <div class="card pad-lg">
        <h2>To enroll for classes</h2>
        <p class="desc">Reach us directly — we're quick to respond.</p>
        <div class="iconrow"><div class="ic">📞</div><div><h4>Phone</h4>
          <p><a href="{TEL}" style="color:var(--teal-strong);font-weight:600">{ui.CONTACT_PHONE}</a></p></div></div>
        <div class="iconrow"><div class="ic">✉️</div><div><h4>Email</h4>
          <p><a href="{MAIL}" style="color:var(--teal-strong);font-weight:600">{ui.CONTACT_EMAIL}</a></p></div></div>
        <div class="iconrow"><div class="ic">🌍</div><div><h4>Serving students in</h4>
          <p>India · USA · UK · Singapore — online, worldwide.</p></div></div>
      </div>
      <div class="card pad-lg" style="background:linear-gradient(120deg,var(--slate),#173842);color:#fff">
        <h2 style="color:#fff">Ready to start?</h2>
        <p style="color:rgba(255,255,255,.85);font-size:14px;margin-top:6px">Share a few details and our team will help you find the right chess training program.</p>
        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:14px">
          <a class="btn btn-primary" href="/join#form">Join as a Student</a>
          <a class="btn btn-ghost" style="background:rgba(255,255,255,.12);color:#fff;border-color:rgba(255,255,255,.3)" href="{TEL}">Call now</a>
        </div>
      </div>
    </div>
  </div>
</div></section>
<script>{FORM_JS}</script>
"""
    return ui.page("Contact · Gochess", body, active="contact")


# --------------------------------------------------------------------------
# About (standalone page)
# --------------------------------------------------------------------------
def render_about() -> str:
    from .landing import _CAPABILITIES, _CORE_VALUES
    caps = "".join(
        f'<div class="feat reveal"><div class="ico">{i}</div><h3>{t}</h3><p>{d}</p></div>'
        for i, t, d in _CAPABILITIES
    )
    corevals = "".join(
        f'<div class="val"><h4>✓ {t}</h4><p>{d}</p></div>' for t, d in _CORE_VALUES
    )
    body = f"""
<section class="pagehero"><div class="container">
  <div class="eyebrow reveal">About Gochess</div>
  <h1 class="reveal">A chess coaching &amp; player-development company</h1>
  <p class="reveal">Your premier chess coaching platform for students and tutors alike — helping players improve
     through personalized training, analysis and mentorship.</p>
  <div class="reveal" style="margin-top:18px"><a class="btn btn-primary" href="/join#form">Join as a Student</a></div>
</div></section>

<section class="section"><div class="container">
  <div class="grid2">
    <div class="card pad-lg"><h2>Our Mission</h2>
      <p class="muted" style="margin-top:8px">At Gochess, our mission is to democratize access to quality chess education. We believe chess
      is not just a game but a powerful tool for developing critical thinking, strategic planning and mental
      discipline. We create a nurturing environment where students of all levels can learn, practice and excel
      under the guidance of verified coaches who are passionate about the game and skilled in teaching.</p></div>
    <div class="card pad-lg"><h2>Our Vision</h2>
      <p class="muted" style="margin-top:8px">We envision a world where chess is recognized and utilized as an educational tool in schools and
      communities worldwide. We see Gochess as a catalyst for this change, building the most comprehensive and
      accessible chess coaching platform that serves students, tutors and institutions with equal effectiveness
      and excellence.</p></div>
  </div>

  <h2 class="big" style="margin-top:40px">What Gochess offers</h2>
  <div class="grid3" style="margin-top:20px">{caps}</div>
</div></section>

<section class="about section"><div class="container">
  <div class="eyebrow">Our Core Values</div>
  <h2 class="big">The principles that guide everything we do</h2>
  <div class="vals">{corevals}</div>
</div></section>

<section class="section"><div class="container">
  <div class="grid2" style="align-items:center">
    <div>
      <div class="eyebrow">Our Founder</div>
      <h2 class="big" style="margin-top:6px">Tanisha Gotadke</h2>
      <p class="muted" style="margin-top:12px">Founded and grew Gochess, a chess startup delivering professional coaching to individuals,
      corporates and academies across India, USA, UK and Singapore. Built a network of skilled tutors, developed
      structured training programs, and conducted workshops to promote strategic thinking and problem-solving
      through chess. Led operations, marketing and client relations, sustaining 4+ years of consistent growth and
      impact in both educational and corporate spaces.</p>
      <p class="muted" style="margin-top:10px"><b>Achievements:</b> Participated at 2 Commonwealth Games (2018, 2019)
      and 9 National Championships · Captained the VTU Chess Team for 4 consecutive years · Achieved State Champion
      title for 3 consecutive years with numerous podium finishes at state-level tournaments.</p>
    </div>
    <div class="card pad-lg" style="background:linear-gradient(135deg,var(--teal-soft),#fff)">
      <h2>Our Story</h2>
      <p class="muted" style="margin-top:8px">Gochess was founded by Tanisha Gotadke, a chess enthusiast and educational expert who recognized
      the need for a structured, accessible platform for chess education in India and beyond. What started as a
      small initiative to connect tutors with students has quickly grown into a comprehensive platform serving
      individual learners, competitive players and educational institutions.</p>
      <p class="muted" style="margin-top:8px">Today, Gochess is proud to host a community of verified tutors and dedicated students who share a
      passion for chess — with programs carefully designed to help everyone find their path to mastery.</p>
    </div>
  </div>
</div></section>
"""
    return ui.page("About · Gochess", body, active="about")


# --------------------------------------------------------------------------
# Shared form-submit JS (validates required fields, POSTs JSON, shows success)
# --------------------------------------------------------------------------
FORM_JS = """
function submitForm(ev,endpoint,okId,formId){
  ev.preventDefault();
  const form=document.getElementById(formId);
  const data={};let valid=true;
  form.querySelectorAll('.fg').forEach(fg=>fg.classList.remove('bad'));
  form.querySelectorAll('input,select,textarea').forEach(el=>{
    data[el.name]=el.value.trim();
    if(el.required){
      let bad=!el.value.trim();
      if(el.type==='email'&&el.value.trim()&&!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(el.value.trim()))bad=true;
      if(bad){valid=false;el.closest('.fg').classList.add('bad');}
    }
  });
  if(!valid){const f=form.querySelector('.fg.bad');if(f)f.scrollIntoView({behavior:'smooth',block:'center'});return false;}
  const btn=form.querySelector('button[type=submit]');const old=btn.textContent;
  btn.disabled=true;btn.textContent='Sending…';
  fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
   .then(r=>r.json()).then(()=>{
      document.getElementById(okId).classList.add('show');
      form.reset();form.style.display='none';
      document.getElementById(okId).scrollIntoView({behavior:'smooth',block:'center'});
   }).catch(()=>{btn.disabled=false;btn.textContent=old;
      alert('Could not send right now. Please email '+'""" + ui.CONTACT_EMAIL + """'+' directly.');});
  return false;
}
"""

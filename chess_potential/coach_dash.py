"""Coach Dashboard — overview of all saved student reports.

Lists every report saved via the Save button: current strength, ceiling,
improvement velocity and a link back to the full report. Includes a proper
empty state when nothing has been saved yet.
"""

from __future__ import annotations

import time
from . import ui


def render_coach(reports: list[dict], leads: list[dict] | None = None) -> str:
    leads = leads or []
    if reports:
        rows = "".join(_row(r) for r in reports)
        n = len(reports)
        avg = round(sum(r["estimate"] or 0 for r in reports) / n)
        climbing = sum(1 for r in reports if (r["velocity"] or 0) > 0)
        stats = f"""
        <div class="kpis" style="margin-bottom:22px">
          <div class="kpi"><div class="label">Students Tracked</div><div class="val">{n}</div><div class="sub">saved reports</div></div>
          <div class="kpi"><div class="label">Avg Strength</div><div class="val">{avg}</div><div class="sub">across roster</div></div>
          <div class="kpi"><div class="label">Improving</div><div class="val">{climbing}<span class="unit">/{n}</span></div><div class="sub">positive trend</div></div>
        </div>"""
        table = f"""
        <div class="card" style="padding:0;overflow:hidden">
          <table>
            <thead><tr><th>Student</th><th class="num">Strength</th><th class="num">Ceiling</th>
              <th class="num">Velocity</th><th>Source</th><th>Saved</th><th></th></tr></thead>
            <tbody>{rows}</tbody>
          </table>
        </div>"""
        content = stats + table
    else:
        content = """
        <div class="card"><div class="empty">
          <div class="ico">📋</div>
          <h3 style="color:var(--ink)">No students yet</h3>
          <p style="max-width:420px;margin:8px auto 18px">Analyze a player, then hit <b>💾 Save</b> on their report.
             Saved reports appear here so you can track every student's progress in one place.</p>
          <a class="btn btn-primary" href="/#search">Analyze your first player</a>
        </div></div>"""

    body = f"""
<section class="section">
  <div class="container">
    <div class="eyebrow">Gochess Grandmaster Hub</div>
    <h2 class="big">Coach Dashboard</h2>
    <p class="lead">Every saved Chess DNA report — monitor strength, weaknesses and rating growth across your roster.</p>
    <div style="margin:22px 0 24px;display:flex;gap:10px;flex-wrap:wrap">
      <a class="btn btn-primary" href="/#search">+ Analyze a player</a>
      <a class="btn btn-ghost" href="/compare">Compare two students</a>
      <a class="btn btn-ghost" href="/progress">Progress tracker</a>
    </div>
    {content}
    {_leads_section(leads)}
  </div>
</section>
"""
    return ui.page("Coach Dashboard · Gochess", body, active="coach", with_charts=False)


def _leads_section(leads: list[dict]) -> str:
    if not leads:
        return ""
    kinds = {"join": "Student inquiry", "contact": "Contact message"}
    rows = ""
    for d in leads[:40]:
        kind = kinds.get(d.get("_kind", ""), d.get("_kind", "lead"))
        name = d.get("student_name") or d.get("name", "—")
        contact = d.get("phone") or d.get("email", "")
        clink = (f'<a href="tel:{contact}" style="color:var(--teal-strong)">{contact}</a>'
                 if d.get("phone") else
                 f'<a href="mailto:{contact}" style="color:var(--teal-strong)">{contact}</a>')
        detail = d.get("level") or d.get("subject") or d.get("city") or ""
        rows += (f'<tr><td><span class="pill teal">{kind}</span></td>'
                 f'<td><b>{name}</b></td>'
                 f'<td>{clink}</td>'
                 f'<td class="muted">{detail}</td>'
                 f'<td class="muted">{_ago(d.get("_at",0))}</td></tr>')
    return f"""
<div style="margin-top:34px">
  <h2 class="big" style="font-size:22px">Inbox · student inquiries</h2>
  <p class="lead" style="margin-bottom:16px">Student inquiries and contact messages submitted across the site.</p>
  <div class="card" style="padding:0;overflow:hidden">
    <table><thead><tr><th>Type</th><th>Name</th><th>Contact</th><th>Detail</th><th>When</th></tr></thead>
    <tbody>{rows}</tbody></table>
  </div>
</div>"""


def _row(r: dict) -> str:
    vel = r["velocity"] or 0
    vpill = f'<span class="pill {"good" if vel>0 else "warn" if vel==0 else "bad"}">{vel:+.1f}/mo</span>'
    ago = _ago(r.get("saved_at", 0))
    src = r.get("source") or "manual"
    return (f'<tr><td><b>{r["player"]}</b></td>'
            f'<td class="num">{r["estimate"] or "—"}</td>'
            f'<td class="num">{r["ceiling"] or "—"}</td>'
            f'<td class="num">{vpill}</td>'
            f'<td class="muted">{src}</td>'
            f'<td class="muted">{ago}</td>'
            f'<td class="num"><a class="btn btn-ghost btn-sm" href="/report/{r["id"]}">Open →</a></td></tr>')


def _ago(ts: float) -> str:
    if not ts:
        return "—"
    s = time.time() - ts
    if s < 60:
        return "just now"
    if s < 3600:
        return f"{int(s/60)}m ago"
    if s < 86400:
        return f"{int(s/3600)}h ago"
    return f"{int(s/86400)}d ago"

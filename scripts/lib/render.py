"""Deterministic HTML & Markdown Renderer governed by 5 Classic Frameworks:
1. Minto Pyramid (BLUF Verdict + SCQA Top Grid)
2. Cowan Working-Memory Cap (<=5 candidates, <=5 primary dimensions, <=65-char cell summaries)
3. Shneiderman Mantra (Overview -> Filter Divergences/Secondary -> Click Cell for Evidence)
4. Stuart Pugh 0-Baseline Concept Selection Matrix (+1 / 0 / -1 relative to user's known anchor)
5. IBCS Semantic Notation & Edward Tufte High Data-Ink Ratio (Zero CDN, fixed visual grammar)
"""

from __future__ import annotations

import html
import os
import pathlib
import subprocess
import sys
from typing import Any

VALID_SCORES = (-1, 0, 1)
VALID_TIERS = ("verified", "pitch", "uncertain")


def validate_board_payload(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for req in ("title", "verdict", "scqa", "candidates", "dimensions", "kill_criteria", "mental_check"):
        if req not in data:
            errors.append(f"Missing required top-level field: '{req}'")
    if errors:
        return errors

    scqa = data["scqa"]
    for k in ("situation", "complication", "question", "answer"):
        if not isinstance(scqa, dict) or not scqa.get(k):
            errors.append(f"scqa.{k} is required")

    cands = data["candidates"]
    if not isinstance(cands, list) or not (2 <= len(cands) <= 5):
        errors.append("Cowan cap violation: 'candidates' must contain 2 to 5 options")
    else:
        baselines = [c for c in cands if c.get("is_baseline")]
        if len(baselines) != 1:
            errors.append("Pugh Matrix violation: exactly 1 candidate must set 'is_baseline': true")

    dims = data["dimensions"]
    if not isinstance(dims, list) or not (1 <= len(dims) <= 10):
        errors.append("'dimensions' must contain 1 to 10 orthogonal axes")
    else:
        primaries = [d for d in dims if d.get("is_primary", True)]
        if len(primaries) > 5:
            errors.append(
                f"Cowan cap violation: at most 5 dimensions may have 'is_primary': true (got {len(primaries)})"
            )
        cand_ids = [c["id"] for c in cands if isinstance(c, dict) and "id" in c]
        baseline_id = next((c["id"] for c in cands if c.get("is_baseline")), None)
        for d in dims:
            cells = d.get("cells", {})
            for cid in cand_ids:
                if cid not in cells:
                    errors.append(f"Dimension '{d.get('id')}' missing cell for candidate '{cid}'")
                    continue
                cell = cells[cid]
                sc = cell.get("score")
                if sc not in VALID_SCORES:
                    errors.append(f"Cell {d.get('id')}.{cid} score must be -1, 0, or +1 (got {sc})")
                if cid == baseline_id and sc != 0:
                    errors.append(f"Baseline candidate '{cid}' must have score 0 on dimension '{d.get('id')}'")
                tier = cell.get("evidence_tier")
                if tier not in VALID_TIERS:
                    errors.append(f"Cell {d.get('id')}.{cid} evidence_tier must be one of {VALID_TIERS}")
                summary = str(cell.get("summary", ""))
                if len(summary) > 65:
                    errors.append(
                        f"Cell {d.get('id')}.{cid} summary exceeds 65-char scan limit ({len(summary)} chars)"
                    )

    kc = data.get("kill_criteria")
    if not isinstance(kc, list) or not (1 <= len(kc) <= 4):
        errors.append("Anti-sycophancy rule: 'kill_criteria' must be a list of 1 to 4 conditions")

    return errors


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def render_html_board(data: dict[str, Any]) -> str:
    errors = validate_board_payload(data)
    if errors:
        raise ValueError("Board schema validation failed:\n- " + "\n- ".join(errors))

    cands = data["candidates"]
    dims = data["dimensions"]
    reentry = data.get("reentry") or {}
    scqa = data["scqa"]
    analogies = data.get("analogies") or []
    kill_criteria = data["kill_criteria"]
    secondary_count = sum(1 for d in dims if not d.get("is_primary", True))

    totals_primary: dict[str, int] = {c["id"]: 0 for c in cands}
    totals_all: dict[str, int] = {c["id"]: 0 for c in cands}
    for d in dims:
        is_p = d.get("is_primary", True)
        for c in cands:
            sc = int(d["cells"][c["id"]]["score"])
            totals_all[c["id"]] += sc
            if is_p:
                totals_primary[c["id"]] += sc

    reentry_html = ""
    if reentry:
        reentry_html = f"""
        <div class="reentry-bar" role="status">
          <span class="reentry-pin">📍 Session Capsule</span>
          <span><strong>Goal:</strong> {_esc(reentry.get("goal", "-"))}</span>
          <span class="sep">|</span>
          <span><strong>Locked:</strong> {_esc(reentry.get("locked", "-"))}</span>
          <span class="sep">|</span>
          <span><strong>Decision Needed:</strong> {_esc(reentry.get("pending_decision", "-"))}</span>
        </div>
        """

    cand_headers_html = []
    for c in cands:
        cls = "col-baseline" if c.get("is_baseline") else "col-cand"
        badge = (
            f'<span class="tag-baseline">{_esc(c.get("tag") or "⚡ 0-Baseline Anchor")}</span>'
            if c.get("is_baseline")
            else f'<span class="tag-role">{_esc(c.get("tag") or "Candidate")}</span>'
        )
        cand_headers_html.append(
            f'<th class="{cls}"><div class="cand-name">{_esc(c["name"])}</div>{badge}</th>'
        )

    tier_meta = {
        "verified": ("ibcs-verified", "■ Verified"),
        "pitch": ("ibcs-pitch", "□ Pitch"),
        "uncertain": ("ibcs-uncertain", "▲ Uncertain"),
    }
    score_meta = {
        1: ("score-pos", "+1 Better"),
        0: ("score-zero", "0 Same"),
        -1: ("score-neg", "-1 Worse"),
    }

    rows_html = []
    for d in dims:
        is_p = d.get("is_primary", True)
        scores_in_row = {int(d["cells"][c["id"]]["score"]) for c in cands if not c.get("is_baseline")}
        has_diff = "1" if any(s != 0 for s in scores_in_row) else "0"
        all_verified = (
            "1"
            if all(d["cells"][c["id"]]["evidence_tier"] == "verified" for c in cands)
            else "0"
        )
        row_cls = "dim-row primary-row" if is_p else "dim-row secondary-row hidden-secondary"

        cells_html = [
            f"""
            <td class="dim-label-cell">
              <div class="dim-title">{_esc(d["name"])}</div>
              <div class="dim-weight">{_esc(d.get("weight", "Orthogonal Axis"))}{' · Secondary' if not is_p else ''}</div>
            </td>
            """
        ]
        for c in cands:
            cell = d["cells"][c["id"]]
            sc = int(cell["score"])
            sc_cls, sc_txt = score_meta[sc]
            if c.get("is_baseline"):
                sc_cls, sc_txt = ("score-base", "0 Baseline")
            t_cls, t_txt = tier_meta[cell["evidence_tier"]]
            detail_txt = _esc(cell.get("detail", ""))
            td_cls = "cell-baseline" if c.get("is_baseline") else "cell-cand"
            cells_html.append(
                f"""
                <td class="{td_cls}" onclick="toggleCellDetail(this)" tabindex="0">
                  <div class="cell-top">
                    <span class="pugh-pill {sc_cls}">{sc_txt}</span>
                    <span class="ibcs-badge {t_cls}">{t_txt}</span>
                  </div>
                  <div class="cell-summary">{_esc(cell["summary"])}</div>
                  {f'<div class="cell-detail">{detail_txt}</div>' if detail_txt else ''}
                </td>
                """
            )
        rows_html.append(
            f'<tr class="{row_cls}" data-diff="{has_diff}" data-verified="{all_verified}">{"".join(cells_html)}</tr>'
        )

    summary_cells = [
        '<td class="dim-label-cell"><strong>Net Pugh Score (ΣΔ)</strong><div class="dim-weight">Cumulative delta vs. 0-Baseline</div></td>'
    ]
    for c in cands:
        if c.get("is_baseline"):
            summary_cells.append(
                '<td class="cell-baseline total-cell"><strong>0</strong> <span class="muted">(Reference Origin)</span></td>'
            )
        else:
            p_tot = totals_primary[c["id"]]
            a_tot = totals_all[c["id"]]
            sign_p = f"+{p_tot}" if p_tot > 0 else str(p_tot)
            sign_a = f"+{a_tot}" if a_tot > 0 else str(a_tot)
            tot_cls = "tot-pos" if p_tot > 0 else ("tot-neg" if p_tot < 0 else "tot-zero")
            extra = f' <span class="muted">(All axes: {sign_a})</span>' if secondary_count > 0 else ""
            summary_cells.append(
                f'<td class="total-cell"><strong class="{tot_cls}">{sign_p}</strong>{extra}</td>'
            )

    analogies_html = ""
    if analogies:
        cards = []
        for an in analogies[:3]:
            cards.append(
                f"""
                <div class="analogy-card">
                  <div class="analogy-eq">
                    <span class="an-target">{_esc(an.get("target"))}</span>
                    <span class="an-op">≈</span>
                    <span class="an-anchor">⚡ {_esc(an.get("anchor"))}</span>
                  </div>
                  <div class="analogy-diff"><strong>Δ Key Difference:</strong> {_esc(an.get("diff"))}</div>
                </div>
                """
            )
        analogies_html = f"""
        <section class="section-block">
          <h2 class="sec-heading">Bridge Analogies (Diff-Mapped Against Your Known Anchors)</h2>
          <div class="analogy-grid">{"".join(cards)}</div>
        </section>
        """

    kill_items = "".join(f"<li>{_esc(item)}</li>" for item in kill_criteria)
    sec_btn = (
        f'<button type="button" class="filter-btn" id="btn-secondary" onclick="toggleSecondary()">+ Show Secondary Axes ({secondary_count})</button>'
        if secondary_count > 0
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{_esc(data["title"])} · Cognitive Align Board</title>
<style>
  :root {{
    --bg: #f8fafc;
    --surface: #ffffff;
    --surface-base: #f1f5f9;
    --border: #cbd5e1;
    --border-strong: #64748b;
    --text: #0f172a;
    --muted: #475569;
    --accent: #1e293b;
    --pos-bg: #ecfdf5; --pos-fg: #065f46; --pos-bd: #6ee7b7;
    --neg-bg: #fff1f2; --neg-fg: #9f1239; --neg-bd: #fda4af;
    --zero-bg: #f1f5f9; --zero-fg: #334155; --zero-bd: #cbd5e1;
    --base-bg: #eef2ff; --base-fg: #3730a3; --base-bd: #a5b4fc;
    --warn-bg: #fffbeb; --warn-fg: #92400e; --warn-bd: #fcd34d;
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{
      --bg: #0b1120;
      --surface: #111827;
      --surface-base: #1e293b;
      --border: #334155;
      --border-strong: #94a3b8;
      --text: #f1f5f9;
      --muted: #94a3b8;
      --accent: #e2e8f0;
      --pos-bg: #064e3b; --pos-fg: #a7f3d0; --pos-bd: #059669;
      --neg-bg: #4c0519; --neg-fg: #fecdd3; --neg-bd: #e11d48;
      --zero-bg: #1e293b; --zero-fg: #cbd5e1; --zero-bd: #475569;
      --base-bg: #1e1b4b; --base-fg: #c7d2fe; --base-bd: #6366f1;
      --warn-bg: #451a03; --warn-fg: #fde68a; --warn-bd: #d97706;
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 20px 24px 40px;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Inter", "Segoe UI", sans-serif;
    background: var(--bg); color: var(--text); line-height: 1.5;
    font-variant-numeric: tabular-nums;
  }}
  .container {{ max-width: 1180px; margin: 0 auto; }}
  .reentry-bar {{
    display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center;
    font-size: 13px; padding: 8px 14px; margin-bottom: 14px;
    background: var(--surface-base); border: 1px solid var(--border); border-radius: 6px;
  }}
  .reentry-pin {{ font-weight: 700; color: var(--base-fg); }}
  .sep {{ color: var(--border-strong); }}
  .hero-card {{
    background: var(--surface); border: 1px solid var(--border);
    border-left: 4px solid var(--accent); border-radius: 6px;
    padding: 16px 20px; margin-bottom: 16px;
  }}
  .doc-kicker {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); font-weight: 600; }}
  h1 {{ margin: 4px 0 8px; font-size: 20px; font-weight: 700; }}
  .bluf-verdict {{ font-size: 15px; font-weight: 600; margin: 0 0 14px; }}
  .scqa-grid {{
    display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px;
    border-top: 1px solid var(--border); padding-top: 12px;
  }}
  @media (max-width: 820px) {{ .scqa-grid {{ grid-template-columns: 1fr 1fr; }} }}
  .scqa-item {{ background: var(--bg); border: 1px solid var(--border); border-radius: 4px; padding: 8px 10px; font-size: 12.5px; }}
  .scqa-tag {{ font-weight: 700; font-size: 11px; color: var(--muted); display: block; margin-bottom: 2px; }}
  .toolbar {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 10px; margin-bottom: 10px; font-size: 12px;
  }}
  .filter-group {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .filter-btn {{
    background: var(--surface); color: var(--text); border: 1px solid var(--border);
    padding: 5px 10px; border-radius: 4px; font-size: 12px; cursor: pointer; font-weight: 500;
  }}
  .filter-btn.active {{ background: var(--accent); color: var(--surface); border-color: var(--accent); }}
  .ibcs-legend {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; color: var(--muted); }}
  .ibcs-badge {{
    display: inline-block; font-size: 11px; padding: 1px 6px; border-radius: 3px; font-weight: 600;
  }}
  .ibcs-verified {{ background: var(--accent); color: var(--surface); border: 1px solid var(--accent); }}
  .ibcs-pitch {{ background: transparent; color: var(--muted); border: 1.5px dashed var(--border-strong); }}
  .ibcs-uncertain {{ background: var(--warn-bg); color: var(--warn-fg); border: 1px solid var(--warn-bd); }}
  .matrix-wrap {{ overflow-x: auto; background: var(--surface); border: 1px solid var(--border); border-radius: 6px; margin-bottom: 16px; }}
  table {{ width: 100%; border-collapse: collapse; min-width: 680px; }}
  th, td {{ border-bottom: 1px solid var(--border); border-right: 1px solid var(--border); padding: 10px 12px; text-align: left; vertical-align: top; }}
  th:last-child, td:last-child {{ border-right: none; }}
  thead th {{ background: var(--surface-base); font-size: 13px; }}
  th.col-baseline, td.cell-baseline {{ background: var(--base-bg); }}
  .cand-name {{ font-weight: 700; font-size: 14px; margin-bottom: 3px; }}
  .tag-baseline {{ display: inline-block; font-size: 11px; padding: 1px 6px; border-radius: 3px; background: var(--surface); color: var(--base-fg); border: 1px solid var(--base-bd); font-weight: 600; }}
  .tag-role {{ font-size: 11px; color: var(--muted); font-weight: 500; }}
  .dim-label-cell {{ width: 200px; background: var(--surface); }}
  .dim-title {{ font-weight: 600; font-size: 13px; }}
  .dim-weight {{ font-size: 11px; color: var(--muted); margin-top: 2px; }}
  td.cell-cand, td.cell-baseline {{ cursor: pointer; }}
  .cell-top {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-bottom: 5px; }}
  .pugh-pill {{ font-size: 11.5px; font-weight: 700; padding: 1px 7px; border-radius: 3px; border: 1px solid transparent; }}
  .score-pos {{ background: var(--pos-bg); color: var(--pos-fg); border-color: var(--pos-bd); }}
  .score-neg {{ background: var(--neg-bg); color: var(--neg-fg); border-color: var(--neg-bd); }}
  .score-zero {{ background: var(--zero-bg); color: var(--zero-fg); border-color: var(--zero-bd); }}
  .score-base {{ background: var(--surface); color: var(--base-fg); border-color: var(--base-bd); }}
  .cell-summary {{ font-size: 13px; font-weight: 500; }}
  .cell-detail {{
    display: none; margin-top: 7px; padding-top: 6px;
    border-top: 1px dashed var(--border); font-size: 12px; color: var(--muted);
  }}
  td.expanded .cell-detail {{ display: block; }}
  .hidden-secondary, .filtered-out {{ display: none; }}
  .total-cell {{ background: var(--surface-base); font-size: 14px; }}
  .tot-pos {{ color: var(--pos-fg); }}
  .tot-neg {{ color: var(--neg-fg); }}
  .muted {{ color: var(--muted); font-size: 12px; font-weight: 400; }}
  .section-block {{ margin-bottom: 16px; }}
  .sec-heading {{ font-size: 12px; font-weight: 700; margin: 0 0 8px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }}
  .analogy-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 10px; }}
  .analogy-card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 6px; padding: 10px 14px; font-size: 13px; }}
  .analogy-eq {{ font-weight: 700; margin-bottom: 4px; display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
  .an-anchor {{ color: var(--base-fg); background: var(--base-bg); padding: 1px 6px; border-radius: 3px; font-size: 12px; }}
  .analogy-diff {{ font-size: 12.5px; color: var(--muted); }}
  .bottom-grid {{ display: grid; grid-template-columns: 1.2fr 1fr; gap: 12px; }}
  @media (max-width: 820px) {{ .bottom-grid {{ grid-template-columns: 1fr; }} }}
  .guard-box {{ background: var(--surface); border: 1px solid var(--border); border-radius: 6px; padding: 12px 16px; font-size: 13px; }}
  .guard-kill {{ border-left: 4px solid var(--neg-bd); }}
  .guard-check {{ border-left: 4px solid var(--base-bd); }}
  .guard-box h3 {{ margin: 0 0 6px; font-size: 13px; }}
  .guard-box ul {{ margin: 0; padding-left: 18px; }}
  .hint-tip {{ font-size: 11.5px; color: var(--muted); text-align: right; margin-top: -10px; margin-bottom: 12px; }}
</style>
</head>
<body>
<div class="container">
  {reentry_html}
  <header class="hero-card">
    <div class="doc-kicker">Minto BLUF + Pugh 0-Baseline + IBCS Standard Board</div>
    <h1>{_esc(data["title"])}</h1>
    <p class="bluf-verdict">Verdict: {_esc(data["verdict"])}</p>
    <div class="scqa-grid">
      <div class="scqa-item"><span class="scqa-tag">S · Situation</span>{_esc(scqa["situation"])}</div>
      <div class="scqa-item"><span class="scqa-tag">C · Complication</span>{_esc(scqa["complication"])}</div>
      <div class="scqa-item"><span class="scqa-tag">Q · Question</span>{_esc(scqa["question"])}</div>
      <div class="scqa-item"><span class="scqa-tag">A · Answer Logic</span>{_esc(scqa["answer"])}</div>
    </div>
  </header>

  <div class="toolbar">
    <div class="filter-group">
      <button type="button" class="filter-btn active" onclick="applyFilter('all', this)">All Primary Axes</button>
      <button type="button" class="filter-btn" onclick="applyFilter('diff', this)">Divergent Only (Δ≠0)</button>
      <button type="button" class="filter-btn" onclick="applyFilter('verified', this)">Verified Only</button>
      <button type="button" class="filter-btn" onclick="expandAllDetails(this)">Expand All Evidence</button>
      {sec_btn}
    </div>
    <div class="ibcs-legend" aria-label="IBCS Fixed Visual Notation">
      <span>IBCS Legend:</span>
      <span class="ibcs-badge ibcs-verified">■ Verified Fact</span>
      <span class="ibcs-badge ibcs-pitch">□ Vendor Pitch</span>
      <span class="ibcs-badge ibcs-uncertain">▲ Single-Source / Uncertain</span>
    </div>
  </div>

  <div class="matrix-wrap">
    <table>
      <thead>
        <tr>
          <th class="dim-label-cell">Orthogonal Criterion</th>
          {"".join(cand_headers_html)}
        </tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
      </tbody>
      <tfoot>
        <tr>{"".join(summary_cells)}</tr>
      </tfoot>
    </table>
  </div>
  <div class="hint-tip">Tip: Click any cell to toggle underlying source evidence (Shneiderman Details-on-Demand)</div>

  {analogies_html}

  <div class="bottom-grid">
    <div class="guard-box guard-kill">
      <h3>⚖️ Kill Criteria (When Recommendation Flips)</h3>
      <ul>{kill_items}</ul>
    </div>
    <div class="guard-box guard-check">
      <h3>🧭 Falsifiable Mental Check (Theory-Building)</h3>
      <p style="margin:0;">{_esc(data["mental_check"])}</p>
    </div>
  </div>
</div>

<script>
  let showSecondary = false;
  let activeMode = 'all';
  let allExpanded = false;

  function toggleCellDetail(td) {{
    if (td.querySelector('.cell-detail')) td.classList.toggle('expanded');
  }}

  function expandAllDetails(btn) {{
    allExpanded = !allExpanded;
    document.querySelectorAll('td.cell-cand, td.cell-baseline').forEach(td => {{
      if (td.querySelector('.cell-detail')) td.classList.toggle('expanded', allExpanded);
    }});
    btn.classList.toggle('active', allExpanded);
    btn.textContent = allExpanded ? 'Collapse All Evidence' : 'Expand All Evidence';
  }}

  function refreshRows() {{
    document.querySelectorAll('tr.dim-row').forEach(row => {{
      const isSec = row.classList.contains('secondary-row');
      if (isSec && !showSecondary) {{
        row.classList.add('hidden-secondary');
        return;
      }}
      row.classList.remove('hidden-secondary');
      let keep = true;
      if (activeMode === 'diff') keep = row.dataset.diff === '1';
      if (activeMode === 'verified') keep = row.dataset.verified === '1';
      row.classList.toggle('filtered-out', !keep);
    }});
  }}

  function applyFilter(mode, btn) {{
    activeMode = mode;
    btn.parentElement.querySelectorAll('.filter-btn').forEach(b => {{
      if (b.id !== 'btn-secondary' && !b.textContent.includes('Evidence')) b.classList.remove('active');
    }});
    btn.classList.add('active');
    refreshRows();
  }}

  function toggleSecondary() {{
    showSecondary = !showSecondary;
    const btn = document.getElementById('btn-secondary');
    if (btn) {{
      btn.classList.toggle('active', showSecondary);
      btn.textContent = (showSecondary ? '- Hide Secondary Axes' : '+ Show Secondary Axes') + ' ({secondary_count})';
    }}
    refreshRows();
  }}
</script>
</body>
</html>
"""


def render_markdown_fallback(data: dict[str, Any], saved_path: pathlib.Path) -> str:
    cands = data["candidates"]
    dims = [d for d in data["dimensions"] if d.get("is_primary", True)]
    tier_sym = {"verified": "■", "pitch": "□", "uncertain": "▲"}
    headers = ["Criterion"] + [
        f"{c['name']} (0-Baseline)" if c.get("is_baseline") else c["name"] for c in cands
    ]
    lines = [
        f"**{data['title']}** - {data['verdict']}",
        "",
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for d in dims:
        row = [d["name"]]
        for c in cands:
            cell = d["cells"][c["id"]]
            sc = int(cell["score"])
            sc_s = "0" if c.get("is_baseline") else (f"+{sc}" if sc > 0 else str(sc))
            row.append(f"`{sc_s}` {tier_sym[cell['evidence_tier']]} {cell['summary']}")
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")
    lines.append(f"- **Kill Criteria**: {data['kill_criteria'][0]}")
    lines.append(f"- **Check**: {data['mental_check']}")
    lines.append(f"- **Interactive HTML Board**: `{saved_path}`")
    return "\n".join(lines)


def try_open_browser(html_path: pathlib.Path) -> bool:
    if os.environ.get("SSH_CONNECTION") or os.environ.get("CI"):
        return False
    cmd: list[str] | None = None
    if sys.platform == "darwin":
        cmd = ["open", str(html_path)]
    elif sys.platform.startswith("linux"):
        cmd = ["xdg-open", str(html_path)]
    elif sys.platform == "win32":
        cmd = ["cmd", "/c", "start", "", str(html_path)]
    if not cmd:
        return False
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False

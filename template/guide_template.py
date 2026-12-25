"""Reusable HTML renderer enforcing PoE 2 Build Guide Standard v1.0.

Provides fixed typography, semantic color variables, 240px fixed desktop sidebar
with scroll-spy + live checklist progress + mobile/half-screen drawer, 10-section
layout, 3-level reading architecture (Glance / Action / Deep Dive), and Trade2 link guards.
"""

import base64
import gzip
import html
import json


def esc(s):
    return html.escape(str(s), quote=True)


def verify_securable_urls(urls_dict):
    """Verify every Trade2 URL gunzip-decodes cleanly and uses Instant Buyout only."""
    for name, url in urls_dict.items():
        if not url:
            continue
        slug = url.rsplit("/", 1)[-1]
        raw = base64.urlsafe_b64decode(slug + "=" * (-len(slug) % 4))
        dec = json.loads(gzip.decompress(raw).decode("utf-8"))
        if dec.get("status", {}).get("option") != "securable":
            raise AssertionError(f"Non-securable Trade2 URL: {name}")


def icon_with_name(icons, key, label=None):
    """Render an item/gem icon ALWAYS paired with its full English in-game name."""
    src = icons.get(key, "")
    if not src:
        raise RuntimeError(f"Missing base64 icon for key: {key}")
    txt = label or key
    return (
        f'<span class="iname">'
        f'<img class="ic20" src="{src}" alt="{esc(txt)}" loading="lazy">'
        f'<span>{esc(txt)}</span>'
        f'</span>'
    )


def action_card(
    cid,
    num,
    title,
    necessity,
    nec_cls,
    cost,
    where,
    removes=None,
    adds=None,
    gain=None,
    fallback=None,
    warning=None,
    trade_btns=None,
    copy_text=None,
    deep_title="ทำไมต้องเปลี่ยน?",
    deep_html=None,
):
    """Render a standardized Action Checklist card enforcing 9-point Action schema."""
    rm_html = "".join(
        f'<div class="diff-row diff-rm"><span class="c-bad">🔴 ถอดออก:</span> {r}</div>'
        for r in (removes or [])
    )
    add_html = "".join(
        f'<div class="diff-row diff-add"><span class="c-good">🟢 ใส่เพิ่ม:</span> {a}</div>'
        for a in (adds or [])
    )
    diff_block = f'<div class="ac-diff">{rm_html}{add_html}</div>' if (rm_html or add_html) else ""

    warn_block = f'<div class="box box-warn" style="margin:8px 0;padding:10px 13px;"><span class="c-warn">⚠️ ข้อควรระวัง:</span> {warning}</div>' if warning else ""
    gain_block = f'<div class="ac-kv"><b>ผลที่ได้:</b> {gain}</div>' if gain else ""
    fb_block = f'<div class="ac-kv"><span class="note-sm"><b>ถ้ายังไม่มีทำอย่างไร:</b> {fallback}</span></div>' if fallback else ""

    btns = []
    for lbl, url in (trade_btns or []):
        btns.append(f'<a class="btn-primary" href="{esc(url)}" target="_blank" rel="noopener">เปิด Trade: {esc(lbl)} ↗</a>')
    if copy_text:
        btns.append(f'<button class="btn-copy" type="button" onclick="copyTxt(this, {esc(json.dumps(copy_text, ensure_ascii=False))})">คัดลอกชื่อ</button>')
    btn_block = f'<div class="ac-actions">{"".join(btns)}</div>' if btns else ""

    deep_block = (
        f'<details class="deep"><summary>▸ {esc(deep_title)}</summary>'
        f'<div class="deep-body">{deep_html}</div></details>'
        if deep_html else ""
    )

    return f'''
    <div class="ac">
      <div class="ac-head">
        <input type="checkbox" class="ac-chk" data-id="{esc(cid)}">
        <div class="ac-title-wrap">
          <h3><span class="ac-num">{esc(num)}</span>{esc(title)}</h3>
          <div class="ac-badges">
            <span class="pill {esc(nec_cls)}">{esc(necessity)}</span>
            <span class="pill p-cost">งบประมาณ: {esc(cost)}</span>
          </div>
        </div>
      </div>
      <div class="ac-where">📍 ทำที่ไหน: {where}</div>
      {diff_block}
      {gain_block}
      {fb_block}
      {warn_block}
      {btn_block}
      {deep_block}
    </div>'''


def equipment_card(
    icons,
    icon_key,
    name,
    slot,
    necessity,
    nec_cls,
    price,
    tier_label,
    tier_cls,
    replaces,
    dps_delta,
    dps_cls,
    mana_delta,
    def_delta,
    spec_rows,
    fallback,
    tier_rows=None,
    warning=None,
    trade_btns=None,
    copy_str=None,
):
    """Render a standardized Equipment Card with mandatory price, replaced item, and DPS/Mana/EHP deltas."""
    src = icons.get(icon_key, "")
    if not src:
        raise RuntimeError(f"Missing base64 icon for key: {icon_key}")

    tbl = "\n".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td></tr>" for a, b in spec_rows)

    tier_tbl = ""
    if tier_rows:
        t_body = "\n".join(
            f"<tr><td>{esc(t_name)}</td><td>{esc(t_price)}</td><td>{esc(t_gain)}</td></tr>"
            for t_name, t_price, t_gain in tier_rows
        )
        tier_tbl = (
            '<div class="tbl-wrap" style="margin:2px 0;">'
            '<table><thead><tr><th>แผน</th><th>ราคา</th><th>ผลเพิ่มเทียบก่อนหน้า</th></tr></thead>'
            f'<tbody>{t_body}</tbody></table></div>'
        )

    warn_block = (
        f'<div class="box box-warn" style="margin:2px 0;padding:8px 11px;font-size:14px;">'
        f'<span class="c-warn">⚠️ ข้อควรระวัง:</span> {esc(warning)}</div>'
        if warning else ""
    )

    btns = [
        f'<a class="btn-primary" href="{esc(url)}" target="_blank" rel="noopener">เปิด Trade: {esc(lbl)} ↗</a>'
        for lbl, url in (trade_btns or [])
    ]
    if copy_str:
        btns.append(
            f'<button class="btn-copy" type="button" onclick="copyTxt(this, {esc(json.dumps(copy_str, ensure_ascii=False))})">คัดลอกชื่อ</button>'
        )
    btn_block = f'<div class="ac-actions" style="margin-top:auto;">{"".join(btns)}</div>' if btns else ""

    return f'''
    <div class="eq-card">
      <div class="eq-head">
        <img class="ic36" src="{src}" alt="{esc(name)}" loading="lazy">
        <div style="min-width:0;flex:1;">
          <div class="ac-badges" style="margin-top:0;">
            <span class="pill {esc(nec_cls)}">{esc(necessity)} · {esc(slot)}</span>
            <span class="pill {esc(tier_cls)}">{esc(tier_label)}</span>
            <span class="pill p-cost">ราคา: {esc(price)}</span>
          </div>
          <h3 style="margin:6px 0 0;font-size:19px;">{esc(name)}</h3>
        </div>
      </div>

      <div class="eq-replaces">🔄 แทนที่: <b>{esc(replaces)}</b></div>

      <div class="eq-impact">
        <div class="eq-imp-cell">
          <div class="eq-imp-lbl">ผลต่อ DPS</div>
          <div class="eq-imp-val {esc(dps_cls)}">{esc(dps_delta)}</div>
        </div>
        <div class="eq-imp-cell">
          <div class="eq-imp-lbl">Mana / Spirit</div>
          <div class="eq-imp-val c-info">{esc(mana_delta)}</div>
        </div>
        <div class="eq-imp-cell">
          <div class="eq-imp-lbl">EHP / Stat / Res</div>
          <div class="eq-imp-val">{esc(def_delta)}</div>
        </div>
      </div>

      {tier_tbl}

      <div class="tbl-wrap" style="margin:2px 0;">
        <table><thead><tr><th>ระดับ</th><th>สเปกที่ต้องหา</th></tr></thead><tbody>{tbl}</tbody></table>
      </div>

      {warn_block}
      <p class="note-sm" style="margin:0;"><b>ถ้ายังไม่มี:</b> {esc(fallback)}</p>
      {btn_block}
    </div>'''


def render_page(
    *,
    page_title,
    build_name,
    subtitle,
    sidebar_badge,
    storage_key,
    overview_html,
    current_setup_html,
    progression_html,
    checklist_html,
    how_to_play_html,
    skill_gems_html,
    passive_tree_html,
    equipment_html,
    troubleshooting_html,
    advanced_html,
    footer_text,
):
    """Render a complete single-file PoE 2 Build Guide Standard v1.0 HTML document."""
    nav_items = [
        ("s01", "01 Overview"),
        ("s02", "02 Current Setup"),
        ("s03", "03 Progression"),
        ("s04", "04 Action Checklist"),
        ("s05", "05 How to Play"),
        ("s06", "06 Skill Gems"),
        ("s07", "07 Passive Tree"),
        ("s08", "08 Equipment"),
        ("s09", "09 Troubleshooting"),
        ("s10", "10 Advanced Details"),
    ]
    nav_links = "\n".join(
        f'<a class="nav-a" href="#{sid}" data-sec="{sid}">{esc(lbl)}</a>'
        for sid, lbl in nav_items
    )

    return f'''<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(page_title)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Thai:wght@400;500;600;700&family=Noto+Sans+Thai:wght@400;600;700&display=swap" rel="stylesheet">
<style>
  :root {{
    --bg: #0b0e14;
    --bg-elev: #111621;
    --card: #151b28;
    --card2: #0e131d;
    --border: #252e42;
    --white: #f8fafc;
    --text: #e2e8f0;
    --muted: #94a3b8;
    --green: #34d399;
    --red: #f87171;
    --yellow: #fbbf24;
    --blue: #60a5fa;
    --purple: #c084fc;
    --cyan: #22d3ee;
    --gold: #e0b861;
    --gold-dim: #7c622b;
  }}
  * {{ box-sizing: border-box; }}
  html {{ scroll-behavior: smooth; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: "IBM Plex Sans Thai", "Noto Sans Thai", "Segoe UI", Tahoma, sans-serif;
    font-size: 17px;
    line-height: 1.72;
  }}
  .app {{ display: flex; min-height: 100vh; }}

  /* Sidebar 240px on Desktop */
  .sidebar {{
    width: 240px;
    flex-shrink: 0;
    background: var(--bg-elev);
    border-right: 1px solid var(--border);
    position: sticky;
    top: 0;
    height: 100vh;
    padding: 18px 14px;
    display: flex;
    flex-direction: column;
    gap: 12px;
    overflow-y: auto;
  }}
  .sb-title {{ font-size: 17px; font-weight: 700; color: var(--white); line-height: 1.3; }}
  .sb-sub {{ font-size: 13px; color: var(--muted); }}
  .sb-progress {{
    background: var(--card2);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 11px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }}
  .sb-prog-top {{ display: flex; justify-content: space-between; font-size: 13.5px; font-weight: 700; color: var(--white); }}
  .prog-bar {{ height: 7px; background: #1e2638; border-radius: 999px; overflow: hidden; }}
  .prog-fill {{ height: 100%; background: var(--green); width: 0%; transition: width .2s; }}
  .btn-resume {{
    background: rgba(96, 165, 250, .14);
    color: var(--blue);
    border: 1px solid rgba(96, 165, 250, .4);
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    text-align: center;
    font-family: inherit;
  }}
  .btn-resume:hover {{ background: rgba(96, 165, 250, .25); }}
  .sb-nav {{ display: flex; flex-direction: column; gap: 3px; }}
  .nav-a {{
    display: block;
    text-decoration: none;
    color: var(--muted);
    font-size: 14px;
    font-weight: 500;
    padding: 6px 10px;
    border-radius: 8px;
    border-left: 3px solid transparent;
  }}
  .nav-a:hover {{ color: var(--white); background: rgba(255,255,255,.04); }}
  .nav-a.active {{
    color: var(--white);
    font-weight: 700;
    background: rgba(96, 165, 250, .12);
    border-left-color: var(--blue);
  }}
  .sb-home {{
    margin-top: auto;
    font-size: 13px;
    color: var(--muted);
    text-decoration: none;
    padding: 8px 6px 0;
    border-top: 1px solid var(--border);
  }}
  .sb-home:hover {{ color: var(--white); }}

  /* Mobile & Half-Screen Top Bar (< 1024px) */
  .mob-bar {{
    display: none;
    position: sticky;
    top: 0;
    z-index: 50;
    background: rgba(17, 22, 33, .96);
    backdrop-filter: blur(8px);
    border-bottom: 1px solid var(--border);
    padding: 10px 14px;
    gap: 10px;
    align-items: center;
    justify-content: space-between;
  }}
  .mob-left {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 14px; font-weight: 700; }}
  .mob-toggle {{
    background: var(--card);
    color: var(--white);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 6px 11px;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    font-family: inherit;
  }}
  .mob-drawer {{
    display: none;
    background: var(--bg-elev);
    border-bottom: 1px solid var(--border);
    padding: 10px 14px 14px;
  }}
  .mob-drawer.open {{ display: block; }}
  .mob-drawer .sb-nav {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px; }}

  /* Main Content */
  .main {{ flex: 1; min-width: 0; padding: 30px 36px 70px; max-width: 980px; }}
  .sec {{ padding-top: 12px; margin-bottom: 44px; scroll-margin-top: 64px; }}
  h1 {{ margin: 0 0 8px; font-size: 32px; line-height: 1.25; color: var(--white); }}
  h2 {{
    margin: 0 0 16px;
    font-size: 24px;
    line-height: 1.3;
    color: var(--white);
    border-bottom: 1px solid var(--border);
    padding-bottom: 8px;
  }}
  h3 {{ margin: 0 0 10px; font-size: 20px; line-height: 1.35; color: var(--white); }}
  p {{ margin: 0 0 12px; max-width: 740px; }}
  .sec-lead {{ color: var(--muted); font-size: 15.5px; margin-bottom: 16px; max-width: 740px; }}
  .sec-num {{ color: var(--blue); font-weight: 700; margin-right: 6px; font-size: 0.88em; }}
  .note-sm {{ font-size: 14px; color: var(--muted); max-width: 740px; }}

  /* Inline Item Icon + Name (NEVER icon alone!) */
  .iname {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-weight: 600;
    color: var(--white);
    vertical-align: middle;
  }}
  .ic20 {{
    width: 22px;
    height: 22px;
    border-radius: 4px;
    background: #0a0d14;
    border: 1px solid #2b354b;
    object-fit: contain;
    flex-shrink: 0;
  }}
  .ic36 {{
    width: 38px;
    height: 38px;
    border-radius: 8px;
    background: #0a0d14;
    border: 1px solid var(--border);
    object-fit: contain;
    padding: 2px;
    flex-shrink: 0;
  }}

  /* Semantic Text & Pills */
  .c-good {{ color: var(--green); font-weight: 700; }}
  .c-bad {{ color: var(--red); font-weight: 700; }}
  .c-warn {{ color: var(--yellow); font-weight: 700; }}
  .c-info {{ color: var(--blue); font-weight: 700; }}
  .c-opt {{ color: var(--muted); font-weight: 700; }}

  .pill {{
    display: inline-block;
    font-size: 13px;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 999px;
  }}
  .p-req {{ background: rgba(248, 113, 113, .16); color: var(--red); }}
  .p-rec {{ background: rgba(52, 211, 153, .16); color: var(--green); }}
  .p-opt {{ background: rgba(148, 163, 184, .16); color: var(--muted); }}
  .p-cost {{ background: rgba(96, 165, 250, .15); color: var(--blue); }}

  /* Budget Tier Badges ONLY */
  .tier-cheap {{ background: rgba(52, 211, 153, .18); color: var(--green); }}
  .tier-med {{ background: rgba(251, 191, 36, .18); color: var(--yellow); }}
  .tier-high {{ background: rgba(192, 132, 252, .20); color: var(--purple); }}
  .tier-bis {{ background: rgba(34, 211, 238, .20); color: var(--cyan); }}

  /* KPI Grid */
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 12px;
    margin: 16px 0 18px;
  }}
  .kpi {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 13px 15px;
  }}
  .kpi-lbl {{ font-size: 14px; color: var(--muted); }}
  .kpi-val {{ font-size: 23px; font-weight: 700; color: var(--white); margin-top: 2px; }}

  /* Callout Boxes */
  .box {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 18px;
    margin-bottom: 16px;
  }}
  .box-start {{ border-left: 4px solid var(--green); }}
  .box-warn {{ border-left: 4px solid var(--yellow); background: rgba(251, 191, 36, .06); }}
  .box-info {{ border-left: 4px solid var(--blue); }}
  .grid2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 14px; margin-bottom: 16px; }}

  /* Tables (Max 5 Columns on Main Sections!) */
  .tbl-wrap {{
    overflow-x: auto;
    border: 1px solid var(--border);
    border-radius: 12px;
    background: var(--card);
    margin: 12px 0 16px;
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 15px; }}
  th, td {{ padding: 10px 13px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: middle; }}
  th {{ background: var(--card2); color: var(--muted); font-size: 14px; font-weight: 700; }}
  tr:last-child td {{ border-bottom: none; }}

  /* Tier Tabs */
  .tier-tabs {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 14px 0 18px; }}
  .t-tab {{
    background: var(--card);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 9px 15px;
    font-size: 15px;
    font-weight: 700;
    cursor: pointer;
    font-family: inherit;
    display: inline-flex;
    align-items: center;
    gap: 8px;
  }}
  .t-tab:hover {{ border-color: var(--blue); }}
  .t-tab.active {{ border-color: var(--blue); background: rgba(96, 165, 250, .14); color: var(--white); }}
  .tier-panel {{ display: none; }}
  .tier-panel.active {{ display: block; }}

  /* Action Cards */
  .ac-list {{ display: flex; flex-direction: column; gap: 16px; margin-top: 14px; }}
  .ac {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 18px 20px;
    transition: border-color .15s, opacity .15s;
  }}
  .ac.done {{ opacity: .65; border-color: rgba(52, 211, 153, .45); }}
  .ac-head {{
    display: flex;
    align-items: flex-start;
    gap: 12px;
    margin-bottom: 10px;
  }}
  .ac-chk {{
    width: 22px;
    height: 22px;
    margin-top: 4px;
    accent-color: var(--green);
    cursor: pointer;
    flex-shrink: 0;
  }}
  .ac-title-wrap {{ flex: 1; }}
  .ac-num {{ color: var(--muted); font-weight: 700; margin-right: 6px; }}
  .ac-badges {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 5px; }}
  .ac-where {{ font-size: 15.5px; color: var(--white); margin-bottom: 10px; font-weight: 600; }}
  .ac-diff {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 8px;
    margin-bottom: 10px;
  }}
  .diff-row {{
    background: var(--card2);
    border: 1px solid var(--border);
    border-radius: 9px;
    padding: 9px 12px;
    font-size: 15px;
  }}
  .diff-rm {{ border-left: 3px solid var(--red); }}
  .diff-add {{ border-left: 3px solid var(--green); }}
  .ac-kv {{ font-size: 15.5px; margin: 6px 0; max-width: 740px; }}
  .ac-actions {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }}

  /* Buttons */
  .btn-primary, .btn-copy, .btn-jump {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-family: inherit;
    font-size: 14.5px;
    font-weight: 700;
    padding: 8px 14px;
    border-radius: 9px;
    cursor: pointer;
    text-decoration: none;
  }}
  .btn-primary {{
    background: rgba(96, 165, 250, .15);
    color: var(--blue);
    border: 1px solid rgba(96, 165, 250, .45);
  }}
  .btn-primary:hover {{ background: rgba(96, 165, 250, .28); color: var(--white); }}
  .btn-copy {{
    background: var(--card2);
    color: var(--text);
    border: 1px solid var(--border);
  }}
  .btn-copy:hover {{ border-color: var(--white); }}
  .btn-jump {{
    background: rgba(52, 211, 153, .16);
    color: var(--green);
    border: 1px solid rgba(52, 211, 153, .45);
  }}
  .btn-jump:hover {{ background: rgba(52, 211, 153, .28); }}

  /* Deep Dive Details */
  details.deep {{
    margin-top: 10px;
    background: var(--card2);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 8px 12px;
  }}
  details.deep > summary {{
    cursor: pointer;
    font-size: 14.5px;
    font-weight: 700;
    color: var(--blue);
    list-style: none;
  }}
  details.deep > summary::-webkit-details-marker {{ display: none; }}
  details.deep[open] > summary {{ margin-bottom: 8px; }}
  details.deep .deep-body {{ font-size: 15px; color: #cbd5e1; max-width: 740px; }}

  /* Equipment & Proof Gallery */
  .eq-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 16px; }}
  .eq-card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }}
  .eq-head {{ display: flex; gap: 11px; align-items: flex-start; }}
  .eq-replaces {{
    font-size: 14.5px;
    color: var(--muted);
    background: var(--card2);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 6px 10px;
  }}
  .eq-impact {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 8px;
  }}
  .eq-imp-cell {{
    background: var(--card2);
    border: 1px solid var(--border);
    border-radius: 9px;
    padding: 8px 10px;
  }}
  .eq-imp-lbl {{ font-size: 12.5px; color: var(--muted); }}
  .eq-imp-val {{ font-size: 14.5px; font-weight: 700; color: var(--white); line-height: 1.35; margin-top: 2px; }}
  @media (max-width: 600px) {{
    .eq-grid {{ grid-template-columns: 1fr; }}
    .eq-impact {{ grid-template-columns: 1fr; }}
  }}
  .gal-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 14px; margin-top: 12px; }}
  .gal-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; overflow: hidden; }}
  .gal-title {{ padding: 9px 12px; font-size: 14.5px; font-weight: 700; color: var(--white); background: var(--card2); border-bottom: 1px solid var(--border); }}
  .proof-img {{ width: 100%; height: 210px; object-fit: contain; background: #07090e; display: block; cursor: zoom-in; }}
  .gal-cap {{ padding: 9px 12px; font-size: 14px; color: var(--muted); border-top: 1px solid var(--border); }}

  /* Lightbox */
  #lightbox {{
    display: none;
    position: fixed;
    inset: 0;
    z-index: 9999;
    background: rgba(5, 7, 11, .94);
    align-items: center;
    justify-content: center;
    flex-direction: column;
    padding: 20px;
    gap: 10px;
  }}
  #lightbox.open {{ display: flex; }}
  #lightbox img {{ max-width: 96vw; max-height: 84vh; object-fit: contain; border-radius: 10px; border: 1px solid var(--border); }}
  .lb-cap {{ color: var(--white); font-size: 15px; text-align: center; max-width: 900px; }}

  footer {{ margin-top: 40px; padding-top: 16px; border-top: 1px solid var(--border); font-size: 14px; color: var(--muted); }}
  code {{ background: #1c2436; padding: 2px 6px; border-radius: 5px; font-size: 0.9em; color: var(--white); }}

  /* Mobile & Half-Screen Breakpoint */
  @media (max-width: 1024px) {{
    body {{ font-size: 16px; }}
    .app {{ flex-direction: column; }}
    .sidebar {{ display: none; }}
    .mob-bar {{ display: flex; }}
    .main {{ padding: 20px 16px 56px; }}
    h1 {{ font-size: 26px; }}
    h2 {{ font-size: 22px; }}
    h3 {{ font-size: 18px; }}
    table {{ font-size: 14px; }}
    th, td {{ padding: 8px 10px; }}
  }}
</style>
</head>
<body>
  <header class="mob-bar">
    <div class="mob-left">
      <span id="mobTierBadge" class="pill tier-cheap">🟢 Cheap</span>
      <span id="mobProg">ความคืบหน้า 0/0</span>
    </div>
    <div style="display:flex;gap:8px;">
      <button class="btn-resume" type="button" onclick="resumeNext()">ขั้นตอนค้างไว้</button>
      <button class="mob-toggle" type="button" onclick="document.getElementById('mobDrawer').classList.toggle('open')">☰ สารบัญ</button>
    </div>
  </header>
  <div id="mobDrawer" class="mob-drawer">
    <nav class="sb-nav" onclick="this.parentElement.classList.remove('open')">
      {nav_links}
    </nav>
  </div>

  <div class="app">
    <aside class="sidebar">
      <div>
        <div class="sb-title">{esc(build_name)}</div>
        <div class="sb-sub">{esc(sidebar_badge)}</div>
      </div>
      <div class="sb-progress">
        <div class="sb-prog-top">
          <span id="sbTierLbl">🟢 Cheap</span>
          <span id="sbProgText">0/0</span>
        </div>
        <div class="prog-bar"><div id="sbProgFill" class="prog-fill"></div></div>
        <button class="btn-resume" type="button" onclick="resumeNext()">ไปยังขั้นตอนค้างไว้ →</button>
      </div>
      <nav class="sb-nav">
        {nav_links}
      </nav>
      <a class="sb-home" href="../">← กลับหน้ารวม Build Guides</a>
    </aside>

    <main class="main">
      <section id="s01" class="sec">
        {overview_html}
      </section>
      <section id="s02" class="sec">
        <h2><span class="sec-num">02</span> Current Setup — สถานะตัวละครตอนนี้</h2>
        {current_setup_html}
      </section>
      <section id="s03" class="sec">
        <h2><span class="sec-num">03</span> Progression — เลือกแผนตามงบประมาณ</h2>
        {progression_html}
      </section>
      <section id="s04" class="sec">
        <h2><span class="sec-num">04</span> Action Checklist — ขั้นตอนลงมือทำ</h2>
        {checklist_html}
      </section>
      <section id="s05" class="sec">
        <h2><span class="sec-num">05</span> How to Play — วิธีเล่นจริงตามสถานการณ์</h2>
        {how_to_play_html}
      </section>
      <section id="s06" class="sec">
        <h2><span class="sec-num">06</span> Skill Gems — สกิลและ Support Gem</h2>
        {skill_gems_html}
      </section>
      <section id="s07" class="sec">
        <h2><span class="sec-num">07</span> Passive Tree — การลงแต้มและ Ascendancy</h2>
        {passive_tree_html}
      </section>
      <section id="s08" class="sec">
        <h2><span class="sec-num">08</span> Equipment — ของที่ต้องใช้และลิงก์ซื้อ</h2>
        {equipment_html}
      </section>
      <section id="s09" class="sec">
        <h2><span class="sec-num">09</span> Troubleshooting — ปัญหาที่พบบ่อย</h2>
        {troubleshooting_html}
      </section>
      <section id="s10" class="sec">
        <h2><span class="sec-num">10</span> Advanced Details — ข้อมูลเชิงลึกและหลักฐาน</h2>
        {advanced_html}
      </section>
      <footer>{footer_text}</footer>
    </main>
  </div>

  <div id="lightbox" onclick="this.classList.remove('open')">
    <img id="lbImg" src="" alt="">
    <div class="lb-cap" id="lbCap"></div>
  </div>

<script>
  const STORE_KEY = {json.dumps(storage_key)};
  let state = JSON.parse(localStorage.getItem(STORE_KEY) || '{{}}');
  if (!state.checks) state.checks = {{}};
  if (!state.tier) state.tier = 'cheap';

  const TIER_META = {{
    cheap: {{ label: '🟢 Cheap', cls: 'tier-cheap' }},
    med:   {{ label: '🟡 Medium', cls: 'tier-med' }},
    high:  {{ label: '🟣 High', cls: 'tier-high' }},
    bis:   {{ label: '🔵 BiS', cls: 'tier-bis' }}
  }};

  function saveState() {{
    localStorage.setItem(STORE_KEY, JSON.stringify(state));
  }}

  function selectTier(tier, shouldScroll) {{
    if (!TIER_META[tier]) tier = 'cheap';
    state.tier = tier;
    saveState();

    document.querySelectorAll('.t-tab').forEach(btn => {{
      btn.classList.toggle('active', btn.dataset.tier === tier);
    }});
    document.querySelectorAll('.tier-panel').forEach(p => {{
      p.classList.toggle('active', p.dataset.tier === tier);
    }});
    updateProgress();
    if (shouldScroll) {{
      const el = document.getElementById('s04');
      if (el) el.scrollIntoView({{ behavior: 'smooth' }});
    }}
  }}

  function updateProgress() {{
    const activePanel = document.querySelector('.tier-panel.active');
    if (!activePanel) return;
    const chks = Array.from(activePanel.querySelectorAll('.ac-chk'));
    const done = chks.filter(c => c.checked).length;
    const total = chks.length;
    const pct = total ? Math.round((done / total) * 100) : 0;

    const meta = TIER_META[state.tier] || TIER_META.cheap;
    const mobBadge = document.getElementById('mobTierBadge');
    mobBadge.textContent = meta.label;
    mobBadge.className = 'pill ' + meta.cls;
    document.getElementById('mobProg').textContent = 'ความคืบหน้า ' + done + '/' + total;

    document.getElementById('sbTierLbl').textContent = meta.label;
    document.getElementById('sbProgText').textContent = done + '/' + total;
    document.getElementById('sbProgFill').style.width = pct + '%';

    const panelProg = activePanel.querySelector('.panel-prog');
    if (panelProg) panelProg.textContent = 'ความคืบหน้า ' + done + '/' + total;
  }}

  function resumeNext() {{
    const activePanel = document.querySelector('.tier-panel.active');
    if (!activePanel) return;
    const firstOpen = activePanel.querySelector('.ac-chk:not(:checked)');
    const target = firstOpen ? firstOpen.closest('.ac') : activePanel;
    if (target) target.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
  }}

  function copyTxt(btn, txt) {{
    if (navigator.clipboard && navigator.clipboard.writeText) {{
      navigator.clipboard.writeText(txt);
    }} else {{
      const ta = document.createElement('textarea');
      ta.value = txt;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
    }}
    const old = btn.textContent;
    btn.textContent = 'คัดลอกแล้ว ✓';
    setTimeout(() => {{ btn.textContent = old; }}, 1400);
  }}

  function openZoom(src, alt) {{
    document.getElementById('lbImg').src = src;
    document.getElementById('lbCap').textContent = (alt || '') + ' (คลิกหรือกด Esc เพื่อปิด)';
    document.getElementById('lightbox').classList.add('open');
  }}
  document.addEventListener('keydown', e => {{
    if (e.key === 'Escape') document.getElementById('lightbox').classList.remove('open');
  }});

  // Restore checkboxes
  document.querySelectorAll('.ac-chk').forEach(ch => {{
    const id = ch.dataset.id;
    ch.checked = !!state.checks[id];
    ch.closest('.ac').classList.toggle('done', ch.checked);
    ch.addEventListener('change', () => {{
      state.checks[id] = ch.checked;
      ch.closest('.ac').classList.toggle('done', ch.checked);
      saveState();
      updateProgress();
    }});
  }});

  // Scroll-spy for Sidebar
  const navLinks = document.querySelectorAll('.sidebar .nav-a');
  const obs = new IntersectionObserver(entries => {{
    entries.forEach(en => {{
      if (en.isIntersecting) {{
        const id = en.target.id;
        navLinks.forEach(a => a.classList.toggle('active', a.dataset.sec === id));
      }}
    }});
  }}, {{ rootMargin: '-20% 0px -65% 0px' }});
  document.querySelectorAll('main .sec').forEach(s => obs.observe(s));

  selectTier(state.tier, false);
</script>
</body>
</html>'''

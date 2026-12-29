"""Reusable HTML renderer enforcing PoE 2 Build Guide Standard v1.0.

Provides fixed typography, semantic color variables, 240px fixed desktop sidebar
with scroll-spy + live checklist progress + mobile/half-screen drawer, 10-section
layout, 3-level reading architecture (Glance / Action / Deep Dive), and Trade2 link guards.
"""

import base64
import gzip
import html
import json
import re


def esc(s):
    return html.escape(str(s), quote=True)


def _infer_tone(txt, default="neutral"):
    """Infer semantic tone (pos/neg/warn/neutral) from metric text."""
    s = str(txt)
    if any(k in s for k in ["ระวัง", "ห้าม", "เสีย", "ต้องมี", "ต้องเตรียม"]):
        return "warn"
    if re.search(r'(?:^|[\s(])(?:−|(?<!\d)-)\d', s) or "ลดลง" in s:
        # Check if net positive exists alongside minor cost (e.g. "+51.9% ... −" handled per-cell)
        if not re.search(r'(?:^|[\s(])\+\d', s):
            return "neg"
    if "0.0%" in s or "เท่าเดิม" in s:
        return "neutral"
    if re.search(r'(?:^|[\s(])\+\d', s) or "ดีขึ้น" in s or "เปิด " in s:
        return "pos"
    return default


def _render_delta_grid(deltas, cols=4):
    """Render a 4-column colored Delta Strip for Action Cards & Equipment Cards."""
    if not deltas:
        return ""
    cards = []
    for item in deltas:
        if len(item) == 4:
            lbl, val, sub, tone = item
        elif len(item) == 3:
            lbl, val, third = item
            if third in ("pos", "neg", "warn", "info", "neutral"):
                sub, tone = "", third
            else:
                sub, tone = third, _infer_tone(val)
        else:
            lbl, val = item[0], item[1]
            sub, tone = "", _infer_tone(val)

        tone_cls = f"d-{tone}" if tone in ("pos", "neg", "warn", "info", "neutral") else "d-neutral"
        sub_html = f'<div class="d-sub">{esc(sub)}</div>' if sub else ""
        cards.append(
            f'<div class="delta-cell {tone_cls}">'
            f'<div class="d-lbl">{esc(lbl)}</div>'
            f'<div class="d-val">{esc(val)}</div>'
            f'{sub_html}'
            f'</div>'
        )
    grid_cls = "delta-grid" if cols == 4 else "delta-grid delta-grid-3"
    return f'<div class="{grid_cls}">{"".join(cards)}</div>'


_SKIP_COLORIZE_RE = re.compile(
    r'(<script\b[^>]*>.*?</script>'
    r'|<style\b[^>]*>.*?</style>'
    r'|<code\b[^>]*>.*?</code>'
    r'|<button\b[^>]*>.*?</button>'
    r'|<a\b[^>]*>.*?</a>'
    r'|<span\b[^>]*class="[^"]*\b(?:c-|pill|tier-|val-|d-)[^"]*"[^>]*>.*?</span>'
    r'|<[^>]+>)',
    re.S | re.I,
)
_POS_METRIC_RE = re.compile(
    r'(?<![A-Za-z0-9/+\-])(\+\d+(?:[.,]\d+)?(?:\s*(?:–|ถึง)\s*\+?\d+(?:[.,]\d+)?)?(?:\s*(?:%|K|M|/s|ต่อวิ|ต่อศพ|EHP|Mana(?:/นัด|/s)?|Spirit|Stacks?|Str(?:ength)?|Dex(?:terity)?|Int(?:elligence)?|Proj(?:ectile)?|Arrow|Level))?)(?![A-Za-z0-9])'
)
_NEG_METRIC_RE = re.compile(
    r'(?<![A-Za-z0-9/+\-−])((?:−|(?<!\d)-)\d+(?:[.,]\d+)?(?:\s*(?:–|ถึง)\s*[−-]?\d+(?:[.,]\d+)?)?(?:\s*(?:%|K|M|/s|ต่อวิ|EHP|Mana(?:/นัด|/s)?))?)(?![A-Za-z0-9])'
)


def colorize_metrics(fragment):
    """Automatically highlight +values in emerald green and -values in coral red outside tags/links."""
    parts = _SKIP_COLORIZE_RE.split(fragment)
    out = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1 or not part:
            out.append(part)
            continue
        txt = _POS_METRIC_RE.sub(r'<span class="val-pos">\1</span>', part)
        txt = _NEG_METRIC_RE.sub(r'<span class="val-neg">\1</span>', txt)
        out.append(txt)
    return "".join(out)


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
    deltas=None,
    gain=None,
    fallback=None,
    warning=None,
    trade_btns=None,
    copy_text=None,
    visual_html=None,
    deep_title="ทำไมต้องเปลี่ยน?",
    deep_html=None,
):
    """Render a standardized Action Checklist card enforcing 9-point Action schema + 4-cell colored deltas."""
    rm_html = "".join(
        f'<div class="diff-row diff-rm"><span class="c-bad">🔴 ถอดออก:</span> {r}</div>'
        for r in (removes or [])
    )
    add_html = "".join(
        f'<div class="diff-row diff-add"><span class="c-good">🟢 ใส่เพิ่ม:</span> {a}</div>'
        for a in (adds or [])
    )
    diff_block = f'<div class="ac-diff">{rm_html}{add_html}</div>' if (rm_html or add_html) else ""

    deltas_block = _render_delta_grid(deltas, cols=4) if deltas else ""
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

    card_tone = "ac-req" if nec_cls == "p-req" else ("ac-rec" if nec_cls == "p-rec" else "ac-opt")
    return f'''
    <div class="ac {card_tone}">
      <div class="ac-head">
        <input type="checkbox" class="ac-chk" data-id="{esc(cid)}">
        <div class="ac-title-wrap">
          <h3><span class="ac-num">{esc(num)}</span>{esc(title)}</h3>
          <div class="ac-badges">
            <span class="pill {esc(nec_cls)}">{esc(necessity)}</span>
            <span class="pill p-price">ราคา: {esc(cost)}</span>
          </div>
        </div>
      </div>
      <div class="ac-where">📍 ทำที่ไหน: {where}</div>
      {diff_block}
      {deltas_block}
      {gain_block}
      {f'<div class="ac-visual">{visual_html}</div>' if visual_html else ""}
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
    dps_cls=None,
    mana_delta=None,
    def_delta=None,
    spec_rows=None,
    fallback="",
    tier_rows=None,
    warning=None,
    trade_btns=None,
    copy_str=None,
    deltas=None,
    stat_delta=None,
):
    """Render a standardized Equipment Card with colored 4-cell DPS/Mana/EHP/Stat deltas & price badge."""
    src = icons.get(icon_key, "")
    if not src:
        raise RuntimeError(f"Missing base64 icon for key: {icon_key}")

    tbl = "\n".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td></tr>" for a, b in (spec_rows or []))

    tier_tbl = ""
    if tier_rows:
        t_body = "\n".join(
            f"<tr><td>{esc(t_name)}</td><td><span class=\"price-txt\">{esc(t_price)}</span></td><td>{esc(t_gain)}</td></tr>"
            for t_name, t_price, t_gain in tier_rows
        )
        tier_tbl = (
            '<div class="tbl-wrap" style="margin:2px 0;">'
            '<table><thead><tr><th>แผน</th><th>ราคา</th><th>ผลเพิ่มเทียบก่อนหน้า</th></tr></thead>'
            f'<tbody>{t_body}</tbody></table></div>'
        )

    if deltas:
        impact_block = _render_delta_grid(deltas, cols=4)
    else:
        dps_tone = "pos" if dps_cls == "c-good" else ("neg" if dps_cls == "c-bad" else ("warn" if dps_cls == "c-warn" else _infer_tone(dps_delta)))
        built = [
            ("⚔️ ผลต่อ DPS", dps_delta, dps_tone),
            ("💧 Mana / Spirit", mana_delta or "เท่าเดิม", _infer_tone(mana_delta or "")),
            ("🛡️ ผลต่อ EHP", def_delta or "0.0% (เท่าเดิม)", _infer_tone(def_delta or "")),
        ]
        if stat_delta:
            built.append(("🧬 Stat / เงื่อนไข", stat_delta, _infer_tone(stat_delta, "info")))
        impact_block = _render_delta_grid(built, cols=4 if stat_delta else 3)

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

    eq_tier_cls = f"eq-{tier_cls}" if tier_cls in ("tier-cheap", "tier-med", "tier-high", "tier-bis") else ""
    return f'''
    <div class="eq-card {eq_tier_cls}">
      <div class="eq-head">
        <img class="ic36" src="{src}" alt="{esc(name)}" loading="lazy">
        <div style="min-width:0;flex:1;">
          <div class="ac-badges" style="margin-top:0;">
            <span class="pill {esc(nec_cls)}">{esc(necessity)} · {esc(slot)}</span>
            <span class="pill {esc(tier_cls)}">{esc(tier_label)}</span>
            <span class="pill p-price">ราคา: {esc(price)}</span>
          </div>
          <h3 style="margin:6px 0 0;font-size:19px;">{esc(name)}</h3>
        </div>
      </div>

      <div class="eq-replaces">🔄 แทนที่: <b>{esc(replaces)}</b></div>

      {impact_block}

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
  .c-good, .val-pos {{ color: #34d399; font-weight: 700; }}
  .c-bad, .val-neg {{ color: #fb7185; font-weight: 700; }}
  .c-warn, .val-warn {{ color: #fbbf24; font-weight: 700; }}
  .c-info {{ color: #60a5fa; font-weight: 700; }}
  .c-opt, .val-neutral {{ color: #94a3b8; font-weight: 700; }}
  .price-txt {{ color: #fcd34d; font-weight: 700; }}

  .pill {{
    display: inline-block;
    font-size: 13px;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 999px;
  }}
  .p-req {{ background: rgba(248, 113, 113, .16); color: #fda4af; border: 1px solid rgba(248, 113, 113, .32); }}
  .p-rec {{ background: rgba(52, 211, 153, .16); color: #6ee7b7; border: 1px solid rgba(52, 211, 153, .32); }}
  .p-opt {{ background: rgba(148, 163, 184, .16); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, .28); }}
  .p-cost {{ background: rgba(96, 165, 250, .15); color: #93c5fd; border: 1px solid rgba(96, 165, 250, .32); }}
  .p-price {{ background: rgba(245, 158, 11, .16); color: #fcd34d; border: 1px solid rgba(245, 158, 11, .40); }}

  /* Section header badge */
  .sec-num {{
    display: inline-block;
    background: rgba(56, 189, 248, .15);
    color: #38bdf8;
    border: 1px solid rgba(56, 189, 248, .35);
    border-radius: 8px;
    padding: 1px 9px;
    font-weight: 700;
    margin-right: 8px;
    font-size: 0.84em;
  }}

  /* Budget Tier Badges ONLY */
  .tier-cheap {{ background: rgba(52, 211, 153, .18); color: #34d399; border: 1px solid rgba(52, 211, 153, .35); }}
  .tier-med {{ background: rgba(251, 191, 36, .18); color: #fbbf24; border: 1px solid rgba(251, 191, 36, .35); }}
  .tier-high {{ background: rgba(192, 132, 252, .20); color: #d8b4fe; border: 1px solid rgba(192, 132, 252, .38); }}
  .tier-bis {{ background: rgba(34, 211, 238, .20); color: #22d3ee; border: 1px solid rgba(34, 211, 238, .38); }}

  /* KPI Grid */
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 12px;
    margin: 16px 0 18px;
  }}
  .kpi {{
    background: linear-gradient(180deg, rgba(255,255,255,.025), rgba(14,19,29,.85)), var(--card);
    border: 1px solid var(--border);
    border-top: 3px solid rgba(96, 165, 250, .55);
    border-radius: 12px;
    padding: 13px 15px;
  }}
  .kpi:nth-child(2) {{ border-top-color: rgba(52, 211, 153, .65); }}
  .kpi:nth-child(3) {{ border-top-color: rgba(248, 113, 113, .65); }}
  .kpi:nth-child(4) {{ border-top-color: rgba(251, 191, 36, .65); }}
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
  .box-start {{ border-left: 4px solid var(--green); background: linear-gradient(135deg, rgba(52, 211, 153, .11), rgba(21, 27, 40, .96)); }}
  .box-warn {{ border-left: 4px solid var(--yellow); background: linear-gradient(135deg, rgba(251, 191, 36, .10), rgba(21, 27, 40, .96)); }}
  .box-info {{ border-left: 4px solid var(--blue); background: linear-gradient(135deg, rgba(96, 165, 250, .10), rgba(21, 27, 40, .96)); }}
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
  th {{ background: #101726; color: #cbd5e1; font-size: 14px; font-weight: 700; }}
  tbody tr:nth-child(even) {{ background: rgba(255, 255, 255, .018); }}
  tr:last-child td {{ border-bottom: none; }}

  /* 4-Cell Colored Delta Strip (Action Cards & Equipment Cards) */
  .delta-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    margin: 4px 0 6px;
  }}
  .delta-grid-3 {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
  .delta-cell {{
    background: var(--card2);
    border: 1px solid var(--border);
    border-left: 3px solid var(--border);
    border-radius: 9px;
    padding: 8px 11px;
  }}
  .delta-cell.d-pos {{
    background: linear-gradient(135deg, rgba(52, 211, 153, .13), rgba(14, 19, 29, .95));
    border-color: rgba(52, 211, 153, .36);
    border-left-color: #34d399;
  }}
  .delta-cell.d-neg {{
    background: linear-gradient(135deg, rgba(248, 113, 113, .13), rgba(14, 19, 29, .95));
    border-color: rgba(248, 113, 113, .38);
    border-left-color: #fb7185;
  }}
  .delta-cell.d-warn {{
    background: linear-gradient(135deg, rgba(251, 191, 36, .12), rgba(14, 19, 29, .95));
    border-color: rgba(251, 191, 36, .38);
    border-left-color: #fbbf24;
  }}
  .delta-cell.d-info {{
    background: linear-gradient(135deg, rgba(96, 165, 250, .12), rgba(14, 19, 29, .95));
    border-color: rgba(96, 165, 250, .35);
    border-left-color: #60a5fa;
  }}
  .delta-cell.d-neutral {{
    background: rgba(148, 163, 184, .06);
    border-color: #293449;
    border-left-color: #64748b;
  }}
  .d-lbl {{ font-size: 12.5px; color: var(--muted); font-weight: 600; }}
  .d-val {{ font-size: 15px; font-weight: 700; color: var(--white); line-height: 1.35; margin-top: 2px; }}
  .delta-cell.d-pos .d-val, .delta-cell.d-pos .val-pos {{ color: #34d399; }}
  .delta-cell.d-neg .d-val, .delta-cell.d-neg .val-pos, .delta-cell.d-neg .val-neg {{ color: #fb7185; }}
  .delta-cell.d-warn .d-val, .delta-cell.d-warn .val-pos, .delta-cell.d-warn .val-neg {{ color: #fbbf24; }}
  .delta-cell.d-info .d-val, .delta-cell.d-info .val-pos {{ color: #7dd3fc; }}
  .delta-cell.d-neutral .d-val {{ color: #cbd5e1; }}
  .d-sub {{ font-size: 12.5px; color: var(--muted); margin-top: 2px; }}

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
    border-left: 4px solid rgba(96, 165, 250, .55);
    border-radius: 14px;
    padding: 18px 20px;
    transition: border-color .15s, opacity .15s;
  }}
  .ac.ac-req {{ border-left-color: rgba(248, 113, 113, .70); }}
  .ac.ac-rec {{ border-left-color: rgba(52, 211, 153, .70); }}
  .ac.ac-opt {{ border-left-color: rgba(148, 163, 184, .55); }}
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

  /* Deep Dive Details & Visual Passive Tree Maps */
  .ac-visual {{
    margin: 10px 0 4px;
    background: #070a10;
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
  }}
  .ac-visual-cap {{
    padding: 7px 11px;
    font-size: 13.5px;
    color: var(--muted);
    background: var(--card2);
    border-top: 1px solid var(--border);
  }}
  .tree-diagram {{
    width: 100%;
    height: auto;
    max-height: 440px;
    object-fit: contain;
    display: block;
    background: #070a10;
    cursor: zoom-in;
  }}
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
  .eq-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(380px, 1fr)); gap: 16px; }}
  .eq-card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-top: 3px solid var(--blue);
    border-radius: 14px;
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }}
  .eq-card.eq-tier-cheap {{ border-top-color: #34d399; }}
  .eq-card.eq-tier-med {{ border-top-color: #fbbf24; }}
  .eq-card.eq-tier-high {{ border-top-color: #c084fc; }}
  .eq-card.eq-tier-bis {{ border-top-color: #22d3ee; }}
  .eq-head {{ display: flex; gap: 11px; align-items: flex-start; }}
  .eq-replaces {{
    font-size: 14.5px;
    color: var(--muted);
    background: var(--card2);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 6px 10px;
  }}
  @media (max-width: 600px) {{
    .eq-grid {{ grid-template-columns: 1fr; }}
    .delta-grid, .delta-grid-3 {{ grid-template-columns: 1fr; }}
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

/* Guide reader */
.main {{margin-inline:auto;overflow-wrap:anywhere}}
.main :is(.pill,.iname,.t-tab,.btn,.btn-sec,code) {{white-space:normal;max-width:100%;overflow-wrap:anywhere}}
.main :is(.ac-title-wrap,.ac-head,.ac-diff,.ac-kv,.diff-row,.iname, .iname span) {{min-width:0}}
.main img {{max-width:100%}}
.main p {{max-width:740px}}
.main .sec {{border-top:1px solid var(--border);padding-top:24px;scroll-margin-top:85px}}
.main .ac {{scroll-margin-top:92px}}
.main .ac.done {{opacity:1}}
.ac-chk {{flex:none}}
.ac-chk:focus-visible,.main :focus-visible {{outline:3px solid #93c5fd;outline-offset:3px}}
.reader {{padding:0 0 28px}}
.reader a {{color:#a5d2ff;text-decoration:none}}
.reader a:hover {{text-decoration:underline}}
.reader small {{color:#b0bfd3;font-size:14px}}
.reader h1 {{margin:14px 0 0;line-height:1.4}}
.reader .routes {{display:flex;flex-wrap:wrap;gap:6px 18px;margin:14px 0 22px;font-size:16px;font-weight:600}}
.reader .next {{background:linear-gradient(105deg,#132840,#111e30);border:1px solid #305478;border-radius:14px;padding:18px 20px}}
.reader label {{display:block;color:#b1c8df;font-size:14px;margin-bottom:5px}}
.reader select {{background:#101924;color:white;font:inherit;font-size:16px;width:100%;border:1px solid #46617a;border-radius:7px;padding:9px}}
.reader strong {{display:block;font-size:20px;line-height:1.55;color:white;margin:5px 0 16px}}
.reader button {{background:#9cd4ff;color:#081724;font:inherit;font-weight:700;cursor:pointer;padding:9px 18px;border:0;border-radius:8px}}
.reader button:hover {{background:#cdeaff}}
.reader .status {{display:flex;justify-content:space-between;gap:8px;margin:16px 0 0;color:#afcce7;font-size:15px}}
.reader .plan-link {{font-size:15px;margin-left:14px}}
.sb-prog-top {{gap:6px}}
#sbProgText {{flex:none}}
.mob-drawer {{position:fixed;inset:var(--bar,70px) 0 auto;max-height:calc(100dvh - var(--bar,70px));overflow:auto;z-index:49}}
.mob-left {{min-width:0;flex:1;display:grid;gap:0}}
.mob-bar>div:last-child {{flex:none}}
#mobTierBadge {{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:100%;font-size:14px}}
#mobProg {{font-size:14px}}
.main .table-scroll {{overflow-x:auto;max-width:100%}}
.main .tier-tabs {{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}}
.main .t-tab {{text-align:left;line-height:1.5;min-height:46px;font-size:15px;white-space:normal}}
.main .t-tab.active {{box-shadow:inset 4px 0 #93c5fd}}
.main .ac-head {{align-items:flex-start}}
.main .ac-chk {{width:24px;height:24px}}
.main .ac {{border-radius:12px}}
@media(max-width:700px){{
  .main .tier-tabs {{grid-template-columns:1fr}}
  .reader .next {{padding:14px}}
  .reader strong {{font-size:18px}}
  .mob-bar {{padding:8px;gap:4px}}
  .mob-toggle,.mob-bar .btn-resume {{padding:8px;font-size:14px}}
  .main :is(.ac,.eq,.box) {{padding:12px}}
  .main .ac-diff {{grid-template-columns:1fr}}
  .main .sec {{margin-bottom:28px}}
}}
@media(prefers-reduced-motion:reduce){{html {{scroll-behavior:auto!important}}}}

/* Visual checklist */
:root {{--ink:#f4ede2;--gold:#f1c78a}}
body {{background:#0d1016}}
.main {{max-width:1100px;padding-top:20px}}
.reader {{padding-bottom:0}}
.reader .hero {{display:flex;align-items:center;gap:16px;margin:14px 0}}
.hero .ic20 {{width:80px;height:80px;border-radius:16px;background:radial-gradient(#44352e,#141720);border:1px solid #785936;padding:5px}}
.hero h1 {{font-size:clamp(24px,3vw,32px);margin:0;color:var(--ink)}}
.reader .routes {{margin:10px 0 16px;gap:5px 16px}}
.routes a {{padding:5px 0;color:#b4c6dc;border-bottom:2px solid transparent}}
.routes a.active {{color:var(--gold);border-color:var(--gold)}}
.reader .view-switch {{float:right;background:none;color:#bcd7f6;padding:0;font-size:15px}}
.reader .next {{display:none}}
.doing .next {{display:flex;align-items:center;gap:14px;background:none;border:none;padding:0;flex-wrap:wrap}}
.next #plan {{flex:1;min-width:0;background:#1b2330;font-weight:600}}
.next label,.next .plan-link {{margin:0}}
.next [aria-live],.next button {{display:none}}
.steps {{display:none;scroll-margin-top:88px}}
.doing .steps {{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0 10px}}
.steps button,.step-controls button {{background:#19202b;color:#bdccdd;border:1px solid #344052;padding:6px 12px;font:600 16px/1.6 Tahoma;font-family:inherit;border-radius:8px;cursor:pointer;min-width:42px}}
.steps button:hover,.step-controls button:hover {{background:#324055;color:white}}
.steps button.checked {{color:#63e4b7}}
.steps button[aria-current=true],.step-controls button:last-child {{background:var(--gold);color:#251b0d;border-color:var(--gold)}}
.step-controls button:disabled {{background:#16372f;color:#88efca;border:1px solid #295346}}
.step-controls {{display:none}}
.doing .step-controls {{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}}
.step-controls button:last-child {{margin-left:auto}}
.doing #s04 {{padding:0;border:0}}
.doing #s04 > :is(h2,.tier-tabs,p),.doing .tier-panel .panel-prog,.doing .ac:not(.chosen) {{display:none}}
.doing .ac-list {{margin-top:0}}
.main .ac {{background:#141a24;border:1px solid #344154;padding:20px}}
.main .ac-head h3 {{font-size:21px;line-height:1.55}}
.main .ac-head .ac-num {{display:none}}
.main .ac-diff {{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:16px 0}}
.swap:only-child {{grid-column:1/-1}}
.swap {{background:#0f151e;padding:12px;border-radius:12px;border:1px solid #303a46}}
.swap-label {{font-weight:700;font-size:17px;padding:0 5px 8px}}
.swap-rm .swap-label {{color:#ff9b99}}
.swap-add .swap-label {{color:#65e2b7}}
.swap .diff-row {{background:none;border:0;border-top:1px solid #283341;border-radius:0;padding:10px 4px;font-size:15px;color:#bac5d6}}
.swap .iname {{display:flex;gap:12px;font-size:17px;line-height:1.5}}
.swap img.ic20,.eq-head img.ic36 {{width:68px;height:68px;padding:3px;object-fit:contain;border-radius:9px;background:radial-gradient(#283041,#0a0c10);border:1px solid #475465;cursor:zoom-in}}
.eq-head img.ic36 {{width:88px;height:100px}}
.hero img {{cursor:zoom-in}}
.main .eq-grid {{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(370px,100%),1fr));align-items:start;gap:14px}}
.eq-card:has(.spec[open]) {{grid-column:1/-1}}
.numbers,.spec {{border-top:1px solid #334151;margin-top:12px}}
.numbers summary,.spec summary {{color:#a3cdfc;font-weight:600;cursor:pointer;padding:12px 0}}
.main .box-warn {{font-size:16px;line-height:1.65}}
.main .ac-visual {{max-width:100%}}
#lightbox img {{min-width:min(200px,80vw)}}
@media(max-width:700px){{
.main .ac {{padding:12px}}
.hero .ic20 {{width:58px;height:58px}}
.reader .hero {{gap:10px}}
.reader .routes {{font-size:15px;gap:3px 12px}}
.doing .next {{gap:8px}}
.next label {{display:none}}
.main .ac-head h3 {{font-size:18px}}
.main .ac-diff {{gap:7px}}
.swap {{padding:7px}}
.swap .iname {{flex-direction:column;align-items:flex-start;font-size:15px;gap:5px}}
.swap .diff-row {{font-size:14px}}
.swap img.ic20 {{width:56px;height:56px}}
.eq-head img.ic36 {{width:66px;height:80px}}
.step-controls button {{font-size:14px;padding:6px 8px}}
}}

.steps button {{display:flex;align-items:center;gap:7px;padding:4px 8px;justify-content:center}}
.steps img {{width:34px;height:34px;object-fit:contain;background:#090d13;border-radius:5px}}
.plan-summary summary {{font-size:15px;color:#adc7dd;cursor:pointer;padding:0 0 6px}}
.doing .ac-list {{margin-top:5px}}
.main .ac-where {{font-size:15px;margin-bottom:6px}}
@media(max-width:700px){{.steps img {{width:28px;height:28px}}.steps button{{gap:4px;padding:3px 6px}}.reader .view-switch{{font-size:14px}}}}

.main .box-warn summary {{color:#ffd493;cursor:pointer;font-weight:600}}
.doing .ac:has(.ac-where) .ac-head {{margin-bottom:6px}}
.main .ac-diff .swap .diff-row img {{cursor:zoom-in}}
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
        {colorize_metrics(overview_html)}
      </section>
      <section id="s02" class="sec">
        <h2><span class="sec-num">02</span> Current Setup — สถานะตัวละครตอนนี้</h2>
        {colorize_metrics(current_setup_html)}
      </section>
      <section id="s03" class="sec">
        <h2><span class="sec-num">03</span> Progression — เลือกแผนตามงบประมาณ</h2>
        {colorize_metrics(progression_html)}
      </section>
      <section id="s04" class="sec">
        <h2><span class="sec-num">04</span> Action Checklist — ขั้นตอนลงมือทำ</h2>
        {colorize_metrics(checklist_html)}
      </section>
      <section id="s05" class="sec">
        <h2><span class="sec-num">05</span> How to Play — วิธีเล่นจริงตามสถานการณ์</h2>
        {colorize_metrics(how_to_play_html)}
      </section>
      <section id="s06" class="sec">
        <h2><span class="sec-num">06</span> Skill Gems — สกิลและ Support Gem</h2>
        {colorize_metrics(skill_gems_html)}
      </section>
      <section id="s07" class="sec">
        <h2><span class="sec-num">07</span> Passive Tree — การลงแต้มและ Ascendancy</h2>
        {colorize_metrics(passive_tree_html)}
      </section>
      <section id="s08" class="sec">
        <h2><span class="sec-num">08</span> Equipment — ของที่ต้องใช้และลิงก์ซื้อ</h2>
        {colorize_metrics(equipment_html)}
      </section>
      <section id="s09" class="sec">
        <h2><span class="sec-num">09</span> Troubleshooting — ปัญหาที่พบบ่อย</h2>
        {colorize_metrics(troubleshooting_html)}
      </section>
      <section id="s10" class="sec">
        <h2><span class="sec-num">10</span> Advanced Details — ข้อมูลเชิงลึกและหลักฐาน</h2>
        {colorize_metrics(advanced_html)}
      </section>
      <footer>{colorize_metrics(footer_text)}</footer>
    </main>
  </div>

  <div id="lightbox" onclick="this.classList.remove('open')">
    <img id="lbImg" src="" alt="">
    <div class="lb-cap" id="lbCap"></div>
  </div>

<script>
  const STORE_KEY = {json.dumps(storage_key)};
  let state = {{}};
  try {{ state = JSON.parse(localStorage.getItem(STORE_KEY)) || {{}}; }} catch {{}}
  if (typeof state !== 'object' || Array.isArray(state)) state = {{}};
  if (!state.checks) state.checks = {{}};
  if (!state.tier) state.tier = 'cheap';

  const TIER_META = {{
    cheap: {{ label: '🟢 Cheap', cls: 'tier-cheap' }},
    med:   {{ label: '🟡 Medium', cls: 'tier-med' }},
    high:  {{ label: '🟣 High', cls: 'tier-high' }},
    bis:   {{ label: '🔵 BiS', cls: 'tier-bis' }}
  }};

  function saveState() {{
    try {{ localStorage.setItem(STORE_KEY, JSON.stringify(state)); }}
    catch {{ one('.reader label').textContent = 'เลือกแผน · บันทึกได้เฉพาะหน้านี้'; }}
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
      if (section() !== 'full') {{ location.hash = 's04'; showSection(); return; }}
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

    refreshReader(activePanel, done, total);
    const meta = TIER_META[state.tier] || TIER_META.cheap;
    const mobBadge = document.getElementById('mobTierBadge');
    mobBadge.textContent = meta.label;
    mobBadge.className = 'pill ' + meta.cls;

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
    const target = firstOpen && activePanel.querySelector('.ac-chk') !== firstOpen ? firstOpen.closest('.ac') : activePanel;
    if (target) target.scrollIntoView({{ behavior: 'auto', block: 'start' }});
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
      // Shared steps appear in more than one cumulative plan.
      document.querySelectorAll('.ac-chk').forEach(peer => {{
        if (peer.dataset.id !== id) return;
        peer.checked = ch.checked;
        peer.closest('.ac').classList.toggle('done', ch.checked);
      }});
      saveState();
      updateProgress();
    }});
  }});

  // Scroll-spy for Sidebar
  const navLinks = document.querySelectorAll('.sidebar .nav-a');
  const obs = new IntersectionObserver(entries => {{
    entries.forEach(en => {{
      if (en.isIntersecting && !document.body.classList.contains('focused')) {{
        const id = en.target.id;
        navLinks.forEach(a => a.classList.toggle('active', a.dataset.sec === id));
      }}
    }});
  }}, {{ rootMargin: '-20% 0px -65% 0px' }});
  document.querySelectorAll('main .sec').forEach(s => obs.observe(s));


  // Keep the visible plan names, checklist and saved progress in sync.
  const one = selector => document.querySelector(selector);
  const reader = document.createElement('div');
  reader.className = 'reader';
  reader.innerHTML = `
    <a href="../">← เลือกบิลด์อื่น</a>
    <h1></h1><small></small>
    <nav class="routes" aria-label="ทางลัด"></nav>
    <div class="next">
      <label for="plan">เลือกแผนที่กำลังทำ</label>
      <select id="plan"></select>
      <div aria-live="polite"><div class="status"><span></span><span></span></div>
      <strong></strong></div>
      <button type="button"></button><a class="plan-link" href="#s03">เทียบแผน</a>
    </div>`;
  one('main').prepend(reader);
  one('.reader h1').textContent = one('.sb-title').textContent;
  one('.reader small').textContent = one('.sb-sub').textContent;
  const oldTitle = one('#s01 h1');
  if (oldTitle) {{
    const heading = document.createElement('h2');
    heading.append(...oldTitle.childNodes);
    oldTitle.replaceWith(heading);
  }}
  const labels = ['ภาพรวม','เช็กตัวละคร','เทียบแผน','เช็กลิสต์','วิธีเล่น','สกิลและซัพพอร์ต','Passive Tree','อุปกรณ์','แก้ปัญหา','ข้อมูล PoB'];
  document.querySelectorAll('.nav-a').forEach(link => {{
    const n = link.dataset.sec.slice(1);
    if (labels[+n-1]) link.textContent = n + '  ' + labels[+n-1];
  }});
  for (const n of [4,5,6,7,8,9]) {{
    const id = '#s0' + n;
    if (!one(id)) continue;
    const link = document.createElement('a');
    link.href = id;
    link.textContent = labels[n-1];
    one('.routes').append(link);
  }}
  const plan = one('#plan');
  for (const [key, meta] of Object.entries(TIER_META)) {{
    const tabs = [...document.querySelectorAll('.t-tab[data-tier="'+key+'"]')];
    if (!one('.tier-panel[data-tier="'+key+'"]')) continue;
    if (tabs.length) meta.label = tabs[0].textContent.trim();
    tabs.forEach(tab => tab.textContent = meta.label);
    plan.add(new Option(meta.label,key));
  }}
  plan.onchange = () => selectTier(plan.value,false);
  one('.reader .next button').onclick = resumeNext;
  function refreshReader(panel, done, total) {{
    drawSteps(panel);
    plan.value = state.tier;
    document.querySelectorAll('.t-tab').forEach(tab =>
      tab.setAttribute('aria-pressed', String(tab.dataset.tier === state.tier)));
    const next = panel.querySelector('.ac-chk:not(:checked)');
    one('.status span').textContent = next ? 'ขั้นต่อไป' : total ? 'ทำครบแผนนี้แล้ว' : 'รายละเอียดแผน';
    one('.status span:last-child').textContent = 'เสร็จแล้ว ' + done + ' / ' + total;
    one('.reader strong').textContent = next ? next.getAttribute('aria-label') : '';
    one('.reader .next button').textContent = next ? 'ไปยังขั้นตอนนี้ ↓' : 'ทบทวนแผน ↓';
    one('#mobProg').textContent = done + ' / ' + total + ' ขั้น';
  }}
  document.querySelectorAll('.ac-chk').forEach(box => {{
    const title = box.closest('.ac').querySelector('h3')?.cloneNode(true);
    title?.querySelector('.ac-num')?.remove();
    box.setAttribute('aria-label',title?.textContent.trim() || 'ดูขั้นตอนที่ยังไม่ได้ทำ');
  }});
  document.querySelectorAll('main table').forEach(table => {{
    if (table.parentElement.matches('.table-wrap,.table-scroll')) return;
    const wrap = document.createElement('div');
    wrap.className = 'table-scroll';
    table.before(wrap);
    wrap.append(table);
  }});
  const drawer = one('#mobDrawer');
  const menu = one('.mob-toggle');
  menu.setAttribute('aria-controls',drawer.id);
  function closeMenu() {{
    drawer.classList.remove('open');
    menu.setAttribute('aria-expanded','false');
  }}
  closeMenu();
  menu.onclick = () => {{
    drawer.style.setProperty('--bar',one('.mob-bar').offsetHeight+'px');
    menu.setAttribute('aria-expanded',String(drawer.classList.toggle('open')));
  }};
  drawer.addEventListener('click',closeMenu);
  document.addEventListener('click',e => {{ if (!menu.contains(e.target)) closeMenu(); }});
  document.addEventListener('keydown',e => {{ if (e.key === 'Escape') closeMenu(); }});
  if (plan.options.length && ![...plan.options].some(o => o.value === state.tier)) state.tier = plan.value;

  // One section at a time. Keep the actual checklist nodes (and saved IDs).
  const all = (q, root=document) => Array.from(root.querySelectorAll(q));
  const titleIcon = all('#s01 img.ic20').find(img=>one('.sb-title').textContent.includes(img.alt)) || one('#s01 img.ic20') || one('#s06 img.ic20');
  const hero = document.createElement('div');
  hero.className = 'hero';
  const identity = document.createElement('div');
  identity.append(one('.reader h1'),one('.reader small'));
  if (titleIcon) {{
    const portrait = titleIcon.cloneNode();
    portrait.loading = 'eager';
    hero.append(portrait);
  }}
  hero.append(identity);
  one('.routes').before(hero);
  const strip = document.createElement('div');
  strip.className = 'steps';
  strip.setAttribute('aria-label','เลือกขั้นตอน');
  one('.next').after(strip);
  const switcher = document.createElement('button');
  switcher.className = 'view-switch';
  switcher.textContent = 'อ่านคู่มือเต็ม';
  one('.reader a').after(switcher);

  // Keep warnings ahead of all changes. Group removals and additions visually.
  for (const card of all('.ac')) {{
    const title = card.querySelector('h3');
    if (title?.textContent.includes('เปลี่ยน Support Gem ของ Ice Shot (ถอด Fork')) {{
      title.textContent = 'เปลี่ยนซัพพอร์ต Ice Shot ช่อง 5 และ 6';
      const warning = card.querySelector('.box-warn');
      if (warning?.textContent.includes('Elemental Focus')) {{
        const why = document.createElement('details');
        why.innerHTML = '<summary>ห้ามใส่ Elemental Focus เพราะ Ice Shot จะทำให้ศัตรูติด Chill หรือ Freeze ไม่ได้</summary>';
        why.append(...warning.childNodes);
        warning.append(why);
      }}
    }}
    const diff = card.querySelector('.ac-diff');
    if (!diff) continue;
    for (const warning of all(':scope > .box-warn',card)) diff.before(warning);
    for (const [kind,name] of [['rm','ถอดออก'],['add','ใส่เพิ่ม']]) {{
      const rows = all('.diff-'+kind,diff);
      if (!rows.length) continue;
      const group = document.createElement('div');
      group.className = 'swap swap-'+kind;
      const heading = document.createElement('div');
      heading.className = 'swap-label';
      heading.textContent = (kind==='rm' ? '−  ' : '+  ') + name;
      group.append(heading);
      for (const row of rows) {{
        row.querySelector(':scope > .c-bad:first-child,:scope > .c-good:first-child')?.remove();
        group.append(row);
      }}
      diff.append(group);
    }}
    const metrics = card.querySelector(':scope > .delta-grid');
    if (metrics) {{
      const fold = document.createElement('details');
      fold.className = 'numbers';
      const summary = document.createElement('summary');
      summary.textContent = 'ดูผลต่อ DPS · Mana · EHP · Stat';
      metrics.before(fold);
      fold.append(summary,metrics);
    }}
  }}
  for (const item of all('.eq-card')) {{
    const head = item.querySelector('.eq-head');
    if (!head) continue;
    const fold = document.createElement('details');
    fold.className = 'spec';
    const summary = document.createElement('summary');
    summary.textContent = 'ดูสเปก ผลต่าง และลิงก์ซื้อ';
    fold.append(summary);
    for (const child of [...item.children]) if (child !== head) fold.append(child);
    item.append(fold);
  }}
  for (const img of all('.diff-row img,.eq-head img,.hero img,.tree-diagram')) {{
    if (!img.alt) continue;
    img.tabIndex = 0;
    img.setAttribute('role','button');
    img.setAttribute('aria-label','ขยายรูป '+img.alt);
    img.onclick = () => openZoom(img.src,img.alt);
    img.onkeydown = event => {{
      if (['Enter',' '].includes(event.key)) {{ event.preventDefault(); img.click(); }}
    }};
  }}
  for (const intro of all('.tier-panel > .box-info,.tier-panel > .panel-head')) {{
    if (intro.querySelector('.ac,.box-warn,.c-warn,.t-tab') || /ห้าม|ระวัง|ก่อนทำ/.test(intro.textContent)) continue;
    const fold = document.createElement('details');
    fold.className = 'plan-summary';
    fold.innerHTML = '<summary>เป้าหมายและตัวเลขของแผน</summary>';
    intro.before(fold);
    fold.append(intro);
  }}
  let currentCard;
  const section = () => location.hash === '#full' ? 'full' :
    (document.getElementById(location.hash.slice(1))?.closest('.sec')?.id || 's04');
  function focusCard(card, scroll=false) {{
    if (!card) return;
    currentCard?.classList.remove('chosen');
    currentCard = card;
    card.classList.add('chosen');
    for (const [i,button] of [...strip.children].entries()) {{
      button.setAttribute('aria-current',String(all('.tier-panel.active .ac')[i] === card));
    }}
    if (scroll) strip.scrollIntoView({{block:'start'}});
  }}
  function drawSteps(panel) {{
    const cards = all('.ac',panel);
    strip.replaceChildren();
    cards.forEach((card,i) => {{
      const box = card.querySelector('.ac-chk');
      const button = document.createElement('button');
      button.textContent = (box.checked ? '✓ ' : '') + (i+1);
      button.className = box.checked ? 'checked' : '';
      const icon = card.querySelector('.diff-add img') || card.querySelector('.ac-where img');
      if (icon) {{
        const img = document.createElement('img');
        img.src = icon.src;
        img.alt = icon.alt;
        button.append(img);
      }}
      button.title = box.getAttribute('aria-label');
      button.setAttribute('aria-label','ขั้น '+(i+1)+' '+button.title);
      button.onclick = () => focusCard(card,true);
      strip.append(button);
      if (!card.querySelector('.step-controls')) {{
        const actions = document.createElement('div');
        actions.className = 'step-controls';
        const make = (name,click) => {{
          const b = document.createElement('button');
          b.textContent = name;
          b.onclick = click;
          actions.append(b);
        }};
        if (i) make('← ก่อนหน้า',()=>focusCard(cards[i-1],true));
        if (cards[i+1]) make('ถัดไป →',()=>focusCard(cards[i+1],true));
        make('ทำแล้ว ✓',()=>{{
          if (!box.checked) box.click();
          const pending = cards.find(c=>!c.querySelector('.ac-chk').checked);
          if (pending) focusCard(pending,true);
        }});
        card.append(actions);
      }}
      const doneButton = card.querySelector('.step-controls button:last-child');
      doneButton.disabled = box.checked;
      doneButton.textContent = box.checked ? 'เสร็จแล้ว ✓' : 'ทำแล้ว ✓';
    }});
    focusCard(cards.includes(currentCard) ? currentCard :
      cards.find(c=>!c.querySelector('.ac-chk').checked) || cards[0]);
  }}
  function showSection() {{
    const id = section();
    document.body.classList.toggle('focused',id !== 'full');
    document.body.classList.toggle('doing',id === 's04');
    switcher.textContent = id === 'full' ? 'กลับไปทีละขั้น' : 'อ่านคู่มือเต็ม';
    for (const sec of all('main .sec')) sec.hidden = id !== 'full' && sec.id !== id;
    for (const a of all('.routes a,.nav-a')) a.classList.toggle('active',a.hash === '#'+id);
    window.scrollTo({{top:0,behavior:'instant'}});
  }}
  switcher.onclick = () => location.hash = section() === 'full' ? 's04' : 'full';
  window.addEventListener('hashchange',showSection);
  document.addEventListener('click',event=>{{
    const a = event.target.closest('a[href^="#s"]');
    if (a && a.hash === location.hash) {{ event.preventDefault(); showSection(); }}
  }});
  for (const b of all('.btn-resume,.reader .next button')) b.onclick = () => {{
    const panel = one('.tier-panel.active');
    focusCard(panel?.querySelector('.ac-chk:not(:checked)')?.closest('.ac') || panel?.querySelector('.ac'));
    location.hash = 's04';
    showSection();
  }};
  showSection();
  selectTier(state.tier, false);
</script>
</body>
</html>'''

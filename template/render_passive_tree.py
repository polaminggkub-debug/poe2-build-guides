"""Render crisp, human-readable PoE2 Passive Tree diagrams from PoB2 TreeData/1_0/tree.json."""

import html
import json
import math
import pathlib
import subprocess
import tempfile
import xml.etree.ElementTree as ET

TREE_JSON = pathlib.Path(r"C:\Users\i9-14900K\AppData\Roaming\Path of Building Community (PoE2)\TreeData\1_0\tree.json")
CHROME_EXE = pathlib.Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def load_tree_data(tree_path=TREE_JSON):
    t = json.loads(pathlib.Path(tree_path).read_text(encoding="utf-8"))
    radii = t["constants"]["orbitRadii"]
    angles = t["constants"]["orbitAnglesByOrbit"]
    groups = t["groups"]
    nodes = t["nodes"]
    pos = {}
    for sid, n in nodes.items():
        if "group" not in n:
            continue
        g_idx = n["group"] - 1
        if g_idx < 0 or g_idx >= len(groups) or not groups[g_idx]:
            continue
        g = groups[g_idx]
        o = n.get("orbit", 0)
        oi = n.get("orbitIndex", 0)
        if o >= len(radii) or o >= len(angles) or oi >= len(angles[o]):
            continue
        r = radii[o]
        a = angles[o][oi]
        pos[int(sid)] = (g["x"] + r * math.sin(a), g["y"] - r * math.cos(a))
    return t, pos


def build_edges(nodes, pos):
    edges = set()
    for sid, n in nodes.items():
        u = int(sid)
        if u not in pos or n.get("ascendancyName"):
            continue
        for c in n.get("connections", []):
            v = int(c["id"])
            if v not in pos or nodes[str(v)].get("ascendancyName"):
                continue
            key = (min(u, v), max(u, v))
            edges.add((key[0], key[1], int(c.get("orbit", 0))))
    return list(edges)


def svg_to_png(svg_text, out_png, width, height):
    out_png = pathlib.Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tmp_html = pathlib.Path(tf.name)
        tf.write(
            f'<!DOCTYPE html><html><head><meta charset="utf-8">'
            f'<style>html,body{{margin:0;padding:0;background:#070a10;overflow:hidden;}}'
            f'svg{{display:block;width:{width}px;height:{height}px;}}</style>'
            f'</head><body>{svg_text}</body></html>'
        )
    try:
        cmd = [
            str(CHROME_EXE),
            "--headless",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--window-size={width},{height}",
            f"--screenshot={out_png}",
            tmp_html.as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        tmp_html.unlink(missing_ok=True)
    assert out_png.exists() and out_png.stat().st_size > 10000, f"Failed rendering {out_png}"
    return out_png


def render_tree_diagram(
    *,
    t,
    pos,
    edges,
    allocated_ids,
    remove_ids=None,
    add_ids=None,
    highlight_ids=None,
    landmarks=None,
    callouts=None,
    view_box=(2600, -4300, 11850, 1200),
    width=1280,
    height=780,
    title="",
    subtitle="",
    legend_items=None,
    out_png=None,
):
    """
    view_box: (x_min, y_min, x_max, y_max) in PoB2 tree coordinates.
    callouts: list of dicts {nid, label, sub, dx, dy, color, anchor}
    landmarks: list of dicts {nid, text, color, dx, dy}
    """
    nodes = t["nodes"]
    radii = t["constants"]["orbitRadii"]
    remove_set = set(remove_ids or [])
    add_set = set(add_ids or [])
    hl_set = set(highlight_ids or [])
    alloc_set = set(allocated_ids)

    x0, y0, x1, y1 = view_box
    pad_top, pad_bot, pad_lr = 84, 52, 24
    dw = width - 2 * pad_lr
    dh = height - pad_top - pad_bot
    scale = min(dw / (x1 - x0), dh / (y1 - y0))
    ox = pad_lr + (dw - (x1 - x0) * scale) / 2.0
    oy = pad_top + (dh - (y1 - y0) * scale) / 2.0

    def tx(x):
        return ox + (x - x0) * scale

    def ty(y):
        return oy + (y - y0) * scale

    def in_box(x, y, margin=500):
        return (x0 - margin) <= x <= (x1 + margin) and (y0 - margin) <= y <= (y1 + margin)

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<defs>',
        '<filter id="glow" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="3.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        '</defs>',
        f'<rect width="{width}" height="{height}" fill="#080c14"/>',
        f'<rect x="10" y="10" width="{width-20}" height="{height-20}" rx="12" fill="none" stroke="#1e293b" stroke-width="1.5"/>',
    ]

    # Subtle compass grid / watermark directions
    svg.append(f'<text x="26" y="{height-20}" fill="#475569" font-family="Segoe UI, Tahoma, sans-serif" font-size="13" font-weight="600">PoE2 Patch 1.0 · Conquerors of Wraeclast (อ้างอิงพิกัด Tree จริง)</text>')

    # Draw Edges in 4 layers: background, allocated, removed, added
    bg_paths, al_paths, rm_paths, ad_paths = [], [], [], []
    for u, v, orb in edges:
        ux, uy = pos[u]
        vx, vy = pos[v]
        if not (in_box(ux, uy) and in_box(vx, vy)):
            continue
        nu, nv = nodes[str(u)], nodes[str(v)]
        xA, yA, xB, yB = tx(ux), ty(uy), tx(vx), ty(vy)
        d = f"M{xA:.1f},{yA:.1f} L{xB:.1f},{yB:.1f}"
        if orb != 0 and nu.get("group") == nv.get("group") and abs(orb) < len(radii):
            r = radii[abs(orb)] * scale
            if r > 2:
                # Choose shorter sweep arc consistent with PoB orbit direction
                ang_u = math.atan2(ux - t["groups"][nu["group"] - 1]["x"], -(uy - t["groups"][nu["group"] - 1]["y"]))
                ang_v = math.atan2(vx - t["groups"][nv["group"] - 1]["x"], -(vy - t["groups"][nv["group"] - 1]["y"]))
                diff = (ang_v - ang_u) % (2 * math.pi)
                sweep = 1 if diff < math.pi else 0
                d = f"M{xA:.1f},{yA:.1f} A{r:.1f},{r:.1f} 0 0,{sweep} {xB:.1f},{yB:.1f}"

        is_rm = (u in remove_set and (v in alloc_set or v in remove_set)) or (v in remove_set and (u in alloc_set or u in remove_set))
        is_ad = (u in add_set and (v in alloc_set or v in add_set)) or (v in add_set and (u in alloc_set or u in add_set))
        is_al = (u in alloc_set and v in alloc_set) and not is_rm
        if is_rm:
            rm_paths.append(d)
        elif is_ad:
            ad_paths.append(d)
        elif is_al:
            al_paths.append(d)
        else:
            bg_paths.append(d)

    if bg_paths:
        svg.append(f'<path d="{" ".join(bg_paths)}" fill="none" stroke="#1f293d" stroke-width="{max(1.3, 18*scale):.1f}" stroke-linecap="round"/>')
    if al_paths:
        svg.append(f'<path d="{" ".join(al_paths)}" fill="none" stroke="#eab308" stroke-opacity="0.88" stroke-width="{max(2.6, 36*scale):.1f}" stroke-linecap="round"/>')
    if rm_paths:
        svg.append(f'<path d="{" ".join(rm_paths)}" fill="none" stroke="#f43f5e" stroke-width="{max(3.2, 42*scale):.1f}" stroke-dasharray="7 4" stroke-linecap="round"/>')
    if ad_paths:
        svg.append(f'<path d="{" ".join(ad_paths)}" fill="none" stroke="#22c55e" stroke-width="{max(3.6, 46*scale):.1f}" stroke-linecap="round"/>')

    # Draw Nodes
    for nid, (nx, ny) in pos.items():
        if not in_box(nx, ny, margin=250):
            continue
        n = nodes[str(nid)]
        if n.get("ascendancyName"):
            continue
        cx, cy = tx(nx), ty(ny)
        is_not = bool(n.get("isNotable"))
        is_key = bool(n.get("isKeystone"))
        is_jew = bool(n.get("isJewelSocket"))
        base_r = max(3.0, (70 if is_key else (56 if (is_not or is_jew) else 34)) * scale)
        base_r = min(base_r, 17.0 if is_key else (14.0 if (is_not or is_jew) else 8.5))

        if nid in remove_set:
            svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{base_r+5:.1f}" fill="#f43f5e" fill-opacity="0.22" stroke="#f43f5e" stroke-width="2.6" filter="url(#glow)"/>')
            svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{base_r:.1f}" fill="#2b0b13" stroke="#fb7185" stroke-width="2.2"/>')
            s = max(3.8, base_r * 0.55)
            svg.append(f'<path d="M{cx-s:.1f},{cy-s:.1f} L{cx+s:.1f},{cy+s:.1f} M{cx+s:.1f},{cy-s:.1f} L{cx-s:.1f},{cy+s:.1f}" stroke="#ffffff" stroke-width="2.2" stroke-linecap="round"/>')
        elif nid in add_set:
            svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{base_r+5.5:.1f}" fill="#22c55e" fill-opacity="0.24" stroke="#34d399" stroke-width="2.8" filter="url(#glow)"/>')
            svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{base_r:.1f}" fill="#052e16" stroke="#34d399" stroke-width="2.2"/>')
            s = max(3.8, base_r * 0.58)
            svg.append(f'<path d="M{cx-s:.1f},{cy:.1f} L{cx+s:.1f},{cy:.1f} M{cx:.1f},{cy-s:.1f} L{cx:.1f},{cy+s:.1f}" stroke="#ffffff" stroke-width="2.2" stroke-linecap="round"/>')
        elif nid in hl_set:
            svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{base_r+5:.1f}" fill="#f59e0b" fill-opacity="0.25" stroke="#fbbf24" stroke-width="2.6" filter="url(#glow)"/>')
            svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{base_r:.1f}" fill="#291d05" stroke="#fbbf24" stroke-width="2.2"/>')
        elif nid in alloc_set:
            fill = "#facc15" if (is_not or is_key or is_jew) else "#ca8a04"
            stroke = "#fef08a" if (is_not or is_key or is_jew) else "#fde047"
            if is_jew:
                d_r = base_r + 1.5
                svg.append(f'<polygon points="{cx:.1f},{cy-d_r:.1f} {cx+d_r:.1f},{cy:.1f} {cx:.1f},{cy+d_r:.1f} {cx-d_r:.1f},{cy:.1f}" fill="#38bdf8" stroke="#e0f2fe" stroke-width="2"/>')
            else:
                svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{base_r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>')
        else:
            if is_jew:
                d_r = base_r
                svg.append(f'<polygon points="{cx:.1f},{cy-d_r:.1f} {cx+d_r:.1f},{cy:.1f} {cx:.1f},{cy+d_r:.1f} {cx-d_r:.1f},{cy:.1f}" fill="#111827" stroke="#334155" stroke-width="1.2"/>')
            else:
                svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{base_r*0.85:.1f}" fill="#0f172a" stroke="#334155" stroke-width="1.1"/>')

    # Draw subtle landmarks (small tags attached to keystones/notables/monk start)
    for lm in (landmarks or []):
        nid = lm["nid"]
        if nid not in pos:
            continue
        cx, cy = tx(pos[nid][0]), ty(pos[nid][1])
        lx, ly = cx + lm.get("dx", 0), cy + lm.get("dy", -20)
        col = lm.get("color", "#94a3b8")
        txt = html.escape(lm["text"])
        tw = max(72, len(txt) * 7.2 + 16)
        svg.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{lx:.1f}" y2="{ly:.1f}" stroke="{col}" stroke-opacity="0.6" stroke-width="1.3"/>')
        svg.append(f'<rect x="{lx - tw/2:.1f}" y="{ly - 11:.1f}" width="{tw:.1f}" height="22" rx="6" fill="#0f172a" fill-opacity="0.92" stroke="{col}" stroke-opacity="0.65" stroke-width="1.2"/>')
        svg.append(f'<text x="{lx:.1f}" y="{ly + 4:.1f}" text-anchor="middle" fill="#e2e8f0" font-family="Segoe UI, Tahoma, sans-serif" font-size="12" font-weight="600">{txt}</text>')

    # Draw Callout Pills with bright pointer lines
    for co in (callouts or []):
        nid = co["nid"]
        if nid not in pos:
            continue
        cx, cy = tx(pos[nid][0]), ty(pos[nid][1])
        bx, by = cx + co["dx"], cy + co["dy"]
        col = co["color"]
        bg = co.get("bg", "#0b1220")
        lbl = html.escape(co["label"])
        sub = html.escape(co.get("sub", ""))
        pw = max(145, max(len(lbl) * 7.4, len(sub) * 6.5) + 24)
        ph = 44 if sub else 28
        svg.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{col}" stroke-width="2" stroke-opacity="0.9"/>')
        svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.2" fill="{col}"/>')
        svg.append(f'<rect x="{bx - pw/2:.1f}" y="{by - ph/2:.1f}" width="{pw:.1f}" height="{ph}" rx="8" fill="{bg}" stroke="{col}" stroke-width="2"/>')
        if sub:
            svg.append(f'<text x="{bx:.1f}" y="{by - 3:.1f}" text-anchor="middle" fill="#ffffff" font-family="Segoe UI, Tahoma, sans-serif" font-size="13.5" font-weight="700">{lbl}</text>')
            svg.append(f'<text x="{bx:.1f}" y="{by + 14:.1f}" text-anchor="middle" fill="{col}" font-family="Segoe UI, Tahoma, sans-serif" font-size="12" font-weight="600">{sub}</text>')
        else:
            svg.append(f'<text x="{bx:.1f}" y="{by + 5:.1f}" text-anchor="middle" fill="#ffffff" font-family="Segoe UI, Tahoma, sans-serif" font-size="13.5" font-weight="700">{lbl}</text>')

    # Header & Legend Banner
    svg.append(f'<rect x="10" y="10" width="{width-20}" height="68" rx="12" fill="#0f172a"/>')
    svg.append(f'<line x1="10" y1="78" x2="{width-10}" y2="78" stroke="#1e293b" stroke-width="1.5"/>')
    svg.append(f'<text x="26" y="37" fill="#f8fafc" font-family="Segoe UI, Tahoma, sans-serif" font-size="20" font-weight="700">{html.escape(title)}</text>')
    svg.append(f'<text x="26" y="61" fill="#94a3b8" font-family="Segoe UI, Tahoma, sans-serif" font-size="13.5">{html.escape(subtitle)}</text>')

    # Legend pills on right side of header
    lx = width - 24
    for lbl, col in reversed(legend_items or []):
        pw = len(lbl) * 7.2 + 28
        lx -= pw
        svg.append(f'<rect x="{lx:.1f}" y="22" width="{pw:.1f}" height="30" rx="8" fill="#080c14" stroke="{col}" stroke-width="1.6"/>')
        svg.append(f'<circle cx="{lx + 14:.1f}" cy="37" r="5" fill="{col}"/>')
        svg.append(f'<text x="{lx + 24:.1f}" y="42" fill="#f8fafc" font-family="Segoe UI, Tahoma, sans-serif" font-size="12.5" font-weight="700">{html.escape(lbl)}</text>')
        lx -= 8

    svg.append('</svg>')
    return svg_to_png("\n".join(svg), out_png, width, height)


def generate_arlimyyy_lv90_trees():
    t, pos = load_tree_data()
    edges = build_edges(t["nodes"], pos)
    xml_root = ET.parse(r"d:\poe2-datamine\Arlimyyy-analysis\Arlimyyy_lv90.xml").getroot()
    alloc = [int(x) for x in xml_root.find(".//Spec").attrib["nodes"].split(",") if x.strip()]
    out_dir = pathlib.Path(r"d:\poe2-datamine\Arlimyyy-analysis\screenshots_lv90")

    rm_5 = [2134, 1723, 47418, 52803, 38628]
    add_5 = [17088, 11604, 29408, 31888, 34300]

    # 1. Respec 5-Point Map (Action 03)
    p1 = render_tree_diagram(
        t=t, pos=pos, edges=edges, allocated_ids=alloc,
        remove_ids=rm_5, add_ids=add_5,
        highlight_ids=[26363, 45709, 53150, 42959],
        view_box=(2500, -4200, 11850, 1150),
        width=1280, height=780,
        title="Action 03: ย้าย 5 แต้มเข้า Conservative Casting",
        subtitle="ถอดจุดสีแดง 5 จุด (ปลายกิ่งแยกตัวได้) → เดินเข้าทางลัด 5 จุดสีเขียวตรงวง Conservative Casting",
        legend_items=[
            ("ถอด 5 แต้ม", "#f43f5e"),
            ("ใส่ 5 แต้ม", "#22c55e"),
            ("สะพานห้ามถอด", "#fbbf24"),
            ("ทางเดิม Lv.90", "#eab308"),
        ],
        landmarks=[
            {"nid": 62984, "text": "Mindful Awareness (จุดอ้างอิงซ้าย)", "color": "#94a3b8", "dx": -15, "dy": -42},
            {"nid": 34324, "text": "Spectral Ward", "color": "#94a3b8", "dx": 40, "dy": 42},
            {"nid": 25362, "text": "Chakra of Impact", "color": "#94a3b8", "dx": -95, "dy": -32},
            {"nid": 15986, "text": "Building Toxins (เก็บไว้)", "color": "#38bdf8", "dx": -20, "dy": 55},
        ],
        callouts=[
            {"nid": 34300, "label": "3-5. Conservative Casting Cluster", "sub": "ทางซ้ายบน: Mana Cost Efficiency x2 → Notable", "dx": -60, "dy": -78, "color": "#34d399"},
            {"nid": 17088, "label": "1-2. ทางผ่าน Attribute 2 จุด", "sub": "เชื่อมจากเส้นหลักขึ้นไปหา Conservative Casting", "dx": -15, "dy": 64, "color": "#34d399"},
            {"nid": 52803, "label": "1. Hale Traveller (จุดซ้ายติดสะพาน)", "sub": "อยู่ด้านซ้ายของ Life Flask Charges", "dx": -125, "dy": -56, "color": "#fb7185"},
            {"nid": 45709, "label": "ห้ามถอด! Life Flask & Weary Traveller", "sub": "สะพานเชื่อมโซนบนของทั้งต้นไม้", "dx": -115, "dy": 68, "color": "#fbbf24"},
            {"nid": 47418, "label": "2. Warding Potions (ขวาของวงนี้)", "sub": "ถัดจาก Altered Brain Chemistry ไปทางขวา 1 จุด", "dx": 45, "dy": -66, "color": "#fb7185"},
            {"nid": 53150, "label": "ห้ามถอด Honed Blade (−12.2% DPS)", "sub": "และ Low Tolerance ด้านล่าง (−17.2% DPS)", "dx": 75, "dy": 78, "color": "#fbbf24"},
            {"nid": 2134, "label": "3-4. Poison Duration + Toxic Tolerance", "sub": "ขอบบนสุดของวง Building Toxins (2 จุดบน)", "dx": -140, "dy": -74, "color": "#fb7185"},
            {"nid": 38628, "label": "5. Escalating Toxins", "sub": "ขอบล่างซ้ายในวง Building Toxins เดียวกัน", "dx": -150, "dy": 100, "color": "#fb7185"},
        ],
        out_png=out_dir / "tree_respec_5pt.png",
    )

    # 2. Attribute Travel Switch Map (Actions 08 & 13)
    p2 = render_tree_diagram(
        t=t, pos=pos, edges=edges, allocated_ids=alloc,
        add_ids=[29408, 31888, 34300],
        highlight_ids=[17088, 11604],
        view_box=(2650, -3700, 6450, -1350),
        width=1160, height=640,
        title="สลับ Attribute Travel Nodes 2 จุด (ทางขึ้น Conservative Casting)",
        subtitle="คลิกสลับทั้ง 2 จุดสีทองนี้เป็น Intelligence (+10 Int สำหรับ Phase 1 & 3) หรือ Dexterity (+10 Dex สำหรับ Phase 2)",
        legend_items=[
            ("2 จุดสลับ Int ↔ Dex", "#fbbf24"),
            ("Conservative Casting", "#22c55e"),
        ],
        landmarks=[
            {"nid": 62984, "text": "Mindful Awareness (จุดแยกด้านซ้าย)", "color": "#94a3b8", "dx": 85, "dy": 42},
        ],
        callouts=[
            {"nid": 17088, "label": "จุดสลับ #1 (บนเส้นหลักด้านขวา)", "sub": "Phase 1 & 3 → ตั้งเป็น Intelligence (+5 Int)", "dx": 140, "dy": -62, "color": "#fbbf24"},
            {"nid": 11604, "label": "จุดสลับ #2 (ทางแยกเข้า Mana Cluster)", "sub": "Phase 2 (มีแหวน +31 Int) → ตั้งเป็น Dexterity (+5 Dex)", "dx": 135, "dy": 76, "color": "#fbbf24"},
            {"nid": 34300, "label": "Conservative Casting", "sub": "เดินต่อเข้ามาอีก 3 แต้มหลังจุดสลับ #2", "dx": -120, "dy": -52, "color": "#34d399"},
        ],
        out_png=out_dir / "tree_attr_swap.png",
    )

    # 3. Full Lv.90 Overview + All 5 Jewel Sockets Map (Section 07)
    p3 = render_tree_diagram(
        t=t, pos=pos, edges=edges, allocated_ids=alloc,
        remove_ids=rm_5, add_ids=add_5,
        highlight_ids=[38296, 60735, 15438, 33989, 53779],
        view_box=(700, -6400, 12000, 5200),
        width=1280, height=840,
        title="07 Passive Tree: ภาพรวม Arlimyyy Level 90 (5 ช่อง Jewels & จุดย้ายแต้ม)",
        subtitle="Monk Start → ขอบบน Spectral Ward → ขอบขวา Poison Clusters → ด้านล่าง Wasting / Stacking Toxins",
        legend_items=[
            ("5 ช่อง Jewels", "#fbbf24"),
            ("ถอด 5 แต้ม", "#f43f5e"),
            ("ใส่ 5 แต้ม", "#22c55e"),
        ],
        landmarks=[
            {"nid": 44683, "text": "จุดเริ่ม Monk (ขวาบนของต้นไม้)", "color": "#38bdf8", "dx": 55, "dy": 42},
            {"nid": 34324, "text": "Spectral Ward (บนสุด · Evasion->ES)", "color": "#94a3b8", "dx": -80, "dy": 32},
            {"nid": 42959, "text": "Low Tolerance (−17.2% ถ้าถอด)", "color": "#f43f5e", "dx": 150, "dy": -6},
            {"nid": 51213, "text": "Wasting Cluster", "color": "#94a3b8", "dx": 115, "dy": 0},
        ],
        callouts=[
            {"nid": 34300, "label": "โซนใหม่: Conservative Casting (+5 แต้ม)", "sub": "รวม 2 จุดสลับ Int/Dex เหนือเส้นทาง Mindful Awareness", "dx": -50, "dy": -64, "color": "#34d399"},
            {"nid": 38296, "label": "Jewel: Prism of Belief (+2 PBA)", "sub": "เหนือกลุ่ม Altered Brain Chemistry / Weary Traveller", "dx": -145, "dy": -45, "color": "#fbbf24"},
            {"nid": 15438, "label": "Jewel: Rare Emerald #1", "sub": "ขอบบน-ขวา ติดกลุ่ม Kite Runner", "dx": 100, "dy": -45, "color": "#fbbf24"},
            {"nid": 53779, "label": "Jewel: Rare Emerald #3", "sub": "โซนขวา ติดกลุ่ม Chakra of Impact", "dx": -105, "dy": 58, "color": "#fbbf24"},
            {"nid": 33989, "label": "Jewel: Rare Emerald #2", "sub": "โซนกลาง-ล่าง ข้าง Stacking Toxins", "dx": 155, "dy": 22, "color": "#fbbf24"},
            {"nid": 60735, "label": "Jewel สำคัญ: Heart of the Well (2% Mana/Kill)", "sub": "ช่องล่างสุด ใกล้กลุ่ม Wasting (5 นาฬิกา)", "dx": -90, "dy": -48, "color": "#38bdf8"},
            {"nid": 2134, "label": "จุดที่ถอด 3–5 (กลุ่ม Building Toxins)", "sub": "Escalating + Poison Dur + Toxic Tol", "dx": -130, "dy": -52, "color": "#fb7185"},
        ],
        out_png=out_dir / "tree_overview_lv90.png",
    )

    print("Generated:", p1, p2, p3)


if __name__ == "__main__":
    generate_arlimyyy_lv90_trees()

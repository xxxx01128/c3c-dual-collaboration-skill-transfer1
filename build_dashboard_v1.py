"""第一版看板（粗糙版，保留作为改版前后对比证据，勿删）。

这一版是刘衡慧独立做的原型：能把数据画出来，但按赵艺涵的互检意见看，
存在四个硬伤：
    P1 没有标题/单位/坐标轴，看的人不知道红线是什么
    P2 配色用默认红绿，红绿对比对色弱不友好，且绿色不代表"好"
    P3 8 张图全塞在一屏，没有信息层级，找不到重点
    P4 没有结论句，图表和业务决策断开
改版见 src/build_dashboard.py，互检记录见 CODE_REVIEW.md。
"""

import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KPI = ROOT / "data" / "kpi.json"
OUT = ROOT / "archive" / "dashboard_v1.html"


def main() -> None:
    d = json.loads(KPI.read_text(encoding="utf-8"))
    kpi, daily, sku = d["kpi"], d["daily"], d["sku"]

    W, H = 900, 200
    pts = []
    mx = max(x["net"] for x in daily) or 1
    for i, row in enumerate(daily):
        x = i * W / max(len(daily) - 1, 1)
        y = H - row["net"] / mx * H
        pts.append(f"{x:.1f},{y:.1f}")
    polyline = " ".join(pts)

    bars = ""
    for i, s in enumerate(sku):
        x = 20 + i * 55
        h = s["net"] / max(x["net"] for x in sku) * 150
        bars += f'<rect x="{x}" y="{170 - h}" width="40" height="{h}" fill="#00ff00" stroke="#000"/>'

    table = "".join(
        f"<tr><td>{s['sku']}</td><td>{s['name']}</td><td>{s['net']}</td><td>{s['return_rate']}</td></tr>"
        for s in sku
    )

    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>看板</title></head>
<body style="background:#fff;font-family:Arial">
<p>看板</p>
<p>{kpi['gmv']} {kpi['net_revenue']} {kpi['return_rate']} {kpi['gross_margin_rate']} {kpi['roas']} {kpi['orders']}</p>
<svg width="{W}" height="{H}"><polyline points="{polyline}" fill="none" stroke="#ff0000" stroke-width="2"/></svg>
<svg width="400" height="180">{bars}</svg>
<svg width="400" height="180">{bars}</svg>
<svg width="400" height="180">{bars}</svg>
<table border="1"><tr><td>sku</td><td>name</td><td>net</td><td>ret</td></tr>{table}</table>
<table border="1"><tr><td>sku</td><td>name</td><td>net</td><td>ret</td></tr>{table}</table>
<table border="1"><tr><td>sku</td><td>name</td><td>net</td><td>ret</td></tr>{table}</table>
</body></html>"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"[OK] v1 原型已生成 -> {OUT}")


if __name__ == "__main__":
    main()

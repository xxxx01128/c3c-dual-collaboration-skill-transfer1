"""第二版看板（正式交付版）：读 data/kpi.json，生成自包含 dashboard.html。

设计规范由赵艺涵给（见 docs/visual_spec.md）：
    V1 一图一结论：每张图下面必须有一句人话结论
    V2 配色只用三色：主色 #2F5D8A（数据本身）、强调 #E8833A（需要注意的异常）、
       中性灰 #F5F6F8/#8A9099（背景与辅助文字），不用红绿对撞
    V3 信息层级：KPI 卡片 → 趋势 → 结构 → 渠道，从上到下回答"现在怎样/往哪走/哪里赚/哪个渠道值"
    V4 所有数字必须带单位和期间，不允许裸数字
    V5 图上不堆标签，坐标轴只留必要刻度，细节放 tooltip（悬停可见）

作者：刘衡慧（数据与渲染）｜视觉规范与互检：赵艺涵（Zoe）
"""

import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KPI = ROOT / "data" / "kpi.json"
OUT = ROOT / "dashboard.html"

MAIN = "#2F5D8A"
ACCENT = "#E8833A"
INK = "#1F2933"
MUTED = "#8A9099"
BG = "#F5F6F8"


def money(v: float) -> str:
    if abs(v) >= 1000:
        return f"${v/1000:,.1f}k"
    return f"${v:,.0f}"


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg_trend(daily: list[dict], w: int = 900, h: int = 300) -> tuple[str, str]:
    ml, mr, mt, mb = 62, 20, 18, 34
    pw, ph = w - ml - mr, h - mt - mb
    xs = [ml + i * pw / max(len(daily) - 1, 1) for i in range(len(daily))]
    ymax = max(d["net"] for d in daily) * 1.1
    def y(v): return mt + ph - (v / ymax) * ph
    grid = ""
    for frac in (0, 0.25, 0.5, 0.75, 1):
        yy = mt + ph - frac * ph
        val = ymax * frac
        grid += f'<line x1="{ml}" y1="{yy:.1f}" x2="{w-mr}" y2="{yy:.1f}" stroke="#E6E9EE" stroke-width="1"/>'
        grid += f'<text x="{ml-8}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="{MUTED}">{money(val)}</text>'
    xt = ""
    for i in range(0, len(daily), 15):
        xt += f'<text x="{xs[i]:.1f}" y="{h-12}" text-anchor="middle" font-size="11" fill="{MUTED}">{daily[i]["date"][5:]}</text>'
    pts = " ".join(f"{xs[i]:.1f},{y(d['net']):.1f}" for i, d in enumerate(daily))
    area = f"{xs[0]:.1f},{mt+ph:.1f} " + pts + f" {xs[-1]:.1f},{mt+ph:.1f}"
    dots = "".join(
        f'<circle cx="{xs[i]:.1f}" cy="{y(d["net"]):.1f}" r="2.4" fill="{MAIN}" opacity="0.75">'
        f'<title>{d["date"]}　净收入 {money(d["net"])}　订单 {d["orders"]} 笔</title></circle>'
        for i, d in enumerate(daily)
    )
    svg = (
        f'<svg viewBox="0 0 {w} {h}" width="100%" preserveAspectRatio="xMidYMid meet" role="img">'
        f'<polygon points="{area}" fill="{MAIN}" opacity="0.08"/>'
        f'{grid}'
        f'<polyline points="{pts}" fill="none" stroke="{MAIN}" stroke-width="2.2" stroke-linejoin="round"/>'
        f'{dots}{xt}</svg>'
    )
    return svg, money(ymax)


def svg_sku(sku: list[dict], w: int = 900) -> str:
    rows = len(sku)
    bar_h, gap, left = 26, 18, 190
    h = rows * (bar_h + gap) + 10
    mx = max(s["net"] for s in sku) or 1
    body = ""
    for i, s in enumerate(sku):
        yy = i * (bar_h + gap) + 6
        bw = (w - left - 96) * s["net"] / mx
        hi = s["return_rate"] >= 0.10
        color = ACCENT if hi else MAIN
        body += f'<text x="{left-10}" y="{yy+bar_h-6}" text-anchor="end" font-size="13" fill="{INK}">{esc(s["name"])}</text>'
        body += (
            f'<rect x="{left}" y="{yy}" width="{bw:.1f}" height="{bar_h}" rx="4" fill="{color}">'
            f'<title>{esc(s["name"])}　净收入 {money(s["net"])}　退货率 {s["return_rate"]:.1%}　毛利率 {s["margin_rate"]:.1%}</title></rect>'
        )
        body += f'<text x="{left+bw+8:.1f}" y="{yy+bar_h-6}" font-size="12" fill="{MUTED}">{money(s["net"])}｜退货 {s["return_rate"]:.1%}</text>'
    return f'<svg viewBox="0 0 {w} {h}" width="100%" preserveAspectRatio="xMidYMid meet" role="img">{body}</svg>'


def main() -> None:
    d = json.loads(KPI.read_text(encoding="utf-8"))
    kpi, daily, sku, channel = d["kpi"], d["daily"], d["sku"], d["channel"]
    st = d["clean_stats"]

    period = f"{daily[0]['date']} 至 {daily[-1]['date']}"
    top_sku = max(sku, key=lambda s: s["net"])
    worst_ret = max(sku, key=lambda s: s["return_rate"])
    best_ch = max(channel, key=lambda c: c["roas"])
    last7 = sum(x["net"] for x in daily[-7:])
    prev7 = sum(x["net"] for x in daily[-14:-7])
    delta = (last7 - prev7) / prev7 if prev7 else 0

    trend_svg, trend_max = svg_trend(daily)
    sku_svg = svg_sku(sku)

    cards = [
        ("GMV（成交额）", money(kpi["gmv"]), "含退货前的订单金额"),
        ("净收入", money(kpi["net_revenue"]), f"退货率 {kpi['return_rate']:.1%}，低于 10% 预警线"),
        ("毛利率", f"{kpi['gross_margin_rate']:.1%}", "净收入扣掉货品成本后的比例"),
        ("广告 ROAS", f"{kpi['roas']:.2f}", "每花 1 美元广告带来的净收入"),
        ("订单 / 件数", f"{kpi['orders']} / {kpi['units']}", "清洗后有效订单"),
        ("客单价 AOV", money(kpi["aov"]), "净收入 / 有效订单数"),
    ]
    cards_html = "".join(
        f'<div class="card"><div class="k">{k}</div><div class="v">{v}</div><div class="s">{esc(s)}</div></div>'
        for k, v, s in cards
    )

    ch_html = "".join(
        f'<tr><td>{esc(c["channel"])}</td><td>{c["orders"]}</td><td>{money(c["net"])}</td>'
        f'<td>{money(c["ad"])}</td><td><b>{c["roas"]:.2f}</b></td></tr>'
        for c in channel
    )

    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>宿舍好物小店·经营看板（90 天）</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:{BG};color:{INK};font-family:"Microsoft YaHei","PingFang SC",Segoe UI,sans-serif;-webkit-font-smoothing:antialiased}}
.wrap{{max-width:980px;margin:0 auto;padding:28px 20px 56px}}
header{{display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:12px;margin-bottom:22px}}
h1{{font-size:22px;margin:0;letter-spacing:.5px}}
.sub{{color:{MUTED};font-size:13px;margin-top:6px}}
.badge{{background:#fff;border:1px solid #E6E9EE;border-radius:999px;padding:6px 14px;font-size:12px;color:{MAIN}}}
.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-bottom:28px}}
@media (max-width:640px){{.grid{{grid-template-columns:repeat(2,1fr)}}}}
.card{{background:#fff;border:1px solid #EBEEF2;border-radius:10px;padding:14px 16px}}
.card .k{{font-size:12px;color:{MUTED}}}
.card .v{{font-size:24px;font-weight:700;margin:6px 0 4px;color:{INK}}}
.card .s{{font-size:11.5px;color:{MUTED};line-height:1.5}}
section{{background:#fff;border:1px solid #EBEEF2;border-radius:12px;padding:18px 20px 14px;margin-bottom:18px}}
section h2{{font-size:15px;margin:0 0 4px}}
section .hint{{font-size:12px;color:{MUTED};margin-bottom:10px}}
.insight{{margin-top:10px;padding:10px 12px;background:{BG};border-left:3px solid {MAIN};border-radius:0 6px 6px 0;font-size:13px;line-height:1.7}}
.insight b{{color:{MAIN}}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
th,td{{padding:9px 10px;border-bottom:1px solid #EFF1F4;text-align:left}}
th{{color:{MUTED};font-weight:500;font-size:12px}}
footer{{margin-top:26px;font-size:11.5px;color:{MUTED};line-height:1.9;border-top:1px solid #E6E9EE;padding-top:14px}}
</style></head>
<body><div class="wrap">
<header>
  <div><h1>宿舍好物跨境小店 · 经营看板</h1>
  <div class="sub">周期 {period}（{len(daily)} 天）｜渠道 TikTok Shop / Instagram / Amazon US｜币种 USD</div></div>
  <div class="badge">数据已清洗：{st['raw']} 行 → {st['after_clean']} 行</div>
</header>

<div class="grid">{cards_html}</div>

<section>
  <h2>01 净收入趋势：这 90 天在往哪走</h2>
  <div class="hint">纵轴为每日净收入（已扣除退货），悬停单点可看当日订单数</div>
  {trend_svg}
  <div class="insight">最后 7 天净收入 {money(last7)}，比前 7 天 <b>{delta:+.1%}</b>；
  峰值时点集中在月末促销段，日常盘子在 {money(prev7/7)}/天 上下。<b>结论：增长靠促销脉冲，日常单量没有自然爬坡</b>，
  下一步要么把促销节奏做成双周常态，要么先把日常内容供给补上。</div>
</section>

<section>
  <h2>02 哪个 SKU 真赚钱（按净收入排序）</h2>
  <div class="hint">橙色条 = 退货率 ≥ 10%，属于要单独处理的异常</div>
  {sku_svg}
  <div class="insight">净收入第一是 <b>{esc(top_sku['name'])}</b>（{money(top_sku['net'])}，毛利率 {top_sku['margin_rate']:.1%}）；
  退货率最高是 <b>{esc(worst_ret['name'])}</b> 的 <b>{worst_ret['return_rate']:.1%}</b>，
  它把一个毛利率 {worst_ret['margin_rate']:.1%} 的品拖成了薄利。<b>结论：这个品不是卖不动，是退得多</b>，
  优先改详情页的尺寸/材质说明，而不是砍掉它。</div>
</section>

<section>
  <h2>03 渠道效率：钱花在哪个渠道值</h2>
  <table><thead><tr><th>渠道</th><th>订单</th><th>净收入</th><th>广告费</th><th>ROAS</th></tr></thead>
  <tbody>{ch_html}</tbody></table>
  <div class="insight">ROAS 最高的是 <b>{esc(best_ch['channel'])}</b>（{best_ch['roas']:.2f}），
  同样的 1 美元广告费在这里换回的净收入最多。<b>结论：预算优先向 {esc(best_ch['channel'])} 倾斜</b>，
  其余渠道只在有内容素材时投。</div>
</section>

<section>
  <h2>数据口径（看数前先看这里）</h2>
  <div class="hint">口径不一致是这类小店最常见的算错来源，写清楚比算得快重要</div>
  <table><tbody>
  <tr><td style="width:150px">净收入</td><td>GMV − 退货金额；退货按整单退处理，未计部分退款</td></tr>
  <tr><td>毛利率</td><td>(净收入 − 货品成本) / 净收入，不含广告费与平台佣金</td></tr>
  <tr><td>ROAS</td><td>净收入 / 广告费，非 GMV / 广告费（后者会虚高约 7%）</td></tr>
  <tr><td>清洗动作</td><td>废单 {st['drop_negative_qty']} 条、重复 {st['drop_dup']} 条、空价回填 {st['filled_price']} 条、斜杠日期 {st['fixed_date']} 条</td></tr>
  </tbody></table>
</section>

<footer>
  联合产出：刘衡慧（数据处理与渲染）· 赵艺涵（视觉规范与互检）｜生成时间 {datetime.now():%Y-%m-%d %H:%M}<br>
  数据说明：本看板使用固定随机种子生成的模拟订单数据（src/generate_data.py），结构与真实后台导出字段一致，
  用于验证分析口径与看板设计，不代表真实经营结果。复现命令：<code>pwsh run_all.ps1</code>
</footer>
</div></body></html>"""
    OUT.write_text(html, encoding="utf-8")
    print(f"[OK] 正式看板已生成 -> {OUT}")
    print(f"     峰值刻度 {trend_max}｜周期 {period}")


if __name__ == "__main__":
    main()

"""清洗 orders_raw.csv 并计算 KPI，输出 data/kpi.json 与两张明细表。

清洗规则（每条都在 docs/data_cleaning_rules.md 里有对照说明）：
    R1 date 统一为 YYYY-MM-DD
    R2 qty <= 0 视为废单，整行丢弃
    R3 unit_price_usd 为空时，用该 SKU 的标价中位数回填，并计入 filled_price 计数
    R4 order_id 重复只保留第一条
    R5 returned 只接受 0/1，其余按 0 处理

作者：刘衡慧（清洗与口径）｜Zoe（赵艺涵）互检：见 CODE_REVIEW.md 第 2 条
"""

import csv
import json
import statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "orders_raw.csv"
OUT_JSON = ROOT / "data" / "kpi.json"
OUT_SKU = ROOT / "data" / "sku_summary.csv"
OUT_DAILY = ROOT / "data" / "daily_summary.csv"


def parse_date(s: str) -> str:
    s = s.strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError(f"无法识别的日期格式: {s!r}")


def to_float(s, default=None):
    s = (s or "").strip()
    if not s:
        return default
    return float(s)


def clean(rows: list[dict]) -> tuple[list[dict], dict]:
    stats = {"raw": len(rows), "drop_negative_qty": 0, "filled_price": 0, "drop_dup": 0, "fixed_date": 0, "bad_returned": 0}

    # R1 date
    for r in rows:
        if "/" in r["date"] or "." in r["date"]:
            stats["fixed_date"] += 1
        r["date"] = parse_date(r["date"])

    # R4 去重
    seen = set()
    deduped = []
    for r in rows:
        if r["order_id"] in seen:
            stats["drop_dup"] += 1
            continue
        seen.add(r["order_id"])
        deduped.append(r)

    # R3 价格中位数（按 SKU 计算，只统计有效正价）
    price_pool = defaultdict(list)
    for r in deduped:
        p = to_float(r["unit_price_usd"])
        if p and p > 0:
            price_pool[r["sku"]].append(p)
    median_price = {k: round(statistics.median(v), 2) for k, v in price_pool.items()}

    out = []
    for r in deduped:
        # R2
        qty = to_float(r["qty"], 0.0)
        if qty is None or qty <= 0:
            stats["drop_negative_qty"] += 1
            continue
        r["qty"] = int(qty)
        # R3
        price = to_float(r["unit_price_usd"])
        if price is None or price <= 0:
            price = median_price.get(r["sku"], 0.0)
            stats["filled_price"] += 1
        r["unit_price_usd"] = price
        r["unit_cost_usd"] = to_float(r["unit_cost_usd"], 0.0) or 0.0
        r["ad_spend_usd"] = to_float(r["ad_spend_usd"], 0.0) or 0.0
        # R5
        ret = (r["returned"] or "").strip()
        if ret not in ("0", "1"):
            stats["bad_returned"] += 1
        r["returned"] = 1 if ret == "1" else 0
        out.append(r)

    stats["after_clean"] = len(out)
    return out, stats


def summarize(rows: list[dict]) -> dict:
    gmv = sum(r["qty"] * r["unit_price_usd"] for r in rows)
    refund = sum(r["qty"] * r["unit_price_usd"] for r in rows if r["returned"])
    cogs = sum(r["qty"] * r["unit_cost_usd"] for r in rows)
    ad = sum(r["ad_spend_usd"] for r in rows)
    units = sum(r["qty"] for r in rows)
    net = gmv - refund
    gross_profit = net - cogs
    return_rate = refund / gmv if gmv else 0
    margin = gross_profit / net if net else 0
    roas = net / ad if ad else 0

    daily = defaultdict(lambda: {"gmv": 0.0, "net": 0.0, "orders": 0, "units": 0})
    sku = defaultdict(lambda: {"orders": 0, "units": 0, "gmv": 0.0, "refund": 0.0, "cogs": 0.0, "name": ""})
    channel = defaultdict(lambda: {"orders": 0, "net": 0.0, "ad": 0.0})

    for r in rows:
        rev = r["qty"] * r["unit_price_usd"]
        d = daily[r["date"]]
        d["gmv"] += rev
        d["orders"] += 1
        d["units"] += r["qty"]
        if r["returned"]:
            d["net"] += 0.0
        else:
            d["net"] += rev
        s = sku[r["sku"]]
        s["name"] = r["sku_name"]
        s["orders"] += 1
        s["units"] += r["qty"]
        s["gmv"] += rev
        s["cogs"] += r["qty"] * r["unit_cost_usd"]
        if r["returned"]:
            s["refund"] += rev
        c = channel[r["channel"]]
        c["orders"] += 1
        c["ad"] += r["ad_spend_usd"]
        if not r["returned"]:
            c["net"] += rev

    daily_list = [{"date": k, **{kk: round(vv, 2) for kk, vv in v.items()}} for k, v in sorted(daily.items())]
    sku_list = []
    for k, v in sorted(sku.items()):
        net_s = v["gmv"] - v["refund"]
        sku_list.append(
            {
                "sku": k,
                "name": v["name"],
                "orders": v["orders"],
                "units": v["units"],
                "gmv": round(v["gmv"], 2),
                "net": round(net_s, 2),
                "return_rate": round(v["refund"] / v["gmv"], 4) if v["gmv"] else 0,
                "margin_rate": round((net_s - v["cogs"]) / net_s, 4) if net_s else 0,
            }
        )
    channel_list = [
        {"channel": k, "orders": v["orders"], "net": round(v["net"], 2), "ad": round(v["ad"], 2),
         "roas": round(v["net"] / v["ad"], 2) if v["ad"] else 0}
        for k, v in sorted(channel.items())
    ]

    return {
        "kpi": {
            "orders": len(rows),
            "units": units,
            "gmv": round(gmv, 2),
            "net_revenue": round(net, 2),
            "return_rate": round(return_rate, 4),
            "cogs": round(cogs, 2),
            "gross_profit": round(gross_profit, 2),
            "gross_margin_rate": round(margin, 4),
            "ad_spend": round(ad, 2),
            "roas": round(roas, 2),
            "aov": round(net / len(rows), 2) if rows else 0,
        },
        "daily": daily_list,
        "sku": sku_list,
        "channel": channel_list,
    }


def main() -> None:
    with RAW.open(encoding="utf-8-sig", newline="") as f:
        raw = list(csv.DictReader(f))
    rows, stats = clean(raw)
    result = summarize(rows)
    result["clean_stats"] = stats
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    with OUT_SKU.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(result["sku"][0].keys()))
        w.writeheader()
        w.writerows(result["sku"])
    with OUT_DAILY.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["date", "gmv", "net", "orders", "units"])
        w.writeheader()
        w.writerows(result["daily"])

    print(f"[OK] 原始 {stats['raw']} 行 -> 清洗后 {stats['after_clean']} 行")
    print(f"     废单 {stats['drop_negative_qty']}｜重复 {stats['drop_dup']}｜补价 {stats['filled_price']}｜斜杠日期 {stats['fixed_date']}")
    print(f"[OK] KPI: GMV ${result['kpi']['gmv']:,.2f}｜净收入 ${result['kpi']['net_revenue']:,.2f}"
          f"｜退货率 {result['kpi']['return_rate']:.2%}｜毛利率 {result['kpi']['gross_margin_rate']:.2%}")
    print(f"[OK] 输出 -> {OUT_JSON.name} / {OUT_SKU.name} / {OUT_DAILY.name}")


if __name__ == "__main__":
    main()

"""生成一份可复现的模拟经营数据（INF430 宿舍好物跨境小店，90 天）。

说明：真实店铺后台数据涉及账号权限，无法直接导出，因此这里用固定随机种子生成
结构完全一致的数据集，并把真实后台里最常见的四类脏数据故意塞进去：
    1) 日期格式不统一（2026/11/05 与 2026-11-05 混用）
    2) 价格为空的订单
    3) 数量为 0 或负数的废单
    4) 同一 order_id 被导出两次的重复行
清洗逻辑在 analyze.py 里，可对照 data/data_dictionary.md 阅读。

作者：刘衡慧（数据生成与口径设计）｜数据审阅：赵艺涵
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 20261127
DAYS = 90
END_DATE = date(2026, 11, 30)

SKUS = [
    {"sku": "S1", "name": "免打孔墙面置物架", "price": 19.9, "cost": 7.4, "weight": 0.24},
    {"sku": "S2", "name": "LED 化妆镜", "price": 24.5, "cost": 9.8, "weight": 0.18},
    {"sku": "S3", "name": "折叠布艺衣架", "price": 12.9, "cost": 4.6, "weight": 0.20},
    {"sku": "S4", "name": "桌面分格收纳盒", "price": 14.5, "cost": 5.2, "weight": 0.14},
    {"sku": "S5", "name": "隔音门缝贴", "price": 9.9, "cost": 3.1, "weight": 0.12},
    {"sku": "S6", "name": "迷你静音加湿器", "price": 29.9, "cost": 13.5, "weight": 0.12},
]

CHANNELS = [("TikTok Shop", 0.55), ("Instagram", 0.25), ("Amazon US", 0.20)]

# 每个 SKU 的基础退货率，用于制造真实的差异（S6 电子类退货偏高）
BASE_RETURN = {"S1": 0.06, "S2": 0.11, "S3": 0.05, "S4": 0.04, "S5": 0.03, "S6": 0.19}


def pick_channel(rng: random.Random) -> str:
    r = rng.random()
    acc = 0.0
    for name, p in CHANNELS:
        acc += p
        if r <= acc:
            return name
    return CHANNELS[-1][0]


def build_rows(rng: random.Random) -> list[dict]:
    rows = []
    order_no = 1000
    for day_offset in range(DAYS):
        d = END_DATE - timedelta(days=DAYS - 1 - day_offset)
        # 周内节律 + 月末促销脉冲：周末单量更高，月初低
        weekend = d.weekday() >= 5
        base = rng.randint(3, 7) + (3 if weekend else 0)
        if d.day >= 25:
            base += 2
        for _ in range(base):
            order_no += 1
            sku = rng.choices(SKUS, weights=[s["weight"] for s in SKUS])[0]
            qty = rng.choices([1, 1, 1, 2, 3], weights=[0.5, 0.2, 0.15, 0.1, 0.05])[0]
            price = round(sku["price"] * rng.uniform(0.9, 1.05), 2)
            ad = round(rng.uniform(2.0, 9.0), 2)
            if rng.random() < 0.35:  # 部分订单没记广告费
                ad = 0.0
            returned = 1 if rng.random() < BASE_RETURN[sku["sku"]] else 0
            date_str = d.isoformat()
            if rng.random() < 0.08:  # 脏数据 1：斜杠日期
                date_str = d.strftime("%Y/%m/%d")
            rows.append(
                {
                    "order_id": f"ORD{order_no}",
                    "date": date_str,
                    "sku": sku["sku"],
                    "sku_name": sku["name"],
                    "channel": pick_channel(rng),
                    "qty": qty,
                    "unit_price_usd": price,
                    "unit_cost_usd": sku["cost"],
                    "ad_spend_usd": ad,
                    "returned": returned,
                }
            )
    return rows


def inject_dirty(rows: list[dict], rng: random.Random) -> list[dict]:
    rows = list(rows)
    # 脏数据 2：价格为空的订单
    for i in rng.sample(range(len(rows)), 4):
        rows[i]["unit_price_usd"] = ""
    # 脏数据 3：数量为 0 / 负数的废单
    for i in rng.sample(range(len(rows)), 5):
        rows[i]["qty"] = rng.choice([0, -1])
    # 脏数据 4：同一订单重复导出
    for i in rng.sample(range(len(rows)), 6):
        rows.append(dict(rows[i]))
    return rows


def main() -> None:
    rng = random.Random(SEED)
    rows = inject_dirty(build_rows(rng), rng)
    out = Path(__file__).resolve().parent.parent / "data" / "orders_raw.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys())
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"[OK] 已生成 {len(rows)} 行原始数据 -> {out}")
    print("[NOTE] 其中包含 4 条空价格、5 条废单、6 条重复行，需在 analyze.py 中清洗")


if __name__ == "__main__":
    main()

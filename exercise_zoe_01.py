"""赵艺涵的第一份自己写的脚本（教学第 1 次后的独立练习，2026-11-27）。

要求（刘衡慧留的作业）：
    1) 读出 data/orders_raw.csv 一共多少行
    2) 按渠道统计订单数，从多到少打印
    3) 不能抄 analyze.py，只能查 csv 模块文档 + 问人

她卡住的地方写在 学习笔记_赵艺涵.md 第 3 节：一开始用 csv.reader 拿不到列名，
后来改成 DictReader 才会用 row["channel"]。
"""

import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "data" / "orders_raw.csv"

with CSV.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

print("总行数:", len(rows))

count = Counter()
for row in rows:
    count[row["channel"]] += 1

print("按渠道订单数:")
for channel, n in count.most_common():
    print(f"  {channel}: {n}")

"""单元测试：只测清洗规则和口径，不测颜色和排版。

运行：python -m unittest discover -s tests -v
赵艺涵提出（互检第 3 条）："你说数据是干净的，怎么证明？"——所以有了这个文件。
"""

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("analyze", ROOT / "src" / "analyze.py")
analyze = importlib.util.module_from_spec(spec)
sys.modules["analyze"] = analyze
spec.loader.exec_module(analyze)


def row(**kw):
    base = {
        "order_id": "ORD1",
        "date": "2026-11-01",
        "sku": "S1",
        "sku_name": "免打孔墙面置物架",
        "channel": "TikTok Shop",
        "qty": "1",
        "unit_price_usd": "19.9",
        "unit_cost_usd": "7.4",
        "ad_spend_usd": "3.0",
        "returned": "0",
    }
    base.update(kw)
    return base


class TestDateParsing(unittest.TestCase):
    def test_slash_and_dot_formats(self):
        self.assertEqual(analyze.parse_date("2026/11/05"), "2026-11-05")
        self.assertEqual(analyze.parse_date("2026.11.05"), "2026-11-05")
        self.assertEqual(analyze.parse_date("2026-11-05"), "2026-11-05")

    def test_bad_date_raises(self):
        with self.assertRaises(ValueError):
            analyze.parse_date("11月5日")


class TestClean(unittest.TestCase):
    def test_drop_non_positive_qty(self):
        rows, stats = analyze.clean([row(order_id="A"), row(order_id="B", qty="0"), row(order_id="C", qty="-2")])
        self.assertEqual(len(rows), 1)
        self.assertEqual(stats["drop_negative_qty"], 2)

    def test_drop_duplicate_order_id(self):
        rows, stats = analyze.clean([row(order_id="A"), row(order_id="A")])
        self.assertEqual(len(rows), 1)
        self.assertEqual(stats["drop_dup"], 1)

    def test_fill_empty_price_with_sku_median(self):
        data = [row(order_id="A", unit_price_usd="18"), row(order_id="B", unit_price_usd="22"),
                row(order_id="C", unit_price_usd="")]
        rows, stats = analyze.clean(data)
        self.assertEqual(stats["filled_price"], 1)
        price_c = [r for r in rows if r["order_id"] == "C"][0]["unit_price_usd"]
        self.assertEqual(price_c, 20.0)  # (18+22)/2

    def test_returned_only_accepts_0_1(self):
        rows, stats = analyze.clean([row(order_id="A", returned="yes"), row(order_id="B", returned="1")])
        self.assertEqual([r["returned"] for r in rows], [0, 1])
        self.assertEqual(stats["bad_returned"], 1)


class TestKPI(unittest.TestCase):
    def test_net_revenue_and_return_rate(self):
        data = [row(order_id="A", qty="2", unit_price_usd="20", returned="0"),
                row(order_id="B", qty="1", unit_price_usd="20", returned="1")]
        rows, _ = analyze.clean(data)
        res = analyze.summarize(rows)
        k = res["kpi"]
        self.assertEqual(k["gmv"], 60.0)
        self.assertEqual(k["net_revenue"], 40.0)
        self.assertEqual(k["return_rate"], round(20 / 60, 4))

    def test_roas_uses_net_revenue_not_gmv(self):
        data = [row(order_id="A", qty="1", unit_price_usd="30", unit_cost_usd="10", ad_spend_usd="10", returned="1")]
        rows, _ = analyze.clean(data)
        res = analyze.summarize(rows)
        self.assertEqual(res["kpi"]["roas"], 0.0)  # 净收入 0 / 广告 10

    def test_channel_rows_summed(self):
        data = [row(order_id="A", channel="Instagram"), row(order_id="B", channel="Instagram")]
        rows, _ = analyze.clean(data)
        res = analyze.summarize(rows)
        self.assertEqual(res["channel"][0]["orders"], 2)


if __name__ == "__main__":
    unittest.main()

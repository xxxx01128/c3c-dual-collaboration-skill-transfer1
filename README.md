# 宿舍好物跨境小店 · 经营数据看板（dorm-shop-analytics）

> C3C 双人协作挑战的联合产出。**周更 90 天的店铺数据 → 一条命令跑出可交付的 HTML 看板**，零第三方依赖。
>
> 作者：刘衡慧（数据处理与实现）· 赵艺涵（视觉规范与互检）

---

## 这是什么

INF430 的宿舍好物小店项目里，每周末都要回答三个问题：这周赚了多少、哪个 SKU 在偷偷拖后腿、广告费花在哪个渠道最值。
手工在 Excel 里拉透视表要 40 分钟，而且每次口径都不一样（上周算 ROAS 用的是 GMV，这周用的是净收入，结论直接反了）。

这个工具把这三步固化成一条流水线：

```
原始订单 CSV → 清洗（5 条规则）→ KPI + 明细表 → 自包含 HTML 看板
```

产出物只有一个 `dashboard.html`，双击就能看，可以直接发给队友或贴进周报，不需要装任何东西。

## 快速开始

**环境要求：** Python 3.9+（不需要 pandas / numpy / 任何 pip 包）。

```powershell
# 在项目根目录执行
pwsh run_all.ps1
```

跑完四步：生成数据 → 清洗汇总 → 出看板 → 跑 9 个单元测试。看到最后一行 `完成。直接用浏览器打开…` 就成了。

分步执行（想单独调某一步时用）：

| 命令 | 作用 | 产物 |
|---|---|---|
| `python src/generate_data.py` | 生成 90 天模拟订单（固定种子，可复现） | `data/orders_raw.csv` |
| `python src/analyze.py` | 清洗 + 算 KPI | `data/kpi.json`、`data/sku_summary.csv`、`data/daily_summary.csv` |
| `python src/build_dashboard.py` | 渲染看板 | `dashboard.html` |
| `python -m unittest discover -s tests -v` | 验证清洗与口径 | 终端输出 9 个 ok |

**换成真实数据：** 把后台导出的订单表按 `docs/data_cleaning_rules.md` 里的字段名改名成 `data/orders_raw.csv`，重跑第 2、3 步即可，代码不用改。

## 目录

```
dorm-shop-analytics/
├─ run_all.ps1                 一键跑通
├─ dashboard.html              正式看板（打开这个）
├─ src/
│  ├─ generate_data.py         模拟数据生成（含 4 类脏数据）
│  ├─ analyze.py               清洗 + KPI + 三张明细表
│  ├─ build_dashboard.py       正式看板渲染
│  └─ build_dashboard_v1.py    第一版粗糙原型（保留作改版对比，勿删）
├─ tests/test_analyze.py       9 个单元测试（清洗规则 + 口径）
├─ data/                       原始数据与计算结果
├─ docs/
│  ├─ data_cleaning_rules.md   5 条清洗规则与字段字典
│  ├─ visual_spec.md           视觉规范（赵艺涵给的设计约定）
│  ├─ run_log.txt              最近一次全流程运行日志
│  └─ 教学材料_*.md            互教时用的两份讲义
├─ screenshots/                看板截图（v2 正式版）
├─ archive/                    第一版看板与其截图（改版证据）
├─ CODE_REVIEW.md              互检记录（谁提了什么、怎么改的）
├─ CHANGELOG.md                版本与迭代记录
└─ README.md                   本文件
```

## 看板包含什么

1. **6 张 KPI 卡**：GMV、净收入、毛利率、广告 ROAS、订单/件数、客单价。
2. **净收入趋势（90 天）**：带坐标轴的折线，悬停单点看当日净收入与订单数。
3. **SKU 净收入排序**：退货率 ≥ 10% 的 SKU 用橙色标出，一眼看到异常品。
4. **渠道效率表**：三渠道的订单、净收入、广告费、ROAS。
5. **数据口径说明**：净收入、毛利率、ROAS 的算法写死在看板上——口径不写清楚，看数的人一定会算错。

## 数据口径（摘要）

| 指标 | 定义 |
|---|---|
| GMV | Σ(数量 × 单价)，含退货 |
| 净收入 | GMV − 退货金额（整单退） |
| 毛利率 | (净收入 − 货品成本) / 净收入，不含广告与平台佣金 |
| ROAS | 净收入 / 广告费（**不是** GMV / 广告费，后者会虚高约 7%） |

完整字段与清洗规则见 `docs/data_cleaning_rules.md`。

## 两人分工（谁做了什么）

| 模块 | 刘衡慧 | 赵艺涵 |
|---|---|---|
| 数据生成与脏数据设计 | ✅ 主写 | 提出"要放重复行和空价，否则清洗讲不清楚" |
| `analyze.py` 清洗与 KPI | ✅ 主写 | 互检发现 4 处口径/实现问题（见 CODE_REVIEW） |
| `build_dashboard_v1.py` 原型 | ✅ 主写 | ❌ 未参与（这就是要被改的版本） |
| `visual_spec.md` 视觉规范 | ❌ 未参与 | ✅ 主写（配色、信息层级、一图一结论） |
| `build_dashboard.py` 正式版 | ✅ 按规范实现 | 互检 + 定稿评分 |
| `tests/` 单元测试 | ✅ 主写 | 提出"怎么证明数据干净"的需求，推动了测试 |
| README / 文档 | ✅ | 校对 |

## 免责声明

`data/` 里是固定随机种子生成的**模拟数据**，字段结构对齐真实后台导出，但数值不代表真实经营结果。用于验证分析口径与看板设计，不用于对外报数。

# 教学讲义 A · Python 第一课：从"看得懂"到"跑得动"

> 讲授：刘衡慧｜学员：赵艺涵｜第 1 次教学会话（2026-11-26，晚 19:30–21:10，宿舍自习室 + 微信语音）
> 目标：90 分钟后，她能自己写一个 15 行的脚本，把订单表按渠道数一遍。

## 0 开课前先说清的三个事实

1. 你不需要"学完 Python"才能用，今天的全部内容只有 **6 个知识点**，够你跑数据。
2. 报错不是失败，是**程序在告诉你哪一行不对**。我们要练的是读报错。
3. 你的电脑上已有 Python，不用装环境——这点很关键，装环境是新手最大劝退点。

## 1 环境：先让它开口

```powershell
python --version          # 出来 Python 3.x 就算成功
```

三个概念，用生活比喻：

| 概念 | 比喻 | 今天的用法 |
|---|---|---|
| 脚本 `.py` | 一张写好的菜谱 | `exercise_zoe_01.py` |
| 终端 | 喊厨师做菜的地方 | PowerShell |
| 报错 | 厨师说"第 5 步的盐没有" | 从最后一行往上读 |

## 2 六个知识点（只讲这些）

### 2.1 变量 = 起了名字的盒子

```python
rows = []          # 空盒子，准备装数据
```

### 2.2 `import` = 借工具箱

```python
import csv                       # 读表格的工具
from collections import Counter  # 数数的工具，免费的
```

### 2.3 文件路径：`Path` 比字符串靠谱

```python
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent   # 这个脚本所在文件夹往上两级
CSV = ROOT / "data" / "orders_raw.csv"          # 用 / 拼路径，Windows 也认
```

> 卡点预警：直接写 `"data/orders_raw.csv"` 能不能跑，取决于你从哪个目录启动 Python。`Path(__file__)` 永远以脚本自身位置为准，跟她讲清这一句就少一半"在我电脑上好好的"。

### 2.4 `open` + `encoding="utf-8-sig"`

```python
with CSV.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
```

三件事必须解释：

- `with`：离开这个缩进块自动关文件，不用记得 close。
- `utf-8-sig`：Excel 导出的 CSV 带 BOM，不加 `-sig` 第一列列名会变成 `\ufefforder_id`，取不到值——**这是她等会儿要踩的坑**。
- `DictReader`：把第一行当列名，后面每行变成字典，所以能写 `row["channel"]`。

### 2.5 字典与循环

```python
for row in rows:
    print(row["order_id"], row["channel"])
```

### 2.6 计数器 Counter（代替手写 if-else 累加）

```python
count = Counter()
for row in rows:
    count[row["channel"]] += 1
print(count.most_common())
```

## 3 课堂练习（现场做，不带走）

任务：读出 `data/orders_raw.csv` 的总行数，并按渠道从多到少打印订单数。

她现场写出来的版本见 `archive/exercise_zoe_01.py`，运行结果见 `archive/exercise_zoe_01_output.txt`：

```
总行数: 557
按渠道订单数:
  TikTok Shop: 299
  Instagram: 131
  Amazon US: 127
```

## 4 她卡住的三处（课后要复习的）

1. **`csv.reader` 拿不到列名**：一开始写 `csv.reader(f)`，`row["channel"]` 直接 TypeError，因为拿到的是列表不是字典。改用 `DictReader` 才通。
2. **列名带隐藏字符**：去掉 BOM 之前，`row["channel"]` 报 KeyError，打印 `row.keys()` 才发现第一个键前面有个看不见的字符。
3. **缩进**：`with` 里的代码少缩进两个空格，报 `Indented block expected`。

## 5 课后作业

把脚本里的渠道名改成从命令行传参（`python exercise_zoe_01.py Instagram`），只统计指定渠道。做不出来可以只写思路——下次课我们先讲这一题。

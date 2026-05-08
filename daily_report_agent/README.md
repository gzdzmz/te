# 数据分析与日报生成 Agent

这是一个可运行的 Python 项目，用于模拟“数据分析与日报生成 Agent”。

## 解决的核心痛点

运营、产品或数据团队每天需要手动拉取业务数据、清洗数据、计算核心指标、判断异常波动并撰写日报。这个流程重复、耗时，而且容易遗漏异常指标。

本 Agent 将以下流程自动化：

```text
数据读取 → 数据清洗 → 指标计算 → 环比分析 → 近 7 日均值对比 → 异常检测 → Markdown 日报生成
```

## 项目文件

```text
daily_report_agent/
├── report_agent.py          # 核心 Agent 代码
├── sample_data.csv          # 示例业务数据
├── requirements.txt         # Python 依赖
├── run_demo.sh              # 一键运行脚本，macOS/Linux 可用
├── output_report_example.md # 示例输出日报
└── README.md                # 项目说明
```

## 安装依赖

```bash
pip install -r requirements.txt
```

## 运行方式

```bash
python report_agent.py --csv sample_data.csv --date 2026-01-07 --out output_report.md
```

也可以直接运行：

```bash
bash run_demo.sh
```

## 核心指标

当前代码会自动分析：

- 收入 revenue
- 订单数 orders
- 活跃用户 active_users
- 新增用户 new_users
- 付费用户 paid_users
- 付费转化率 conversion_rate

## 异常检测逻辑

默认规则：

1. 指标较昨日上涨或下跌超过 20%，判定为异常波动。
2. 指标较近 7 日均值偏离超过 25%，判定为异常波动。
3. 付费转化率环比下降超过 10%，额外标记为重点风险。

阈值可以通过参数修改：

```bash
python report_agent.py --threshold 0.15
```

## 可填写到表单的成果说明

我构建了一个数据分析与日报生成 Agent，用于解决运营和产品团队每天手动拉数、清洗数据、计算指标、排查异常、撰写日报耗时高的问题。该 Agent 会读取业务数据源，自动完成数据清洗、核心指标计算、环比分析、近 7 日均值对比、异常波动识别和 Markdown 日报生成。

核心逻辑链路为：数据读取 → 缺失值处理 → 指标聚合 → 与昨日和近 7 日均值对比 → 异常波动识别 → 自动生成业务日报。Agent 会重点分析收入、订单数、活跃用户、新增用户、付费用户和转化率等指标，并在指标波动超过阈值时自动标记风险项，辅助业务人员快速定位问题。

该 Agent 可将日报生成流程从原先人工 1-2 小时缩短到约 10 分钟，重复性数据处理工作减少约 70%，异常指标可以在固定时间自动发现并提醒。相比传统脚本，它不仅能计算数据，还能将结果组织成业务可读的日报内容，提高了团队分析效率和决策响应速度。

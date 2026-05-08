import argparse
from dataclasses import dataclass
from typing import List

import numpy as np
import pandas as pd


@dataclass
class MetricResult:
    name: str
    today_value: float
    yesterday_value: float
    day_over_day_rate: float
    seven_day_avg: float
    anomaly: bool
    anomaly_reason: str


class DailyReportAgent:
    """
    数据分析与日报生成 Agent

    核心链路：
    1. 读取 CSV 业务数据
    2. 清洗缺失值和异常格式
    3. 自动计算核心指标
    4. 计算环比和近 7 日均值
    5. 识别异常波动
    6. 生成 Markdown 日报
    """

    def __init__(self, csv_path: str, report_date: str, anomaly_threshold: float = 0.2):
        self.csv_path = csv_path
        self.report_date = pd.to_datetime(report_date)
        self.anomaly_threshold = anomaly_threshold
        self.df = None

        self.metric_names = [
            "revenue",
            "orders",
            "active_users",
            "new_users",
            "paid_users",
        ]

    def load_data(self) -> pd.DataFrame:
        df = pd.read_csv(self.csv_path)
        df["date"] = pd.to_datetime(df["date"])

        df = df.sort_values("date")
        df = df.drop_duplicates(subset=["date"])

        for col in self.metric_names:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df[col] = df[col].fillna(0)

        df["conversion_rate"] = np.where(
            df["active_users"] > 0,
            df["paid_users"] / df["active_users"],
            0,
        )

        self.df = df
        return df

    def calculate_metrics(self) -> List[MetricResult]:
        if self.df is None:
            self.load_data()

        df = self.df
        today_rows = df[df["date"] == self.report_date]

        if today_rows.empty:
            raise ValueError(f"没有找到 {self.report_date.date()} 的数据，请检查 sample_data.csv")

        today = today_rows.iloc[0]

        yesterday_date = self.report_date - pd.Timedelta(days=1)
        yesterday_rows = df[df["date"] == yesterday_date]
        yesterday = yesterday_rows.iloc[0] if not yesterday_rows.empty else None

        history = df[df["date"] < self.report_date].tail(7)
        metrics = self.metric_names + ["conversion_rate"]

        results = []

        for metric in metrics:
            today_value = float(today[metric])
            yesterday_value = float(yesterday[metric]) if yesterday is not None else 0.0

            if yesterday_value == 0:
                day_over_day_rate = 0.0
            else:
                day_over_day_rate = (today_value - yesterday_value) / yesterday_value

            seven_day_avg = float(history[metric].mean()) if not history.empty else today_value

            anomaly, reason = self.detect_anomaly(
                metric_name=metric,
                today_value=today_value,
                seven_day_avg=seven_day_avg,
                day_over_day_rate=day_over_day_rate,
            )

            results.append(
                MetricResult(
                    name=metric,
                    today_value=today_value,
                    yesterday_value=yesterday_value,
                    day_over_day_rate=day_over_day_rate,
                    seven_day_avg=seven_day_avg,
                    anomaly=anomaly,
                    anomaly_reason=reason,
                )
            )

        return results

    def detect_anomaly(
        self,
        metric_name: str,
        today_value: float,
        seven_day_avg: float,
        day_over_day_rate: float,
    ) -> tuple[bool, str]:
        reasons = []

        if abs(day_over_day_rate) >= self.anomaly_threshold:
            direction = "上涨" if day_over_day_rate > 0 else "下跌"
            reasons.append(f"较昨日{direction}{abs(day_over_day_rate):.1%}")

        if seven_day_avg > 0:
            avg_gap = (today_value - seven_day_avg) / seven_day_avg
            if abs(avg_gap) >= 0.25:
                direction = "高于" if avg_gap > 0 else "低于"
                reasons.append(f"{direction}近 7 日均值 {abs(avg_gap):.1%}")

        if metric_name == "conversion_rate" and day_over_day_rate <= -0.1:
            reasons.append("转化率明显下降，建议检查流量质量、支付链路或活动页面")

        return len(reasons) > 0, "；".join(reasons)

    def generate_report(self) -> str:
        results = self.calculate_metrics()

        lines = []
        lines.append(f"# 业务数据日报 - {self.report_date.date()}")
        lines.append("")
        lines.append("## 一、核心指标概览")
        lines.append("")
        lines.append("| 指标 | 今日值 | 昨日值 | 环比 | 近 7 日均值 | 状态 |")
        lines.append("|---|---:|---:|---:|---:|---|")

        for item in results:
            status = "异常" if item.anomaly else "正常"
            lines.append(
                f"| {self.format_metric_name(item.name)} "
                f"| {self.format_value(item.name, item.today_value)} "
                f"| {self.format_value(item.name, item.yesterday_value)} "
                f"| {item.day_over_day_rate:.1%} "
                f"| {self.format_value(item.name, item.seven_day_avg)} "
                f"| {status} |"
            )

        lines.append("")
        lines.append("## 二、异常指标分析")
        lines.append("")

        anomalies = [item for item in results if item.anomaly]

        if not anomalies:
            lines.append("今日核心指标整体稳定，未发现明显异常波动。")
        else:
            for item in anomalies:
                lines.append(
                    f"- **{self.format_metric_name(item.name)}**："
                    f"{self.format_value(item.name, item.today_value)}，"
                    f"{item.anomaly_reason}。"
                )

        lines.append("")
        lines.append("## 三、Agent 自动结论")
        lines.append("")
        lines.append(self.generate_summary(results))

        lines.append("")
        lines.append("## 四、建议动作")
        lines.append("")
        lines.extend(self.generate_suggestions(results))

        lines.append("")
        lines.append("## 五、实现说明")
        lines.append("")
        lines.append(
            "本 Agent 将数据读取、清洗、指标计算、异常识别和日报撰写串联为自动化流程。"
            "它不是单纯生成文字，而是基于真实指标变化自动生成业务可读结论。"
        )

        return "\n".join(lines)

    def generate_summary(self, results: List[MetricResult]) -> str:
        revenue = self.find_metric(results, "revenue")
        orders = self.find_metric(results, "orders")
        conversion_rate = self.find_metric(results, "conversion_rate")

        summary = []

        if revenue.day_over_day_rate > 0:
            summary.append(f"今日收入环比提升 {revenue.day_over_day_rate:.1%}")
        elif revenue.day_over_day_rate < 0:
            summary.append(f"今日收入环比下降 {abs(revenue.day_over_day_rate):.1%}")
        else:
            summary.append("今日收入与昨日基本持平")

        if orders.day_over_day_rate > 0:
            summary.append(f"订单量环比增长 {orders.day_over_day_rate:.1%}")
        elif orders.day_over_day_rate < 0:
            summary.append(f"订单量环比减少 {abs(orders.day_over_day_rate):.1%}")
        else:
            summary.append("订单量与昨日基本持平")

        if conversion_rate.anomaly:
            summary.append("付费转化率出现明显波动，需要重点关注用户转化链路")

        return "；".join(summary) + "。"

    def generate_suggestions(self, results: List[MetricResult]) -> List[str]:
        suggestions = []
        metric_map = {item.name: item for item in results}

        if metric_map["revenue"].day_over_day_rate < -0.2:
            suggestions.append("- 收入下降明显，建议检查重点渠道流量、活动投放效果和支付成功率。")

        if metric_map["orders"].day_over_day_rate < -0.2:
            suggestions.append("- 订单数下降明显，建议排查下单链路、优惠活动状态和库存情况。")

        if metric_map["active_users"].day_over_day_rate < -0.2:
            suggestions.append("- 活跃用户下降明显，建议检查推送触达、登录异常和主要入口流量变化。")

        if metric_map["conversion_rate"].day_over_day_rate < -0.1:
            suggestions.append("- 转化率下降，建议分析落地页、价格策略、支付链路和用户分层表现。")

        if not suggestions:
            suggestions.append("- 今日暂无明显风险，建议持续观察核心指标趋势。")
            suggestions.append("- 对上涨明显的指标，可以结合活动、渠道和版本发布时间继续做归因分析。")

        return suggestions

    @staticmethod
    def find_metric(results: List[MetricResult], name: str) -> MetricResult:
        for item in results:
            if item.name == name:
                return item
        raise ValueError(f"未找到指标：{name}")

    @staticmethod
    def format_metric_name(name: str) -> str:
        mapping = {
            "revenue": "收入",
            "orders": "订单数",
            "active_users": "活跃用户",
            "new_users": "新增用户",
            "paid_users": "付费用户",
            "conversion_rate": "付费转化率",
        }
        return mapping.get(name, name)

    @staticmethod
    def format_value(name: str, value: float) -> str:
        if name == "conversion_rate":
            return f"{value:.2%}"
        if name == "revenue":
            return f"¥{value:,.0f}"
        return f"{value:,.0f}"


def main():
    parser = argparse.ArgumentParser(description="数据分析与日报生成 Agent")
    parser.add_argument("--csv", default="sample_data.csv", help="输入 CSV 文件路径")
    parser.add_argument("--date", default="2026-01-07", help="日报日期，例如 2026-01-07")
    parser.add_argument("--out", default="output_report.md", help="输出日报文件路径")
    parser.add_argument("--threshold", type=float, default=0.2, help="环比异常阈值，默认 0.2")

    args = parser.parse_args()

    agent = DailyReportAgent(
        csv_path=args.csv,
        report_date=args.date,
        anomaly_threshold=args.threshold,
    )

    report = agent.generate_report()

    with open(args.out, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"日报已生成：{args.out}")


if __name__ == "__main__":
    main()

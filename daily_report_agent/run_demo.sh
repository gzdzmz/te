#!/usr/bin/env bash
set -e

python report_agent.py --csv sample_data.csv --date 2026-01-07 --out output_report.md

echo "已生成 output_report.md"

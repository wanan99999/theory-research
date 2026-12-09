# 理论研究

用 A 股历史数据检验常见的市场说法。线上：https://wanan99999.github.io/theory-research/

- `studies.py`：研究条目（结论、发现、口径、附件）
- `build.py`：生成 `index.html`、`reports/*.html`、`studies.json`，附件复制到 `files/`
- `research/<slug>/`：有独立数据分析的研究脚本（如逆回购：fetch_pbc.py → study.py → report.py）

# 保存结果的新增分析

[中文分析](ANALYSIS_ZH.md) · [离线HTML报告](analysis_report.html)（下载后用浏览器打开）。分析生成于2026-12-02，所述“不运行模型”指这个保存结果分析步骤；其后的实际GPU恢复验证另见仓库verification。

- `source_data/`：七组测试排名、映射、六次训练summary/history、测速和计算量，来自已核验原归档。
- `analysis/`：6000个查询的比较表、全排名召回曲线、配对增益、Top-1改善/退化、持续失败、训练历史和图像簇bootstrap结果。
- `figures/`：三个新增分析图，保留PDF/PNG以供报告、PPT与查看。
- `analyze_saved_results.py`：复算与重绘；`tools/`保留其实际使用的面板检查工具。
- `restoration_verification.json`：生成此分析时原归档的完整性记录。它是当时的历史核查，不代替后来的GPU验证。

```text
python -m pip install -r analysis/requirements_analysis.txt
python analysis/analyze_saved_results.py
```

脚本使用既有排名和summary，不运行模型或新训练。bootstrap刻画固定模型下测试图像抽样的不确定性，不代替3种子标准差。原始正式指标和训练权重未改变。

已删除重复的恢复入口、旧说明和原图表副本；完整实验权重/缓存仍作为外部归档，见根目录可用性说明。

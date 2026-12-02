# 核查记录

- `fresh_kaggle_verification.json`：实际新Notebook、报告、排名、环境、权重及标注身份的独立核查。9项验证值最大差0.0。
- `kaggle/`：2026-12-02T080756_910033Z实际运行的原ZIP及四个原始文件，分别为验证JSON、排名NPZ、环境JSON和包清单。保留原ZIP用于核验下载身份。
- `data_integrity_audit.json`：31014张图的精确哈希、训练内部重复和抽样位置核查。
- `near_duplicate_screen.json`：限定感知哈希的跨划分筛查记录。
- `image_hashes.jsonl.gz`：31014张引用图的SHA256及感知哈希；不含图片像素。
- `portable_data_audit_reproduction.json`、`local_data_audit_environment.json`：筛查工具全量复算及对应本地环境，区别于原训练环境。
- `public_input_route_checks.json`、`public_route_input_check.json`、`upstream_model_metadata.json`：公开输入获取、固定版本与哈希核验。
- `references/`：原有12条参考文献的核验说明和Crossref原始返回；未冒称本次重新联网核验。
- `project_status.json`：当前完成状态和限制；`repository_update_checks.json`：本次仓库整理的检查。

部分原始核查记录保留生成时的本地路径以便追溯；独立使用者应以docs/REPRODUCTION.md设置自己的路径。SHA256证明字节身份，不证明数据集人物/场景或基础模型预训练来源完全隔离。

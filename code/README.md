# CLIP–Flickr30k代码与运行说明

本目录保留原始实验记录、两个整理后的运行入口及校验工具。论文和正式指标已完成；2026-12-02恢复验证有真实输出。完整材料与限制见根目录README和可用性说明。

## 三个入口

| Notebook | 用途 | 执行范围 |
|---|---|---|
| `notebooks/01_experiment_record.ipynb` | 审查原实验及已有输出 | 阅读入口，保留原24格代码、10张嵌入图和训练历史；不作为Run All入口 |
| `notebooks/02_train_from_scratch.ipynb` | 从头训练与评估 | B/C各3种子，共6次训练；新整理入口未在新GPU会话完整重跑 |
| `notebooks/03_restore_saved_results.ipynb` | 恢复已有产物 | 不训练；验证复核，读取已保存的正式测试、计算量、测速和图表 |

当前实际恢复/演示的两份带输出Notebook位于`../demo/`，用途见该目录README。原始实验、整理入口及两份下载文件均未改写其代码或伪填输出。

## 环境

原记录：Python3.13.15、PyTorch2.11.0+cu128、torchvision0.26.0+cu128、Transformers5.16.1、huggingface_hub1.29.0、Pillow13.0.0。单张Tesla T4，cuda:0；FP16 AMP训练、FP32评估，未使用peft。

`requirements.txt`列出已知原版本和辅助依赖，并补充用于Notebook检查的nbformat与数据筛查的scipy。2026-12-02实际Kaggle会话的完整921项安装包清单在`../verification/kaggle/environment_packages.txt`；它是环境记录，不是要求全部安装的项目依赖清单。Kaggle离线恢复使用预装依赖，运行格不执行联网安装。

## 输入与路径

先按[复现指南](../docs/REPRODUCTION.md)获取Flickr30k图片、原作者标注JSON、固定版本的CLIP八个文件，以及完整历史实验归档。私有Kaggle输入路径不是必要前提，可按指南自行获取并挂载。

02和03首个配置格支持路径别名；可设置`CLIP_IMAGE_DIR`、`CLIP_ANNOTATION_PATH`、`CLIP_MODEL_DIR`和`CLIP_OUTPUT_ROOT`。默认会在已挂载输入里查找。只有一个匹配输入时直接采用；遇到多份同名输入时要明确设置。

恢复需要完整的`clip_retrieval_restored`目录及其cache/results，不是只有六个checkpoint。完整原归档SHA256：`62db2660846b8a69dc63166e66b0d9d0c594c1e12ce2cdd3080852947b2bafc7`。它在离线v3课程提交包内，未提交到本Git仓库。

## 恢复与训练

1. Kaggle附加上述输入，启用T4，关闭Internet。
2. 使用03或demo中的当前恢复Notebook，按配置、文件恢复/检查、六份权重恢复的顺序运行。
3. 最终验证可运行`../demo/final_validation.py`的全部内容。它复用冻结图像缓存并重新编码全部验证文本，不训练、不重新执行正式测试。
4. 要演示检索，再运行演示函数定义和所需案例格；不必为下载Notebook而Run All。
5. 只有计划重新训练时才使用02。它输出到独立的reproduction目录；恢复输出到独立restored目录。

训练采用5 epochs、batch64、AdamW、lr1e-5、weight_decay0.01、梯度裁剪1.0；每轮每图一次、一条描述，最后不足64的batch保留。种子42/43/44的B/C共享图片排列与caption抽样计划。缓存FP32归一化图像特征；不将缓存准备时间算作训练轮次耗时。所有六次最佳epoch均为5，无跳过更新。

## 评估、计算量与测速

I2T在五条对应描述中取最小排名；T2I按caption到图片的映射判定。排名从1开始，同分采用稳定候选顺序；mR为双向R@1/5/10六项平均。测试为1000图/5000句，验证为1014图/5070句。

理论输入为图片1×3×224×224、文本1×77 tokens，1 MAC=2 FLOPs，计主要卷积、线性、注意力矩阵乘法与未合并LoRA分支。A/B图像4.408812 GMACs、文本2.979770 GMACs；C文本2.994909 GMACs。

原单卡FP32计时包含同步开销，编码延迟、batch吞吐与缓存Top-5分别测量；排除读取、预处理、tokenization、输入搬运与候选特征准备。测速重复与训练种子重复不是同一统计单位。完整口径在论文及`../paper/data/inference_speed_details.json`。

## 检查命令与来源

- `python code/tools/check_submission.py`：Notebook格式/语法、原代码映射、指标边界、六次训练历史和保存结果检查，不运行模型。
- `python code/tools/check_fresh_validation.py`：核对最新下载Notebook、验证JSON、排名与原结果，不运行模型。
- `python code/tools/check_inputs.py --help`：图片、标注、基础模型与完整归档检查。
- `python code/tools/audit_data_integrity.py --help`：SHA256及跨划分感知哈希筛查。
- `tools/prepare_public_inputs.ps1`：下载并验证公开标注和固定模型；不下载整套照片。
- `tools/export_kaggle_outputs.py`：将现有完整working产物打包；不包含原始照片与基础模型。

`source_snapshot.json`和`source_provenance.json`用于核对原代码与整理入口来源。`evidence/saved_experiment_records.json`保存真实六次summary；`test_results_from_notebook.json`由原测试输出解析，非原completed.json字节副本。历史纯代码恢复导出与当时用户报告的运行说明保留，区别于2026-12-02新增的实际带输出导出。原来单独提取的重复截图已删除，原Notebook嵌入输出及论文图仍保留。

早期原训练stdout不全，真实六次summary/30轮历史和原始权重归档保留。新整理的02未完整重训；本次恢复验证不能替代该事实。课堂现场演示/PPT由作者安排，录屏可选。

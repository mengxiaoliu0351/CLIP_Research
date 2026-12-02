# CLIP Research · Flickr30k 双向图文检索

冻结 CLIP ViT-B/32 视觉塔，比较原始 CLIP、仅文本投影微调、文本侧手写 LoRA + 投影微调。作者：刘孟霄（Mengxiao Liu），山东大学人工智能学院，15646887208@163.com。课程选题14。

## 阅读入口

| 内容 | 入口 |
|---|---|
| 英文 IEEE 论文，9页 | [PDF](paper/main.pdf) · [LaTeX](paper/main.tex) · [编译说明](paper/README.md) |
| 训练、环境与代码说明 | [代码说明](code/README.md) · [从头训练](code/notebooks/02_train_from_scratch.ipynb) |
| 原始带输出实验记录 | [原始 Notebook](code/notebooks/01_experiment_record.ipynb) |
| 恢复已有实验 | [恢复入口](code/notebooks/03_restore_saved_results.ipynb) |
| 双向检索演示与本次真实恢复验证 | [演示说明](demo/README.md) · [课堂展示顺序](docs/DEMO.md) |
| 保存结果的新增分析 | [中文分析](analysis/ANALYSIS_ZH.md) · [图表与结果](analysis/README.md) |
| 数据获取、固定模型与挂载步骤 | [复现指南](docs/REPRODUCTION.md) |
| 本次 GPU 验证、数据筛查与引用核验 | [核查记录](verification/README.md) |
| 完整实验归档及材料边界 | [可用性说明](CODE_AND_ARTIFACT_AVAILABILITY.md) |
| 本次整理内容 | [更新记录](CHANGELOG.md) |

## 实验设计与测试结果

按标注中的 image_id 固定划分：训练29,000、验证1,014、测试1,000张图片，每图5句。全部同图描述留在同一划分。正式测试候选库为1,000张图和5,000条描述，报告双向 R@1/5/10、MedianRank，mR 为六项 Recall 的平均值。

| 组别 | 方法 | 可训练参数 | 测试 mR（%） |
|---|---|---:|---:|
| A | 原始 CLIP 零样本 | 0 | 84.13 |
| B | 仅 text_projection | 262,144 | 87.82 ± 0.14 |
| C | 文本 Q/V 手写 LoRA，r=8、alpha=8，加 text_projection | 458,752 | 89.21 ± 0.11 |

B/C 使用42、43、44三个配对种子，±为样本标准差。每个种子共享数据、基础权重、抽样计划及训练超参：5 epochs、batch64、AdamW、lr=1e-5、weight_decay=0.01；单张 T4、FP16训练，FP32评估，验证集选择checkpoint。C−B配对mR增益为1.3878±0.0741个百分点。LoRA未合并实现增加文本编码延迟，因此参数效率不能直接等同于运行效率。

## 2026-12-02恢复验证已完成

最新Kaggle Tesla T4会话恢复了六份权重，对C/seed42重新编码5,070条验证描述，复用保存的冻结图像特征，在1,014张图/5,070条描述的全验证库上排序。9项指标与原summary完全一致，最大绝对差值 **0.0**；下载排名后独立复算也一致。实际输出、环境与核查记录已加入仓库。

验证集mR为89.5332%，与上表正式测试集mR不同，展示时不要混用。新的恢复Notebook有5个代码格带输出；此前演示Notebook有12格带输出，两份按原样分别保留。

## 使用方式

1. 先阅读论文、原始实验记录或演示输出；查看这些材料无需训练。
2. 需要现场推理时，按[复现指南](docs/REPRODUCTION.md)准备图片、标注、基础CLIP及完整实验归档，再使用恢复入口。
3. 需要重新训练时才运行02入口；它会训练B/C各3个种子。
4. CPU检查：`python code/tools/check_submission.py`。最新验证文件检查：`python code/tools/check_fresh_validation.py`。这两项不执行模型。

## 当前范围与限制

论文作者信息已填写；课堂PPT和现场演示由作者准备，老师已允许现场展示，录屏可选。原实验六次训练与30轮历史保留；早期训练stdout不全，新整理的从头训练入口尚未在新GPU会话完整重跑。

全部31,014张引用图片已做SHA256检查：训练内部存在一对字节相同文件，无跨划分字节相同文件；指定感知哈希方法在59,420,000对跨划分图片中未找到候选。这不保证人物、场景或CLIP预训练数据完全隔离。

本仓库保留代码、论文、演示和可复算结果。原图、基础模型及107,005,581字节的权重/特征完整归档另行提供，未重复放进Git历史；详见[可用性说明](CODE_AND_ARTIFACT_AVAILABILITY.md)。课程离线v3提交包已包含该实验归档。数据和模型按各自条款获取，本项目不额外授予整套照片的再分发权。

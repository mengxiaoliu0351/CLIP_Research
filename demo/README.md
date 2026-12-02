# 演示与恢复验证

两份Notebook均为Kaggle下载原件，内容和输出未拼接、未伪造。

| 文件 | 用途 | 实际输出 |
|---|---|---|
| [clip-flickr30k-restore-check (1).ipynb](clip-flickr30k-restore-check%20%281%29.ipynb) | 检索效果演示 | 12格带输出：六权重恢复、双向Top-5、失败案例及标注对应图片、汇总、曲线 |
| [clip-flickr30k-restore-check.ipynb](clip-flickr30k-restore-check.ipynb) | 最新恢复/最终验证 | 5格带输出、16格未执行、0错误；六份权重恢复与新增验证格通过 |

当前验证：C/seed42、1014张验证图/5070句，全9项指标最大差值0.0。图像复用冻结特征缓存，文本本次重新编码。新Notebook未重跑演示格，旧演示输出单独保留。

运行前需要原图、标注、基础CLIP和完整历史产物，见[复现指南](../docs/REPRODUCTION.md)。`final_validation.py`是本次实际执行代码的原样副本，放到已恢复会话的新Code格运行即可。

课堂演示顺序及解释见[展示指南](../docs/DEMO.md)。这里的未执行格并不表示必须Run All，也不把它们标为已执行。

# 获取输入与复现

## 1. 准备三项原始输入

- **照片**：[Flickr30k官方入口](https://hockenmaier.cs.illinois.edu/DenotationGraph/data/)。按其获取方式与使用条件下载；照片版权仍属于原权利人。解压后定位到直接包含110671448.jpg等文件的目录。本实验引用31014张，其余图片不进入训练/评估。
- **标注**：[原作者页面](https://cs.stanford.edu/people/karpathy/deepimagesent/)中的[caption_datasets.zip](https://cs.stanford.edu/people/karpathy/deepimagesent/caption_datasets.zip)，取`dataset_flickr30k.json`。已实际下载并确认SHA256为`db779ee2c5df40c25ff0eebeca464f6124b620cc4a9398650aea71fd1b53d4af`，与原实验一致。
- **基础模型/processor**：[固定版本CLIP](https://huggingface.co/openai/clip-vit-base-patch32/tree/3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268)。八个文件放同一目录：pytorch_model.bin、config.json、preprocessor_config.json、tokenizer_config.json、special_tokens_map.json、tokenizer.json、vocab.json、merges.txt。各文件直链、大小、SHA256见[模型清单](../code/evidence/base_model_manifest.json)。

Windows可在仓库根目录运行：

```powershell
powershell -File code/tools/prepare_public_inputs.ps1 -OutputDirectory "D:\CLIP_Flickr30k_inputs"
```

只下载标注时加`-AnnotationOnly`。脚本不下载照片，不覆盖哈希不同的已有输入。照片访问由使用者按官方要求完成。

## 2. 获取完整历史产物

从离线v3课程提交包的`analysis/CLIP_Flickr30k_experiment_artifacts.zip`取得完整实验归档；大小107005581字节，SHA256为`62db2660846b8a69dc63166e66b0d9d0c594c1e12ce2cdd3080852947b2bafc7`。本仓库不包含该大文件，不能只clone仓库就运行恢复推理。

解压后的`clip_retrieval_restored`须保留完整cache、results、split清单。恢复入口查找解压的目录，而不是只找ZIP或几份权重。Kaggle历史已保存版本的完整Output也可作为输入，先核查文件与版本。项目页面见根目录可用性说明。

## 3. 核查输入

依赖见[requirements.txt](../code/requirements.txt)。从仓库根目录运行：

```text
python code/tools/check_inputs.py --annotation "标注JSON路径" --images "照片目录" --model "基础模型目录" --artifact "完整实验ZIP路径" --report input_check.json
```

此检查不加载模型或训练。它核对标注、划分、五句一图、所有引用照片路径、八个模型文件和实验归档。当前实际输入检查已通过；独立使用者仍需核对自己的下载与挂载。

## 4. 挂载Kaggle并恢复

1. 照片、标注、基础模型、解压后的完整历史产物分别作为Kaggle输入挂载；照片可保持私有，无需公开整套图片。
2. 导入[恢复入口](../code/notebooks/03_restore_saved_results.ipynb)或demo中的当前Notebook，启用T4，使用离线输入。
3. 第一配置格查找输入；如存在多份匹配输入，按实际配置格中的环境变量明确指定路径。不要依赖作者原私有输入目录名称。
4. 顺序运行配置、文件恢复/检查和六模型恢复格，再运行验证格。已有结果会读取，恢复工作目录独立于原实验目录。
5. 课堂演示按[DEMO.md](DEMO.md)选择运行对应格。下载Notebook只需保留已有输出，不必Run All。

完整从头训练使用[02入口](../code/notebooks/02_train_from_scratch.ipynb)，会运行B/C各三个种子；该新整理入口尚未在新会话完成全流程重训。原六次训练材料仍保留，不把CPU检查等同于新训练。

## 5. 数据质量与边界

共31014份引用JPEG经过SHA256核查，无跨划分字节相同组；训练内部2851198725.jpg与3050606344.jpg字节相同。在保存的15个种子—轮次抽样计划中二者没有进入同一批次。

感知哈希方法：EXIF方向归一化、32×32灰度Lanczos、二维正交DCT、左上8×8系数含DC、按中位数生成64位哈希，跨划分Hamming距离≤6为候选。59420000对跨划分比较中候选0。它不保证人物/场景完全隔离或排除CLIP预训练重叠。核查和原始逐图哈希见[verification](../verification/README.md)。

```text
python code/tools/audit_data_integrity.py --annotation "标注JSON路径" --images "照片目录" --out "新的审计输出目录"
```

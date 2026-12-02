# 在当前Kaggle会话已完成模型恢复后，新增一个Code单元格，粘贴本文件全部内容。
# 本格重新加载C/seed42并复核验证集，不训练、不执行测试集，不覆盖原结果。
import sys
import json
import traceback
from pathlib import Path
from datetime import datetime, timezone
from importlib import metadata as _package_metadata

_needed = ['ROOT', 'DATA_JSON', 'DEVICE', 'processor', 'file_sha256', 'load_saved_retrieval_model']
_missing = [name for name in _needed if name not in globals()]
if _missing:
    raise RuntimeError('请先运行Notebook前面的文件恢复和六份模型恢复单元格。缺少：' + ', '.join(_missing))

import numpy as np
import torch

if not torch.cuda.is_available():
    raise RuntimeError('请先在Kaggle Settings中启用GPU，再运行恢复单元格。')

_stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
_check_dir = Path('/kaggle/working/course_submission_checks') / _stamp
_check_dir.mkdir(parents=True, exist_ok=False)
_environment = {
    'timestamp_utc': datetime.now(timezone.utc).isoformat(),
    'python': sys.version, 'cuda': torch.version.cuda,
    'device': str(DEVICE), 'gpu': torch.cuda.get_device_name(torch.device(DEVICE)),
    'packages': dict(sorted((_dist.metadata['Name'], _dist.version)
                           for _dist in _package_metadata.distributions() if _dist.metadata['Name'])),
}
(_check_dir / 'environment.json').write_text(json.dumps(_environment, ensure_ascii=False, indent=2), encoding='utf-8')
(_check_dir / 'environment_packages.txt').write_text('\n'.join(f'{k}=={v}' for k,v in _environment['packages'].items()) + '\n', encoding='utf-8')
_report = {'scope': 'Fresh C_seed42 FP32 text encoding and complete validation-gallery ranks with saved frozen image features; no training or test evaluation.',
           'timestamp_utc': _environment['timestamp_utc'], 'status': 'running',
           'validation_images': 1014, 'validation_captions': 5070,
           'new_training': False, 'new_test_evaluation': False}
_validation_namespace = dict(globals())
try:
    print('开始最终恢复复核：重新加载C/seed42，验证集1014张图/5070句。', flush=True)
    _fresh_validation_model = load_saved_retrieval_model('C', 42).to(DEVICE).float().eval()
    _fresh_validation_model.requires_grad_(False)
    _validation_namespace['restored_c_model'] = _fresh_validation_model
    torch.cuda.reset_peak_memory_stats(torch.device(DEVICE))
    _validation_source = 'print("[复核] 开始恢复验证集与评估函数", flush=True)\n\nimport json\nimport numpy as np\nimport torch\nimport torch.nn.functional as F\nfrom tqdm.auto import tqdm\n\nJSON_PATH = DATA_JSON\n\n# 1. 核对标注，按缓存中的图片顺序重建caption对应关系\nsummary_path = ROOT / "results/C_lora_r8_seed42/summary.json"\nwith open(summary_path, encoding="utf-8") as f:\n    saved_summary = json.load(f)\n\nassert file_sha256(JSON_PATH) == saved_summary["annotation_sha256"]\n\ncache = torch.load(\n    ROOT / "cache/image_features_fp32.pt",\n    map_location="cpu",\n    weights_only=True,\n)\nprint("缓存字段：", list(cache.keys()), flush=True)\n\nmetadata = cache["metadata"]\nval_filenames = list(metadata["val_filenames"])\nval_image_features = cache["val"].float().contiguous()\n\nwith open(JSON_PATH, encoding="utf-8") as f:\n    annotation = json.load(f)\n\nval_by_filename = {\n    item["filename"]: item\n    for item in annotation["images"]\n    if item["split"] == "val"\n}\n\nassert len(val_filenames) == len(set(val_filenames)) == 1014\nassert set(val_filenames) == set(val_by_filename)\nassert val_image_features.shape == (1014, 512)\nassert torch.isfinite(val_image_features).all()\nassert torch.allclose(\n    val_image_features.norm(dim=-1),\n    torch.ones(1014),\n    atol=1e-5,\n)\n\nval_captions = []\nval_caption_to_image = []\n\nfor image_index, filename in enumerate(val_filenames):\n    sentences = val_by_filename[filename]["sentences"]\n    assert len(sentences) == 5\n    for sentence in sentences:\n        caption = sentence["raw"]\n        assert isinstance(caption, str) and caption.strip()\n        val_captions.append(caption)\n        val_caption_to_image.append(image_index)\n\nval_caption_to_image = torch.tensor(\n    val_caption_to_image, dtype=torch.long\n)\n\nprint(f"验证图片：{len(val_filenames)}")\nprint(f"验证caption：{len(val_captions)}")\nprint("图片与caption映射：按缓存中的文件名顺序建立", flush=True)\n\n\n# 2. 恢复全候选库双向评估函数\ndef metrics_from_ranks(ranks):\n    ranks = np.asarray(ranks, dtype=np.int64)\n    assert ranks.ndim == 1 and len(ranks) > 0\n    assert np.all(ranks >= 1)\n\n    return {\n        "R@1": float(100 * np.mean(ranks <= 1)),\n        "R@5": float(100 * np.mean(ranks <= 5)),\n        "R@10": float(100 * np.mean(ranks <= 10)),\n        "MedianRank": float(np.median(ranks)),\n    }\n\n\n@torch.no_grad()\ndef evaluate_retrieval(image_features, text_features, caption_to_image):\n    images = image_features.to(DEVICE, dtype=torch.float32)\n    texts = text_features.to(DEVICE, dtype=torch.float32)\n    mapping = torch.as_tensor(\n        caption_to_image, dtype=torch.long, device=DEVICE\n    )\n\n    n_images, n_texts = len(images), len(texts)\n    assert mapping.shape == (n_texts,)\n    assert int(mapping.min()) >= 0\n    assert int(mapping.max()) < n_images\n    assert torch.all(torch.bincount(mapping, minlength=n_images) > 0)\n\n    # 一次覆盖完整验证候选库，非batch内评估\n    similarity = images @ texts.T\n    assert torch.isfinite(similarity).all()\n\n    # I2T：排序后遇到的第一条正确caption，即多正例最小排名\n    image_order = torch.argsort(\n        similarity, dim=1, descending=True, stable=True\n    )\n    image_hits = (\n        mapping[image_order]\n        == torch.arange(n_images, device=DEVICE)[:, None]\n    )\n    i2t_ranks = image_hits.int().argmax(dim=1) + 1\n\n    del image_order, image_hits\n\n    # T2I：每条caption在全部去重图片中寻找其对应图片\n    text_order = torch.argsort(\n        similarity.T, dim=1, descending=True, stable=True\n    )\n    text_hits = text_order == mapping[:, None]\n    t2i_ranks = text_hits.int().argmax(dim=1) + 1\n\n    ranks = {\n        "I2T": i2t_ranks.cpu().numpy(),\n        "T2I": t2i_ranks.cpu().numpy(),\n    }\n    metrics = {\n        direction: metrics_from_ranks(values)\n        for direction, values in ranks.items()\n    }\n    metrics["mR"] = float(np.mean([\n        metrics[direction][f"R@{k}"]\n        for direction in ("I2T", "T2I")\n        for k in (1, 5, 10)\n    ]))\n    return metrics, ranks\n\n\n# 3. FP32提取全量验证文本特征\nprint("\\n[复核] 提取完整验证集文本特征", flush=True)\n\nrestored_c_model.float().eval()\ntext_batches = []\n\nwith torch.no_grad():\n    for start in tqdm(\n        range(0, len(val_captions), 64),\n        desc="验证文本特征",\n    ):\n        inputs = processor(\n            text=val_captions[start:start + 64],\n            padding=True,\n            truncation=True,\n            max_length=77,\n            return_tensors="pt",\n        )\n        inputs = {\n            key: value.to(DEVICE) for key, value in inputs.items()\n        }\n\n        pooled = restored_c_model.text_model(**inputs).pooler_output\n        features = F.normalize(\n            restored_c_model.text_projection(pooled), dim=-1\n        )\n        text_batches.append(features.cpu())\n\nval_text_features = torch.cat(text_batches, dim=0)\nassert val_text_features.shape == (5070, 512)\n\nprint("[复核] 在1014张图片、5070条caption上统一排序", flush=True)\nrecovered_metrics, recovered_ranks = evaluate_retrieval(\n    val_image_features,\n    val_text_features,\n    val_caption_to_image,\n)\n\n\n# 4. 逐项对照已保存的结果\nprint("\\n===== C组seed42：恢复前后验证结果 =====")\nexpected = saved_summary["val_metrics"]\ndifferences = []\n\nfor direction in ("I2T", "T2I"):\n    for metric in ("R@1", "R@5", "R@10", "MedianRank"):\n        old = float(expected[direction][metric])\n        new = recovered_metrics[direction][metric]\n        differences.append(abs(new - old))\n        print(\n            f"{direction} {metric:10s} "\n            f"原结果={old:.6f}  恢复后={new:.6f}  "\n            f"差值={new - old:+.6f}"\n        )\n\nmr_difference = abs(recovered_metrics["mR"] - expected["mR"])\ndifferences.append(mr_difference)\n\nprint(\n    f"mR：原结果={expected[\'mR\']:.6f}%  "\n    f"恢复后={recovered_metrics[\'mR\']:.6f}%"\n)\n\nmax_difference = max(differences)\nprint(f"全部指标最大绝对差值：{max_difference:.8f}")\n\nassert max_difference < 1e-4, (\n    "恢复后的验证指标存在差异，先检查实现与数据顺序，不进入测试集。"\n)\n\nprint("\\n验证集复核通过：恢复后的指标与已保存结果一致。")\nprint("未训练；未读取测试集；未覆盖原实验结果。")'
    exec(compile(_validation_source, 'saved_validation_reproduction', 'exec'), _validation_namespace)
    _report.update(status='passed', metrics=_validation_namespace['recovered_metrics'],
                   expected_metrics=_validation_namespace['expected'],
                   max_absolute_metric_difference=float(_validation_namespace['max_difference']),
                   checkpoint_sha256=file_sha256(Path(ROOT) / 'results/C_lora_r8_seed42/best_lora.pt'),
                   annotation_sha256=file_sha256(Path(DATA_JSON)),
                   peak_gpu_allocated_gib=torch.cuda.max_memory_allocated(torch.device(DEVICE)) / 1024**3)
    np.savez_compressed(_check_dir / 'validation_ranks.npz', **_validation_namespace['recovered_ranks'])
except Exception as _error:
    _report.update(status='failed', error=f'{type(_error).__name__}: {_error}', traceback=traceback.format_exc())
    raise
finally:
    _report['finished_utc'] = datetime.now(timezone.utc).isoformat()
    (_check_dir / 'restore_validation_report.json').write_text(json.dumps(_report, ensure_ascii=False, indent=2), encoding='utf-8')
    print('核查记录保存到：', _check_dir, flush=True)

import zipfile
_check_zip = _check_dir.parent / (_check_dir.name + '.zip')
with zipfile.ZipFile(_check_zip, 'w', zipfile.ZIP_DEFLATED) as _z:
    for _path in sorted(_check_dir.iterdir()):
        if _path.is_file():
            _z.write(_path, _path.name)
print('最终恢复复核通过。最大指标绝对差值：', _report['max_absolute_metric_difference'])
print('本次环境已记录；未训练，未执行测试集，未修改原实验结果。')
from IPython.display import display, FileLink
display(FileLink(str(_check_zip)))

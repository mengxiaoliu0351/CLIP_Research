# Code, data and artifact availability

Updated 2026-12-02. This GitHub repository is the maintained code, paper and evidence tree. It is distinct from the complete offline course-submission ZIP.

## Materials actually in this repository

| Material | Location |
|---|---|
| Original experiment with captured outputs | `code/notebooks/01_experiment_record.ipynb` |
| Full-training and restore entries | `code/notebooks/02_train_from_scratch.ipynb`, `code/notebooks/03_restore_saved_results.ipynb` |
| Earlier genuine retrieval-demo export | `demo/clip-flickr30k-restore-check (1).ipynb` |
| Fresh genuine restore/validation export | `demo/clip-flickr30k-restore-check.ipynb` |
| Actual validation JSON, ranks, environment and ZIP | `verification/kaggle/` |
| Independent fresh-output checks | `verification/fresh_kaggle_verification.json` |
| Public input sources and mounting | `docs/REPRODUCTION.md` |
| Fixed base-model revision and hashes | `code/evidence/base_model_manifest.json` |
| Scientific paper and compile-ready source | `paper/` |
| Rank-based additional analysis and source data | `analysis/` |
| Exact/perceptual data audit and reference audit | `verification/` |
| File-integrity inventories | `FILE_SHA256.json`, `code/SHA256SUMS.txt`, `paper/FILE_SHA256.json` |

The two downloaded demo/validation notebooks are byte-for-byte preserved. The earlier one has 12 code cells with real outputs and eight unexecuted cells. The latest one has five code cells with real outputs and 16 unexecuted cells; it adds one executed final-validation cell without changing the original cell sources. Their outputs are not combined to imitate one fresh full run.

At 2026-12-02 08:07:56 UTC, the Kaggle Tesla T4 run reloaded C_seed42, reused the saved frozen FP32 validation-image features, freshly encoded 5,070 validation captions, and evaluated the complete 1,014-image/5,070-caption galleries. All nine validation values exactly reproduce the original summary, maximum absolute difference 0.0 and validation mR 89.53320184089415%. Downloaded ranks independently reproduce those values, and checkpoint/annotation SHA256 values match the original experiment. This was fresh validation inference; it was not new training or a new formal test evaluation.

## Separate full experiment archive

`CLIP_Flickr30k_experiment_artifacts.zip`: 107,005,581 bytes; SHA256
`62db2660846b8a69dc63166e66b0d9d0c594c1e12ce2cdd3080852947b2bafc7`.

It contains six trained checkpoint deltas, image/text feature caches, paired sampling plans, histories, metrics, ranks and original timing/figure records. It is not committed to this GitHub tree. The complete offline course delivery `CLIP_Flickr30k_Submission_LiuMengxiao_v3_20261202.zip` contains it under `analysis/CLIP_Flickr30k_experiment_artifacts.zip`. The manuscript's unified-submission directory description refers to that full delivery. No public direct download for this large archive is claimed here. The restore workflow needs that archive or the corresponding complete saved Kaggle output; a repository clone alone is insufficient to run the restore demo.

Project notebooks: https://www.kaggle.com/code/mengxiao0351/clip-flickr30k-retrieval and https://www.kaggle.com/code/mengxiao0351/clip-flickr30k-restore-check . Availability of a particular historical Output version must be checked there; a live draft is not a permanent backup.

## Original inputs

- Photos: https://hockenmaier.cs.illinois.edu/DenotationGraph/data/ . Follow the portal's acquisition and use terms. Full photo collections are not redistributed in this repository.
- Original-author annotation: https://cs.stanford.edu/people/karpathy/deepimagesent/caption_datasets.zip . `dataset_flickr30k.json` was actually downloaded and exactly matches the experiment SHA256 `db779ee2c5df40c25ff0eebeca464f6124b620cc4a9398650aea71fd1b53d4af`. The original run used the mirror https://www.kaggle.com/datasets/shtvkumar/karpathy-splits .
- Base CLIP/processor: https://huggingface.co/openai/clip-vit-base-patch32/tree/3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268 . All eight filenames and hashes are in the base-model manifest. Seven small upstream files were downloaded independently; the existing large weight was checked against official LFS SHA256 `a63082132ba4f97a80bea76823f544493bffa8082296d62d71581a4feff1576f`.

## Evidence boundaries

All six historical trained runs, 30 saved epoch records, seven formal test records and trained deltas remain unchanged. Original early training stdout is incomplete. The reorganized full-training entry passed syntax/CPU checks but has not been rerun end-to-end in a fresh GPU session. Dataset screening found one identical pair within training and no cross-split candidates under the stated hash procedures; it does not establish identity/scene disjointness or absence of CLIP pretraining overlap. Classroom live demonstration/PPT remains the author's task; recording is optional under the teacher's clarification.

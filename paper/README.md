# English IEEE Conference paper

**Text-Side Low-Rank Adaptation of CLIP for Flickr30k Retrieval**

Mengxiao Liu (刘孟霄), School of Artificial Intelligence, Shandong University, Jinan, China. Email: 15646887208@163.com.

`main.pdf` has 9 pages (8 body + 1 references), 5 figures, 6 tables and 12 references. It is byte-identical to the 2026-12-02 revision already compiled and visually inspected on all nine pages. The official IEEEtran conference class and bibliography style are retained. Author fields are complete.

## Compile

Upload this folder to Overleaf, choose `main.tex` and pdfLaTeX. Alternatively run `pdflatex main`, `bibtex main`, `pdflatex main`, `pdflatex main`. The delivered PDF was actually compiled with Tectonic 0.17. Existing figures allow compilation without images, a model or a GPU.

## Data and verification

`data/` preserves the original formal-test values, all 30 epoch histories, ranks, timing details, and the later exact/perceptual image audit. `figures/` retains the five figures used by the manuscript as PDF and PNG. Unused optional figures were removed; original experiment notebook/archives remain available as described in the root manifest.

`python paper/scripts/rebuild_tables.py` reproduces the tables. `python paper/scripts/verify_paper.py` checks saved-data arithmetic and the compiled PDF; it also requires the newly generated `paper/main.log`. The build log is intentionally ignored by Git. Figure regeneration uses `make_paper_figures.py`; qualitative regeneration additionally needs the original photos. These scripts do not train a model.

The manuscript discloses the identical training-image pair, bounded perceptual screen and reproducibility limits. A subsequent genuine GPU validation reproduces every C/seed42 validation metric with maximum difference 0.0; records are under repository `verification/kaggle/`. The manuscript's formal test values and trained states were not changed.

See [availability](../CODE_AND_ARTIFACT_AVAILABILITY.md) and [public-input instructions](../docs/REPRODUCTION.md).

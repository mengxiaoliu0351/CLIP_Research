"""Verify actual downloaded Kaggle evidence without torch, model inference or training."""
import hashlib
import json
import zipfile
from pathlib import Path

import nbformat
import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    proof = read(ROOT / 'verification/fresh_kaggle_verification.json')
    path = ROOT / proof['notebook']['path']
    assert digest(path) == proof['notebook']['sha256']
    archive = ROOT / proof['evidence_archive']['path']
    assert digest(archive) == proof['evidence_archive']['sha256']
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert set(z.namelist()) == {'environment.json', 'environment_packages.txt', 'restore_validation_report.json', 'validation_ranks.npz'}
        for name in z.namelist():
            assert z.read(name) == (archive.parent / name).read_bytes()

    fresh = nbformat.read(path, as_version=4)
    demo = nbformat.read(ROOT / 'demo/clip-flickr30k-restore-check (1).ipynb', as_version=4)
    assert digest(ROOT / 'demo/clip-flickr30k-restore-check (1).ipynb') == '31d1da337fc5633e389a2bdc12b94a302b08d875c5502ecba2677860acb47500'
    for notebook in (fresh, demo):
        nbformat.validate(notebook)
        for index, cell in enumerate(notebook.cells):
            if cell.cell_type == 'code':
                compile(cell.source, f'download:cell{index}', 'exec')
                assert not any(o.output_type == 'error' for o in cell.outputs)
    matches = [i for i, c in enumerate(fresh.cells) if c.cell_type == 'code' and c.source.strip() == (ROOT / 'demo/final_validation.py').read_text(encoding='utf-8').strip()]
    assert len(matches) == 1
    index = matches[0]
    original_cells = fresh.cells[:index] + fresh.cells[index+1:]
    assert [(c.cell_type,c.source) for c in original_cells] == [(c.cell_type,c.source) for c in demo.cells]
    stream = ''.join(o.get('text','') for o in fresh.cells[index].outputs)
    assert '最终恢复复核通过' in stream and '20261202T080756_910033Z' in stream
    for notebook, expected in ((fresh,5),(demo,12)):
        assert sum(c.cell_type == 'code' and bool(c.outputs) for c in notebook.cells) == expected

    folder = ROOT / 'verification/kaggle'
    report = read(folder / 'restore_validation_report.json')
    saved = read(ROOT / 'analysis/source_data/training/C_lora_r8_seed42/summary.json')
    evaluation = read(ROOT / 'analysis/source_data/final_test/evaluation_manifest.json')
    checkpoint = next(x for x in evaluation['checkpoints'] if x['group']=='C' and x['seed']==42)
    assert report['status'] == 'passed'
    assert report['new_training'] is False and report['new_test_evaluation'] is False
    assert report['checkpoint_sha256'] == checkpoint['checkpoint_sha256']
    assert report['annotation_sha256'] == saved['annotation_sha256'] == evaluation['annotation_sha256']
    assert report['expected_metrics'] == report['metrics'] == saved['val_metrics']
    assert report['validation_images'] == 1014 and report['validation_captions'] == 5070
    recomputed = {}
    with np.load(folder/'validation_ranks.npz',allow_pickle=False) as ranks:
        for direction, size, gallery in [('I2T',1014,5070),('T2I',5070,1014)]:
            r = ranks[direction]
            assert r.shape == (size,) and np.issubdtype(r.dtype,np.integer)
            assert np.all((r>=1)&(r<=gallery))
            recomputed[direction] = {f'R@{k}':float(100*np.mean(r<=k)) for k in (1,5,10)}
            recomputed[direction]['MedianRank'] = float(np.median(r))
    recomputed['mR'] = float(np.mean([recomputed[d][f'R@{k}'] for d in ('I2T','T2I') for k in (1,5,10)]))
    assert recomputed == report['metrics'] == proof['metrics_recomputed_from_ranks']
    assert report['max_absolute_metric_difference'] == 0.0
    environment = read(folder / 'environment.json')
    assert set((folder / 'environment_packages.txt').read_text(encoding='utf-8').splitlines()) == {f'{k}=={v}' for k,v in environment['packages'].items()}
    print(json.dumps({'status':'passed','metric_values':9,'maximum_absolute_difference':0.0,
                      'validation_mR':recomputed['mR'],'GPU':environment['gpu'],
                      'scope':'Read-only checks of actual outputs; no model execution.'},indent=2))


if __name__ == '__main__':
    main()

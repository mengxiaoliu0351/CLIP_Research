"""Perceptual-hash candidate screening, not identity or scene certification."""
import argparse
import hashlib
import io
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps
from scipy.fft import dctn

sys.stdout.reconfigure(encoding='utf-8')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--annotation', required=True, type=Path)
parser.add_argument('--images', required=True, type=Path)
parser.add_argument('--out', required=True, type=Path)
args = parser.parse_args()
WORK, IMAGES = args.out, args.images
if WORK.exists() and any(WORK.iterdir()):
    raise FileExistsError('Use a new output directory; existing audit is not overwritten.')
WORK.mkdir(parents=True, exist_ok=True)
raw = args.annotation.read_bytes()
assert hashlib.sha256(raw).hexdigest() == 'db779ee2c5df40c25ff0eebeca464f6124b620cc4a9398650aea71fd1b53d4af'
annotation = json.loads(raw)['images']
rows = [{'image_id':str(r['imgid']), 'filename':r['filename'], 'split':r['split']} for r in annotation]
assert len(rows) == 31014

def calculate(row):
    data = (IMAGES / row['filename']).read_bytes()
    with Image.open(io.BytesIO(data)) as image:
        gray = ImageOps.exif_transpose(image).convert('L').resize((32, 32), Image.Resampling.LANCZOS)
        values = dctn(np.asarray(gray, dtype=np.float32), type=2, norm='ortho')[:8, :8].ravel()
    bits = values > np.median(values)
    value = sum(int(bit) << n for n, bit in enumerate(bits))
    return {**row, 'phash64': f'{value:016x}', 'sha256':hashlib.sha256(data).hexdigest(), 'bytes':len(data)}

cache = WORK / 'all_image_phashes.json'
if cache.exists():
    hashes = json.loads(cache.read_text(encoding='utf-8'))
    assert [r['filename'] for r in hashes] == [r['filename'] for r in rows]
else:
    hashes = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for i, result in enumerate(pool.map(calculate, rows), 1):
            hashes.append(result)
            if i % 5000 == 0:
                print(f'Perceptual hash: {i}/{len(rows)}', flush=True)
    cache.write_text(json.dumps(hashes, ensure_ascii=False), encoding='utf-8')

lookup = np.array([int(i).bit_count() for i in range(256)], dtype=np.uint8)
parts = {s: [r for r in hashes if r['split'] == s] for s in ('train', 'val', 'test')}
pairs = []
for left_split, right_split in (('val', 'train'), ('test', 'train'), ('test', 'val')):
    right = parts[right_split]
    right_hashes = np.array([int(r['phash64'], 16) for r in right], dtype=np.uint64)
    for left in parts[left_split]:
        xor = np.bitwise_xor(right_hashes, np.uint64(int(left['phash64'], 16)))
        distances = lookup[xor.view(np.uint8).reshape(-1, 8)].sum(axis=1)
        for index in np.flatnonzero(distances <= 6):
            pairs.append({'left': left['filename'], 'left_split': left_split,
                          'right': right[int(index)]['filename'], 'right_split': right_split,
                          'hamming_distance': int(distances[index]),
                          'review': 'pending_visual_review'})
    print(f'Cross-split screening: {left_split} vs {right_split}', flush=True)
pairs.sort(key=lambda r: (r['hamming_distance'], r['left'], r['right']))
report = {
    'audit_protocol_version': '2026-12-02', 'images': len(hashes),
    'method': 'EXIF orientation, grayscale 32x32 Lanczos, orthonormal 2D DCT, top-left 8x8 including DC, median threshold, 64-bit Hamming distance <=6.',
    'comparisons': 'All val-train, test-train and test-val pairs; no within-split screening in this stage.',
    'candidate_count': len(pairs),
    'candidates_by_split_pair': dict(Counter(f"{p['left_split']}-{p['right_split']}" for p in pairs)),
    'pairs': pairs,
    'limits': 'Perceptual-hash proximity nominates candidates. It does not establish duplicate content, shared identity/scene, or absence of all near-duplicates. No split, checkpoint, gallery or reported test result is changed.',
}
(WORK / 'candidate_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

groups = defaultdict(list)
for record in hashes:
    groups[record['sha256']].append(record)
duplicates = [r for r in groups.values() if len(r) > 1]
exact = {
    'files_checked':len(hashes),
    'split_counts':dict(Counter(r['split'] for r in hashes)),
    'identical_groups':duplicates,
    'cross_split_identical_groups':[g for g in duplicates if len({r['split'] for r in g})>1],
    'scope':'Byte-identical file and bounded pHash screen; no identity/scene-disjoint guarantee.'}
(WORK / 'exact_file_report.json').write_text(json.dumps(exact, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'images':len(hashes),'exact_duplicate_groups':len(duplicates),
                  'cross_split_exact_groups':len(exact['cross_split_identical_groups']),
                  'cross_split_phash_candidates':len(pairs)}, indent=2))

"""Verify required inputs without loading a model or changing source data."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--annotation', required=True, type=Path)
    parser.add_argument('--images', required=True, type=Path)
    parser.add_argument('--model', required=True, type=Path)
    parser.add_argument('--artifact', type=Path)
    parser.add_argument('--report', required=True, type=Path)
    args = parser.parse_args()
    if args.report.exists():
        raise FileExistsError(f'Report already exists; choose a new path: {args.report}')
    report = {'scope': 'Input identities, annotation mapping and image presence; no training/inference.', 'checks': []}
    try:
        expected_annotation = 'db779ee2c5df40c25ff0eebeca464f6124b620cc4a9398650aea71fd1b53d4af'
        assert sha256(args.annotation) == expected_annotation, 'Annotation SHA256 differs'
        annotation = json.loads(args.annotation.read_bytes())['images']
        counts = dict(Counter(r['split'] for r in annotation))
        assert counts == {'train': 29000, 'val': 1014, 'test': 1000}, counts
        assert len({r['imgid'] for r in annotation}) == len(annotation)
        assert len({r['filename'] for r in annotation}) == len(annotation)
        assert all(len(r['sentences']) == 5 for r in annotation)
        assert all(s['raw'].strip() for r in annotation for s in r['sentences'])
        report['split_counts'] = counts
        report['caption_count'] = sum(len(r['sentences']) for r in annotation)
        missing = [r['filename'] for r in annotation if not (args.images / r['filename']).is_file()]
        assert not missing, f'{len(missing)} images missing, first: {missing[:10]}'
        report['checks'].append('Annotation hash, split counts, IDs, filenames, five captions/image and all image paths match.')
        manifest = json.loads((Path(__file__).resolve().parents[1] / 'evidence/base_model_manifest.json').read_text(encoding='utf-8'))
        for entry in manifest['files']:
            path = args.model / entry['file']
            assert path.is_file(), f'Model file missing: {entry["file"]}'
            assert sha256(path) == entry['sha256'], f'Model file differs: {entry["file"]}'
        report['model_revision'] = manifest['revision']
        report['model_files_verified'] = len(manifest['files'])
        report['checks'].append('All eight model/config/tokenizer files match the fixed upstream revision and used input hashes.')
        if args.artifact:
            expected = '62db2660846b8a69dc63166e66b0d9d0c594c1e12ce2cdd3080852947b2bafc7'
            assert sha256(args.artifact) == expected, 'Experiment archive SHA256 differs'
            report['checks'].append('Original experiment archive SHA256 matches.')
        report['status'] = 'passed'
    except Exception as err:
        report.update(status='failed', error=f'{type(err).__name__}: {err}')
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())

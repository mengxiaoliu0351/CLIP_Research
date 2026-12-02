"""Recompute descriptive analysis from verified saved ranks; no model execution."""
from pathlib import Path
import csv
import hashlib
import json
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.transforms import ScaledTranslation

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'source_data'
FIG = ROOT / 'figures'
QA = ROOT / 'qa'
for directory in (FIG, QA, ROOT / 'analysis'):
    directory.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT / 'tools'))
from audit_panel_alignment import require_matplotlib_panel_alignment

matplotlib.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'DejaVu Sans'],
    'font.size': 8, 'axes.labelsize': 8, 'xtick.labelsize': 7,
    'ytick.labelsize': 7, 'legend.fontsize': 7, 'legend.frameon': False, 'pdf.fonttype': 42,
    'svg.fonttype': 'none', 'axes.spines.top': False,
    'axes.spines.right': False, 'axes.linewidth': .65,
    'savefig.dpi': 600,
})
COLORS = {'A': '#90959B', 'B': '#6086AE', 'C': '#187C7C'}
SEEDS = (42, 43, 44)
METRICS = [(d, k) for d in ('I2T', 'T2I') for k in (1, 5, 10)]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')


def write_csv(name, rows):
    with (ROOT / 'analysis' / name).open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def save(fig, name):
    fig.canvas.draw()
    require_matplotlib_panel_alignment(
        fig, json_out=QA / (name + '.alignment.json'),
        overlay_svg=QA / (name + '.alignment.svg'),
        tolerance_pt=1.5, gutter_tolerance_pt=1.5, strict=True,
    )
    fig.savefig(FIG / (name + '.pdf'), facecolor='white')
    fig.savefig(FIG / (name + '.svg'), facecolor='white')
    fig.savefig(FIG / (name + '.png'), dpi=600, facecolor='white')
    plt.close(fig)


def panel(fig, ax, letter):
    ax.text(0, 1, letter, transform=ax.transAxes + ScaledTranslation(-23/72, 12/72, fig.dpi_scale_trans),
            ha='left', va='bottom', fontweight='bold', fontsize=10)


def main():
    metadata = read(DATA / 'final_test/test_metadata.json')
    mapping = np.asarray(metadata['caption_to_image'], dtype=int)
    n = len(metadata['filenames'])
    assert n == 1000 and len(mapping) == len(metadata['captions']) == 5000
    assert np.array_equal(np.bincount(mapping), np.full(n, 5))
    assert len(set(metadata['filenames'])) == len(set(metadata['image_ids'])) == n
    manifest = read(DATA / 'final_test/evaluation_manifest.json')
    canonical_metadata = json.dumps(metadata, ensure_ascii=False, sort_keys=True).encode('utf-8')
    assert hashlib.sha256(canonical_metadata).hexdigest() == manifest['test_metadata_sha256']
    split_sets = {}
    for split,expected in [('train',29000),('val',1014),('test',1000)]:
        with (DATA / 'split_manifests' / f'{split}_images.tsv').open(encoding='utf-8',newline='') as stream:
            rows = list(csv.DictReader(stream,delimiter='\t'))
        assert len(rows) == expected
        split_sets[split] = ({r['image_id'] for r in rows},{r['filename'] for r in rows})
        assert all(len(values)==expected for values in split_sets[split])
    for left,right in [('train','val'),('train','test'),('val','test')]:
        assert all(a.isdisjoint(b) for a,b in zip(split_sets[left],split_sets[right]))
    assert set(metadata['filenames']) == split_sets['test'][1]
    restoration = read(ROOT / 'restoration_verification.json')
    file_hashes = {entry['path']: entry['sha256'] for entry in restoration['verified_files']}
    for path in DATA.rglob('*'):
        if not path.is_file():
            continue
        relative = path.relative_to(DATA)
        if relative.parts[0] == 'split_manifests':
            continue  # Added split exports are checked structurally below.
        if relative.parts[0] == 'training':
            key = 'results/' + '/'.join(relative.parts[1:])
        else:
            key = 'results/' + relative.as_posix()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == file_hashes[key], key
    split_ids,split_names = {},{}
    for split,count in [('train',29000),('val',1014),('test',1000)]:
        with (DATA / f'split_manifests/{split}_images.tsv').open(encoding='utf-8',newline='') as stream:
            rows = list(csv.DictReader(stream,delimiter='\t'))
        split_ids[split] = {row['image_id'] for row in rows}
        split_names[split] = {row['filename'] for row in rows}
        assert len(rows) == len(split_ids[split]) == len(split_names[split]) == count
    for left,right in [('train','val'),('train','test'),('val','test')]:
        assert split_ids[left].isdisjoint(split_ids[right])
        assert split_names[left].isdisjoint(split_names[right])
    assert set(metadata['filenames']) == split_names['test']
    assert set(map(str,metadata['image_ids'])) == split_ids['test']
    for checkpoint in manifest['checkpoints']:
        assert file_hashes[checkpoint['checkpoint']] == checkpoint['checkpoint_sha256']
    runs = read(DATA / 'final_test/completed.json')['runs']
    assert {r['label'] for r in runs} == {'A_baseline'} | {f'{g}_seed{s}' for g in ('B','C') for s in SEEDS}
    ranks, summaries, metric_rows = {}, {}, []
    for run in runs:
        label = run['label']
        with np.load(DATA / f'final_test/{label}_ranks.npz', allow_pickle=False) as archive:
            ranks[label] = {d: archive[d].copy() for d in ('I2T','T2I')}
        values = []
        for direction, expected_size, gallery in [('I2T',1000,5000),('T2I',5000,1000)]:
            rank = ranks[label][direction]
            assert rank.shape == (expected_size,) and np.issubdtype(rank.dtype, np.integer)
            assert (rank >= 1).all() and (rank <= gallery).all()
            for k in (1,5,10):
                value = float(np.mean(rank <= k)*100)
                assert abs(value-run['metrics'][direction][f'R@{k}']) < 1e-10
                metric_rows.append({'model':label, 'direction':direction, 'metric':f'R@{k}', 'value':value})
                values.append(value)
            assert float(np.median(rank)) == run['metrics'][direction]['MedianRank']
        assert abs(float(np.mean(values))-run['metrics']['mR']) < 1e-10
        if run['group'] != 'A':
            group, seed = run['group'], run['seed']
            folder = f'B_projection_seed{seed}' if group == 'B' else f'C_lora_r8_seed{seed}'
            summary = read(DATA / 'training' / folder / 'summary.json')
            summaries[label] = summary
            assert summary['best_epoch'] == run['best_epoch'] == 5
            assert len(summary['history']) == 5
            assert all(row['skipped_updates'] == 0 for row in summary['history'])
    for seed in SEEDS:
        assert summaries[f'B_seed{seed}']['sampling_plan_sha256'] == summaries[f'C_seed{seed}']['sampling_plan_sha256']

    groups = {}
    for group in ('A','B','C'):
        selected = [r for r in runs if r['group'] == group]
        values = [r['metrics']['mR'] for r in selected]
        groups[group] = {'mR_mean':float(np.mean(values)),
                         'mR_sample_sd':float(np.std(values,ddof=1)) if len(values)>1 else None}
    paired = []
    for seed in SEEDS:
        b = next(r for r in runs if r['label'] == f'B_seed{seed}')
        c = next(r for r in runs if r['label'] == f'C_seed{seed}')
        paired.append({'seed':seed,'B_mR':b['metrics']['mR'], 'C_mR':c['metrics']['mR'],
                       'C_minus_B_mR_pp':c['metrics']['mR']-b['metrics']['mR']})
    transitions = []
    for seed in SEEDS:
        for direction in ('I2T','T2I'):
            b, c = (ranks[f'{g}_seed{seed}'][direction] == 1 for g in ('B','C'))
            transitions.append({'seed':seed,'direction':direction,'queries':len(b),
                                'both_top1':int((b&c).sum()),'gained_top1':int((~b&c).sum()),
                                'lost_top1':int((b&~c).sum()),'neither_top1':int((~b&~c).sum()),
                                'net_gain':int(c.sum()-b.sum())})

    # Each image is one resampling cluster: its I2T query and five T2I queries.
    # The mean of these image scores equals the defined six-Recall mR.
    def image_scores(label):
        score = np.zeros(n)
        for k in (1,5,10):
            score += ranks[label]['I2T'] <= k
            score += np.bincount(mapping,weights=(ranks[label]['T2I']<=k),minlength=n)/5
        return score*100/6

    scores = {label:image_scores(label) for label in ranks}
    for run in runs:
        assert abs(scores[run['label']].mean()-run['metrics']['mR']) < 1e-10
    contrast_vectors = {f'C_minus_B_seed{seed}':scores[f'C_seed{seed}']-scores[f'B_seed{seed}'] for seed in SEEDS}
    contrast_vectors['C_minus_B_seed_mean'] = np.mean([contrast_vectors[f'C_minus_B_seed{seed}'] for seed in SEEDS],axis=0)
    contrast_vectors['C_minus_A_seed_mean'] = np.mean([scores[f'C_seed{seed}']-scores['A_baseline'] for seed in SEEDS],axis=0)
    contrast_names = list(contrast_vectors)
    matrix = np.stack([contrast_vectors[key] for key in contrast_names],axis=1)
    rng = np.random.default_rng(20261202)
    resampled = []
    for start in range(0,10000,250):
        indices = rng.integers(0,n,size=(min(250,10000-start),n))
        resampled.append(matrix[indices].mean(axis=1))
    samples = np.concatenate(resampled)
    bootstrap = []
    for column,name in enumerate(contrast_names):
        lower,upper = np.quantile(samples[:,column],[.025,.975],method='linear')
        bootstrap.append({'contrast':name,'point_estimate_pp':float(matrix[:,column].mean()),
                          'ci95_lower_pp':float(lower),'ci95_upper_pp':float(upper),
                          'resamples':10000,'resampling_unit':'image with its five captions',
                          'rng_seed':20261202,'scope':'conditional on fixed saved checkpoints; excludes training-seed uncertainty'})
    np.savez_compressed(ROOT/'analysis/cluster_bootstrap_draws.npz',comparisons=np.asarray(contrast_names),draws=samples)

    query_rows = []
    for direction in ('I2T','T2I'):
        length = len(ranks['A_baseline'][direction])
        for index in range(length):
            image_index = index if direction=='I2T' else int(mapping[index])
            row = {'direction':direction,'query_index':index,'image_id':metadata['image_ids'][image_index],
                   'filename':metadata['filenames'][image_index],
                   'caption':metadata['captions'][index] if direction=='T2I' else ''}
            for label in ranks:
                row[label+'_rank'] = int(ranks[label][direction][index])
            for seed in SEEDS:
                b,c = [row[f'{g}_seed{seed}_rank'] for g in ('B','C')]
                row[f'seed{seed}_top1_change'] = 'gain' if b>1 and c==1 else 'loss' if b==1 and c>1 else 'unchanged'
            row['C_all_seeds_beyond_top10'] = all(row[f'C_seed{s}_rank']>10 for s in SEEDS)
            query_rows.append(row)

    training = []
    for label,summary in summaries.items():
        for row in summary['history']:
            training.append({'model':label,'epoch':row['epoch'],'train_loss':row['train_loss'],
                             'validation_mR':row['val']['mR'],'train_seconds':row['train_seconds'],
                             'peak_allocated_gib':row['peak_allocated_gib'],'skipped_updates':row['skipped_updates']})
    write_csv('test_recall_recomputed.csv',metric_rows)
    write_csv('paired_mR.csv',paired)
    write_csv('top1_transitions_B_to_C.csv',transitions)
    write_csv('image_cluster_bootstrap.csv',bootstrap)
    write_csv('all_6000_queries.csv',query_rows)
    write_csv('persistent_top10_failures.csv',[row for row in query_rows if row['C_all_seeds_beyond_top10']])
    write_csv('training_30_epochs.csv',training)

    # Paired gain: stability across seeds plus a distinct metric decomposition.
    fig,axes = plt.subplots(1,2,figsize=(180/25.4,84/25.4))
    fig.subplots_adjust(left=.10,right=.98,bottom=.20,top=.85,wspace=.64)
    ax = axes[0]
    delta = [row['C_minus_B_mR_pp'] for row in paired]
    ax.scatter(SEEDS,delta,color=COLORS['C'],s=34,zorder=3)
    ax.set(xticks=SEEDS,xlim=(41.6,44.4),ylim=(0,1.7),yticks=[0,.5,1,1.5],xlabel='Matched training seed',ylabel='C − B test mR (percentage points)')
    ax.grid(axis='y',color='#E6E7E9',lw=.5)
    deltas = np.array([[np.mean(ranks[f'C_seed{s}'][d]<=k)*100-np.mean(ranks[f'B_seed{s}'][d]<=k)*100 for d,k in METRICS] for s in SEEDS])
    ax = axes[1]
    y = np.arange(6)
    for i,offset in enumerate((-.12,0,.12)):
        ax.scatter(deltas[i],y+offset,color='#A0A6AA',s=11,zorder=2)
    ax.errorbar(deltas.mean(axis=0),y,xerr=deltas.std(axis=0,ddof=1),fmt='o',color=COLORS['C'],capsize=2,ms=4,lw=1,zorder=3)
    ax.set(yticks=y,yticklabels=[f'{d} R@{k}' for d,k in METRICS],xlabel='C − B Recall (percentage points)',xlim=(0,3.8),xticks=[0,1,2,3])
    ax.invert_yaxis()
    ax.grid(axis='x',color='#E6E7E9',lw=.5)
    for letter,ax in zip('ab',axes):
        panel(fig,ax,letter)
    save(fig,'01_paired_gain')

    # Query gains and losses are both retained, with direction-specific denominators.
    fig,ax = plt.subplots(figsize=(180/25.4,96/25.4))
    fig.subplots_adjust(left=.22,right=.94,bottom=.18,top=.84)
    ordered = sorted(transitions,key=lambda row:(row['direction'],row['seed']))
    y = np.array([0,1,2,4,5,6])
    gains = np.array([row['gained_top1'] for row in ordered])
    losses = np.array([row['lost_top1'] for row in ordered])
    ax.barh(y,gains,color=COLORS['C'],height=.63,label='Gained top-1')
    ax.barh(y,-losses,color='#B47C67',height=.63,label='Lost top-1')
    extent = max(gains.max(),losses.max())
    margin = extent*.035
    for yi,gain,loss in zip(y,gains,losses):
        ax.text(gain+margin,yi,str(gain),va='center',ha='left',fontsize=8)
        ax.text(-loss-margin,yi,str(loss),va='center',ha='right',fontsize=8)
    ax.axvline(0,color='#697078',lw=.6)
    ax.set(yticks=y,yticklabels=[f"{row['direction']} · seed {row['seed']}" for row in ordered],
           xlim=(-extent*.68,extent*1.18),xlabel='Number of queries changing top-1 correctness (B → C)')
    ax.invert_yaxis()
    ax.set_xticks([-100,-50,0,50,100,150,200])
    ax.legend(loc='lower left',bbox_to_anchor=(0,1.06),ncol=2,borderaxespad=0)
    fig.text(.22,.045,'I2T: 1,000 image queries · T2I: 5,000 text queries',fontsize=7)
    save(fig,'02_top1_tradeoffs')

    # Full empirical candidate-rank distributions, not batch-local recalls.
    fig,axes = plt.subplots(1,2,figsize=(180/25.4,87/25.4))
    fig.subplots_adjust(left=.09,right=.98,bottom=.20,top=.79,wspace=.38)
    cdf_rows = []
    for ax,direction,gallery in zip(axes,('I2T','T2I'),(5000,1000)):
        cutoffs = np.arange(1,gallery+1)
        for group in ('A','B','C'):
            labels = ['A_baseline'] if group=='A' else [f'{group}_seed{s}' for s in SEEDS]
            curves = np.array([np.cumsum(np.bincount(ranks[label][direction],minlength=gallery+1)[1:])/len(ranks[label][direction])*100 for label in labels])
            mean = curves.mean(axis=0)
            sd = curves.std(axis=0,ddof=1) if len(labels)>1 else np.zeros(gallery)
            if len(labels)>1:
                ax.fill_between(cutoffs,mean-sd,mean+sd,color=COLORS[group],alpha=.16,linewidth=0,step='post')
            ax.step(cutoffs,mean,where='post',color=COLORS[group],lw=1.4,label={'A':'A: Zero-shot','B':'B: Projection','C':'C: LoRA + projection'}[group])
            for k,m,s in zip(cutoffs,mean,sd):
                cdf_rows.append({'direction':direction,'group':group,'rank_cutoff':int(k),'recall_mean':float(m),'recall_sample_sd':float(s) if group!='A' else ''})
        ticks=[1,5,10,100,1000] + ([5000] if gallery==5000 else [])
        ax.set(xscale='log',xlim=(1,gallery),ylim=(50,101),yticks=[50,60,70,80,90,100],xlabel=f'{direction}: candidate rank cutoff',ylabel='Recall (%)')
        ax.set_xticks(ticks,labels=[str(t) for t in ticks])
        ax.minorticks_off()
        ax.grid(axis='y',color='#E6E7E9',lw=.5)
    axes[0].legend(loc='lower left',bbox_to_anchor=(0,1.10),ncol=3,borderaxespad=0)
    for letter,ax in zip('ab',axes):
        panel(fig,ax,letter)
    save(fig,'03_rank_distribution')
    write_csv('full_rank_recall_curves.csv',cdf_rows)
    failures = {d:sum(row['direction']==d and row['C_all_seeds_beyond_top10'] for row in query_rows) for d in ('I2T','T2I')}
    result = {'scope':'Post-hoc saved-rank analysis, no training/inference; no new model selection.',
              'groups':groups,'paired_mR':paired,'top1_transitions_B_to_C':transitions,
              'conditional_image_cluster_bootstrap':bootstrap,'C_all_seeds_beyond_top10':failures,
              'checked_test_runs':7,'checked_training_epochs':30,'all_query_rows':len(query_rows)}
    write_json(ROOT/'analysis/summary.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()

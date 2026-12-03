#!/usr/bin/env python3
"""Shrink xxxFiles movies so the TOTAL IPA drops under a target size.

Strategy: the stock movies are VP9 encodes at absurd bitrates (median
8.1 Mbps, top file 233 Mbps for 1080p60). Re-encoding ONLY the worst
bitrate outliers with constant-quality VP9 (CRF) keeps every other file
byte-identical and is visually near-transparent on the re-encoded ones.

Stages are (min_bitrate_kbps, crf) pairs, applied in order; after each
stage the projected IPA total is recomputed and shrinking stops as soon
as the projection is <= --target-total.

Projected IPA total =
    non-movie content bytes (from the source RPA index)
  + RPA index overhead (~64 KB allowance)
  + current movies total (originals minus savings)
  + IPA packaging overhead allowance (--overhead, default 42 MB:
    measured on v2, IPA size - archives size = 41,393,607 B)

Files whose source carries WebM VP9 alpha (ALPHA_MODE=1 stream tag) are
decoded with the libvpx decoder and re-encoded as yuva420p so the alpha
plane survives; the output is verified to still carry ALPHA_MODE=1.
Audio (Opus) is stream-copied untouched.

Exit codes: 0 = target met, 3 = still above target after all stages,
2 = a hard error (missing tool, unreadable input).
"""
import argparse, json, os, pickle, subprocess, sys, zlib

def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)

def probe(path, ffprobe):
    out = run([ffprobe, '-v', 'quiet', '-print_format', 'json',
               '-show_format', '-show_streams', path])
    if out.returncode != 0:
        raise RuntimeError(f'ffprobe failed on {path}: {out.stderr[-200:]}')
    info = json.loads(out.stdout)
    fmt = info.get('format', {})
    streams = info.get('streams', [])
    v = next((s for s in streams if s.get('codec_type') == 'video'), {})
    a = next((s for s in streams if s.get('codec_type') == 'audio'), None)
    dur = float(fmt.get('duration', 0) or 0)
    size = int(fmt.get('size', os.path.getsize(path)))
    alpha = str(v.get('tags', {}).get('ALPHA_MODE', '')) == '1'
    return {'duration': dur, 'size': size, 'vcodec': v.get('codec_name'),
            'has_audio': a is not None, 'alpha': alpha}

def nonmovie_content_bytes(src_archive):
    with open(src_archive, 'rb') as f:
        head = f.read(40)
        assert head[:8] == b'RPA-3.0 '
        offset = int(head[8:24], 16)
        key = int(head[25:33], 16)
        f.seek(offset)
        index = pickle.loads(zlib.decompress(f.read()))
    total = 0
    for name, segs in index.items():
        if name.startswith('movies/'):
            continue
        for t in segs:
            if len(t) == 2:
                o, d = t; s = b''
            else:
                o, d, s = t
                if s is None: s = b''
                elif not isinstance(s, bytes): s = s.encode('latin-1')
            total += (d ^ key) + len(s)
    return total

def encode_one(src, dst, crf, meta, ffmpeg, threads):
    cmd = [ffmpeg, '-v', 'error']
    if meta['alpha']:
        cmd += ['-c:v', 'libvpx-vp9']
    cmd += ['-i', src, '-c:v', 'libvpx-vp9']
    if meta['alpha']:
        cmd += ['-pix_fmt', 'yuva420p']
    cmd += ['-b:v', '0', '-crf', str(crf), '-deadline', 'good',
            '-cpu-used', '2', '-row-mt', '1', '-threads', str(threads)]
    cmd += ['-c:a', 'copy'] if meta['has_audio'] else ['-an']
    cmd += [dst, '-y']
    r = run(cmd)
    if r.returncode != 0:
        raise RuntimeError(f'ffmpeg failed on {src}: {r.stderr[-300:]}')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--movies-dir', required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--src-archive', required=True)
    ap.add_argument('--target-total', type=int, default=4_150_000_000)
    ap.add_argument('--overhead', type=int, default=42_000_000)
    ap.add_argument('--stages', default='30000:30,20000:30,16000:32')
    ap.add_argument('--ffmpeg', default='ffmpeg')
    ap.add_argument('--ffprobe', default='ffprobe')
    args = ap.parse_args()

    for tool in (args.ffmpeg, args.ffprobe):
        if run([tool, '-version']).returncode != 0:
            print(f'ERROR: {tool} not runnable'); return 2

    os.makedirs(args.out_dir, exist_ok=True)
    stages = []
    for part in args.stages.split(','):
        thr, crf = part.split(':')
        stages.append((int(thr), int(crf)))

    files = []
    for root, _, fns in os.walk(args.movies_dir):
        for fn in sorted(fns):
            if fn.endswith('.webm'):
                files.append(os.path.join(root, fn))
    files.sort()
    print(f'inventory: {len(files)} movies', flush=True)
    metas = {}
    movies_total = 0
    for p in files:
        m = probe(p, args.ffprobe)
        m['bitrate_kbps'] = round(m['size'] * 8 / m['duration'] / 1000) if m['duration'] else 0
        metas[p] = m
        movies_total += m['size']
    base = nonmovie_content_bytes(args.src_archive) + 65536 + args.overhead
    print(f'non-movie base (content+idx+overhead): {base:,}', flush=True)

    def projected():
        return base + movies_total

    print(f'projected IPA total before shrink: {projected():,}', flush=True)
    report = {'target_total': args.target_total, 'stages': [], 'files': {}}
    replaced = {}  # src path -> out path
    threads = max(1, os.cpu_count() or 1)

    for thr, crf in stages:
        if projected() <= args.target_total:
            break
        cands = [p for p in files
                 if metas[p]['bitrate_kbps'] > thr and p not in replaced]
        cands.sort(key=lambda p: -metas[p]['size'])
        stage_info = {'threshold_kbps': thr, 'crf': crf, 'encoded': []}
        print(f'stage >{thr} kbps @ CRF {crf}: {len(cands)} candidates, '
              f'projected {projected():,}', flush=True)
        for p in cands:
            rel = os.path.relpath(p, args.movies_dir)
            dst = os.path.join(args.out_dir, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            m = metas[p]
            print(f'  encoding {rel} ({m["size"]:,} B, {m["bitrate_kbps"]} kbps, '
                  f'alpha={m["alpha"]}) ...', flush=True)
            encode_one(p, dst, crf, m, args.ffmpeg, threads)
            om = probe(dst, args.ffprobe)
            problems = []
            if om['vcodec'] != 'vp9':
                problems.append(f"codec {om['vcodec']}")
            if abs(om['duration'] - m['duration']) > 0.6:
                problems.append(f"duration {m['duration']} -> {om['duration']}")
            if m['alpha'] and not om['alpha']:
                problems.append('alpha lost')
            if om['size'] >= m['size']:
                problems.append('not smaller')
            if problems:
                print(f'  REJECTED {rel}: {", ".join(problems)}; keeping original', flush=True)
                os.unlink(dst)
                report['files'][rel] = {'status': 'rejected', 'problems': problems}
                continue
            replaced[p] = dst
            movies_total += om['size'] - m['size']
            rec = {'status': 'replaced', 'crf': crf, 'old_size': m['size'],
                   'new_size': om['size'], 'duration': m['duration'],
                   'new_duration': om['duration'], 'alpha': m['alpha']}
            report['files'][rel] = rec
            stage_info['encoded'].append(rel)
            print(f'  ok: {m["size"]:,} -> {om["size"]:,} B; projected {projected():,}', flush=True)
            if projected() <= args.target_total:
                print('  target reached mid-stage', flush=True)
                break
        report['stages'].append(stage_info)

    report['projected_total'] = projected()
    report['movies_total_after'] = movies_total
    with open(os.path.join(args.out_dir, 'shrink_report.json'), 'w') as fh:
        json.dump(report, fh, indent=1)
    print(f'projected IPA total after shrink: {projected():,} '
          f'(target {args.target_total:,})', flush=True)
    return 0 if projected() <= args.target_total else 3

if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""v3 RPA tooling for xxxFiles.

Modes:
  extract <archive.rpa> <outdir>
      Extract every file to <outdir>/<archive-name> (full logical path).
  pack <src_archive.rpa> <replacements_root> <outdir>
      Build archive.rpa (non-movies) + movies.rpa (movies/) from the source
      archive, substituting file bytes from <replacements_root>/<name> when
      such a file exists. Verification:
        - output name set == source name set (no missing/extra)
        - every NON-replaced file is MD5-identical to the source
      Writes pack_manifest.json into <outdir> and prints sizes.
"""
import hashlib, json, os, pickle, sys, zlib

KEY = 0x42424242
CHUNK = 1 << 22
HEADER_LEN = 34

def read_index_from(f):
    f.seek(0)
    l = f.read(40)
    assert l[:8] == b'RPA-3.0 ', l[:8]
    offset = int(l[8:24], 16)
    key = int(l[25:33], 16)
    f.seek(offset)
    index = pickle.loads(zlib.decompress(f.read()))
    out = {}
    for k, segs in index.items():
        norm = []
        for t in segs:
            if len(t) == 2:
                o, d = t; s = b''
            else:
                o, d, s = t
                if s is None: s = b''
                elif not isinstance(s, bytes): s = s.encode('latin-1')
            norm.append((o ^ key, d ^ key, s))
        out[k] = norm
    return out

def iter_content(f, segments):
    for off, dlen, prefix in segments:
        if prefix:
            yield prefix
        f.seek(off)
        remaining = dlen
        while remaining > 0:
            data = f.read(min(CHUNK, remaining))
            if not data:
                raise IOError('short read')
            remaining -= len(data)
            yield data

def content_size(segments):
    return sum(d + len(p) for _, d, p in segments)

def hash_of(f, segments):
    h = hashlib.md5()
    for chunk in iter_content(f, segments):
        h.update(chunk)
    return h.hexdigest()

def do_extract(src, outdir, prefix=None):
    n = 0
    with open(src, 'rb') as f:
        idx = read_index_from(f)
        for name in sorted(idx):
            if prefix and not name.startswith(prefix):
                continue
            dest = os.path.join(outdir, name)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, 'wb') as out:
                for chunk in iter_content(f, idx[name]):
                    out.write(chunk)
            n += 1
    print(f'extracted {n} files to {outdir}')

def write_archive(entries, out_path):
    """entries: list of (name, byte-iterator factory)."""
    new_index = {}
    with open(out_path, 'wb') as out:
        out.write(b'\x00' * HEADER_LEN)
        for name, chunks in entries:
            offset = out.tell()
            total = 0
            for chunk in chunks:
                out.write(chunk)
                total += len(chunk)
            new_index[name] = [(offset ^ KEY, total ^ KEY, b'')]
        index_offset = out.tell()
        out.write(zlib.compress(pickle.dumps(new_index, protocol=2)))
        out.seek(0)
        out.write(b'RPA-3.0 %016x %08x\n' % (index_offset, KEY))
    return new_index

def file_chunks(path):
    with open(path, 'rb') as fh:
        while True:
            data = fh.read(CHUNK)
            if not data:
                break
            yield data

def do_pack(src, repl_root, outdir):
    os.makedirs(outdir, exist_ok=True)
    manifest = {'replaced': {}, 'kept': 0}
    with open(src, 'rb') as f:
        idx = read_index_from(f)
        names = sorted(idx)
        movies = [n for n in names if n.startswith('movies/')]
        rest = [n for n in names if not n.startswith('movies/')]
        print(f'source: {len(names)} files ({len(rest)} non-movie, {len(movies)} movies)')

        def entries_for(group):
            entries = []
            for name in group:
                repl = os.path.join(repl_root, name)
                if os.path.isfile(repl):
                    manifest['replaced'][name] = {
                        'old_size': content_size(idx[name]),
                        'new_size': os.path.getsize(repl),
                    }
                    entries.append((name, file_chunks(repl)))
                else:
                    manifest['kept'] += 1
                    entries.append((name, iter_content(f, idx[name])))
            return entries

        # NOTE: entries_for for `rest` consumes f lazily; write sequentially.
        write_archive(entries_for(rest), os.path.join(outdir, 'archive.rpa'))
        # f was advanced by iteration; iter_content seeks per segment, safe.
        write_archive(entries_for(movies), os.path.join(outdir, 'movies.rpa'))

    # ---- verification pass
    print('verifying...')
    with open(src, 'rb') as f:
        src_idx = read_index_from(f)
        src_hashes = {}
        for name in sorted(src_idx):
            if name not in manifest['replaced']:
                src_hashes[name] = hash_of(f, src_idx[name])
    new_hashes = {}
    new_names = set()
    for fn in ('archive.rpa', 'movies.rpa'):
        p = os.path.join(outdir, fn)
        with open(p, 'rb') as f:
            nidx = read_index_from(f)
            for name, segs in nidx.items():
                new_names.add(name)
                if name not in manifest['replaced']:
                    new_hashes[name] = hash_of(f, segs)
        print(f'  {fn}: {os.path.getsize(p):,} B')
    missing = set(src_idx) - new_names
    extra = new_names - set(src_idx)
    bad = [n for n in src_hashes if new_hashes.get(n) != src_hashes[n]]
    print(f'  files: src={len(src_idx)} new={len(new_names)} missing={len(missing)} extra={len(extra)} md5_mismatch={len(bad)}')
    if missing or extra or bad:
        for n in list(missing)[:5] + list(extra)[:5] + bad[:5]:
            print('   BAD:', n)
        sys.exit(1)
    saved = sum(v['old_size'] - v['new_size'] for v in manifest['replaced'].values())
    print(f'  replaced {len(manifest["replaced"])} files, net saved {saved:,} B')
    manifest['saved_bytes'] = saved
    with open(os.path.join(outdir, 'pack_manifest.json'), 'w') as mf:
        json.dump(manifest, mf, indent=1)
    print('PACK VERIFICATION PASSED')

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'extract':
        do_extract(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    elif mode == 'pack':
        do_pack(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        sys.exit(f'unknown mode {mode}')

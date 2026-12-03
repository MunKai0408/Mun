#!/usr/bin/env python3
"""Split an RPA-3.0 archive into two RPA-3.0 archives by path rule,
preserving every file's bytes exactly, with full MD5 verification.

Rule: names starting with "movies/" -> movies.rpa; everything else -> archive.rpa.
Writes 3-tuple segments (offset^key, dlen^key, b"") with content reconstructed
as prefix+data, matching renpy.loader.load_from_archive semantics.
"""
import hashlib, json, os, pickle, sys, zlib

KEY = 0x42424242
CHUNK = 1 << 22
HEADER_LEN = 34  # b"RPA-3.0 " + 16 hex + b" " + 8 hex + b"\n"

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
                o, d = t
                s = b''
            else:
                o, d, s = t
                if s is None:
                    s = b''
                elif not isinstance(s, bytes):
                    s = s.encode('latin-1')
            norm.append((o ^ key, d ^ key, s))
        out[k] = norm
    return out

def iter_content(f, segments):
    """Yield the logical file content (prefix + stored bytes) in chunks."""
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

def hash_index(path):
    """Return {name: md5hex} for every file in an archive (or two archives)."""
    result = {}
    with open(path, 'rb') as f:
        idx = read_index_from(f)
        for name, segs in idx.items():
            h = hashlib.md5()
            for chunk in iter_content(f, segs):
                h.update(chunk)
            result[name] = h.hexdigest()
    return result

def write_archive(src_f, src_index, names, out_path):
    """Stream-copy `names` from the source archive into a new RPA-3.0 file."""
    new_index = {}
    with open(out_path, 'wb') as out:
        out.write(b'\x00' * HEADER_LEN)
        for name in names:
            segs = src_index[name]
            offset = out.tell()
            total = 0
            for chunk in iter_content(src_f, segs):
                out.write(chunk)
                total += len(chunk)
            new_index[name] = [(offset ^ KEY, total ^ KEY, b'')]
        index_offset = out.tell()
        out.write(zlib.compress(pickle.dumps(new_index, protocol=2)))
        out.seek(0)
        out.write(b'RPA-3.0 %016x %08x\n' % (index_offset, KEY))
    return new_index

def main(src, outdir):
    os.makedirs(outdir, exist_ok=True)
    print('pass A: hashing source...', flush=True)
    src_hashes = hash_index(src)
    print(f'  source files: {len(src_hashes)}', flush=True)

    with open(src, 'rb') as f:
        idx = read_index_from(f)
        assert set(idx) == set(src_hashes), 'index/hash name mismatch'
        movies = sorted(n for n in idx if n.startswith('movies/'))
        rest = sorted(n for n in idx if not n.startswith('movies/'))
        print(f'  split: archive.rpa={len(rest)} files, movies.rpa={len(movies)} files', flush=True)
        print('pass B: writing archive.rpa...', flush=True)
        write_archive(f, idx, rest, os.path.join(outdir, 'archive.rpa'))
        print('pass B: writing movies.rpa...', flush=True)
        write_archive(f, idx, movies, os.path.join(outdir, 'movies.rpa'))

    for fn in ('archive.rpa', 'movies.rpa'):
        p = os.path.join(outdir, fn)
        sz = os.path.getsize(p)
        print(f'  {fn}: {sz} bytes ({sz/2**30:.3f} GiB), under 4GiB: {sz < 4294967295}, under 3.8GiB: {sz <= int(3.8*2**30)}', flush=True)

    print('pass C: hashing new archives and comparing...', flush=True)
    new_hashes = {}
    for fn in ('archive.rpa', 'movies.rpa'):
        new_hashes.update(hash_index(os.path.join(outdir, fn)))
    print(f'  new total files: {len(new_hashes)}', flush=True)
    mismatch = [n for n in src_hashes if new_hashes.get(n) != src_hashes[n]]
    missing = [n for n in src_hashes if n not in new_hashes]
    extra = [n for n in new_hashes if n not in src_hashes]
    print(f'  mismatched: {len(mismatch)}, missing: {len(missing)}, extra: {len(extra)}')
    if mismatch or missing or extra:
        for n in (mismatch + missing + extra)[:20]:
            print('   BAD:', n)
        sys.exit(1)
    with open(os.path.join(outdir, 'split_manifest.json'), 'w') as mf:
        json.dump({'source_hashes': src_hashes}, mf)
    print('VERIFICATION PASSED: all files byte-identical, counts match.')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

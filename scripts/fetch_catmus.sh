#!/usr/bin/env bash
# Fetch text and metadata (without images) from CATMuS/medieval on Hugging Face
# into data/catmus/lines.jsonl using HTTP range reads over the Parquet files.
# Dataset: https://huggingface.co/datasets/CATMuS/medieval (CC BY 4.0)
set -euo pipefail

OUT_DIR="${1:-data/catmus}"
VENV_DIR="${CATMUS_VENV:-/tmp/catmus-venv}"
mkdir -p "$OUT_DIR"

if [ ! -x "$VENV_DIR/bin/python" ] || ! "$VENV_DIR/bin/python" -c "import pyarrow" 2>/dev/null; then
  if command -v uv >/dev/null 2>&1; then
    UV_CACHE_DIR="${UV_CACHE_DIR:-/tmp/uv-cache}" uv venv "$VENV_DIR" --python 3.12
    UV_CACHE_DIR="${UV_CACHE_DIR:-/tmp/uv-cache}" uv pip install --python "$VENV_DIR/bin/python" pyarrow
  else
    PY="$(command -v python3.12 || command -v python3)"
    "$PY" -m venv "$VENV_DIR"
    "$VENV_DIR/bin/pip" install --quiet --cache-dir "${PIP_CACHE_DIR:-/tmp/pip-cache}" pyarrow
  fi
fi

"$VENV_DIR/bin/python" - "$OUT_DIR" <<'PYEOF'
import concurrent.futures
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import pyarrow.parquet as pq

OUT_DIR = sys.argv[1]
REPO = "CATMuS/medieval"
SPLITS = ("train", "dev", "test")
COLS = [
    "text", "language", "century", "region", "script_type",
    "shelfmark", "verse", "genre", "project", "line_type", "gen_split",
]


class HttpRangeFile(io.RawIOBase):
    def __init__(self, url, retries=4):
        self.orig_url = url
        self.retries = retries
        self.url, self.size = self._resolve(url)
        self.pos = 0
        self.bytes_read = 0

    def _resolve(self, url):
        for attempt in range(self.retries):
            try:
                req = urllib.request.Request(url, method="HEAD")
                with urllib.request.urlopen(req, timeout=30) as resp:
                    return resp.geturl(), int(resp.headers["Content-Length"])
            except Exception:
                if attempt + 1 == self.retries:
                    raise
                time.sleep(1.5 * (attempt + 1))

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=io.SEEK_SET):
        if whence == io.SEEK_SET:
            self.pos = offset
        elif whence == io.SEEK_CUR:
            self.pos += offset
        elif whence == io.SEEK_END:
            self.pos = self.size + offset
        return self.pos

    def read(self, n=-1):
        if n == -1:
            n = self.size - self.pos
        if n <= 0 or self.pos >= self.size:
            return b""
        end = min(self.size - 1, self.pos + n - 1)
        for attempt in range(self.retries):
            try:
                req = urllib.request.Request(
                    self.url, headers={"Range": f"bytes={self.pos}-{end}"}
                )
                with urllib.request.urlopen(req, timeout=60) as resp:
                    data = resp.read()
                self.pos += len(data)
                self.bytes_read += len(data)
                return data
            except Exception:
                if attempt + 1 == self.retries:
                    raise
                time.sleep(1.5 * (attempt + 1))
                self.url, self.size = self._resolve(self.orig_url)


def list_parquet_files():
    items = []
    for sp in SPLITS:
        url = f"https://huggingface.co/api/datasets/{REPO}/tree/main/{sp}?limit=1000"
        with urllib.request.urlopen(url, timeout=30) as resp:
            entries = json.loads(resp.read().decode("utf-8"))
        for e in entries:
            if e.get("type") == "file" and e["path"].endswith(".parquet"):
                items.append((sp, e["path"], e.get("size", 0)))
    items.sort()
    return items


def fetch_one(item):
    sp, path, full_size = item
    encoded = urllib.parse.quote(path, safe="/")
    url = f"https://huggingface.co/datasets/{REPO}/resolve/main/{encoded}"
    rf = HttpRangeFile(url)
    pf = pq.ParquetFile(rf)
    avail = [c for c in COLS if c in pf.schema_arrow.names]
    tbl = pf.read(columns=avail)
    rows = []
    n = tbl.num_rows
    py_cols = {c: tbl[c].to_pylist() for c in avail}
    for i in range(n):
        rec = {"split": sp, "file": path, "row_idx": i}
        for c in avail:
            rec[c] = py_cols[c][i]
        rows.append(rec)
    return path, n, full_size, rf.bytes_read, rows


def main():
    t0 = time.time()
    files = list_parquet_files()
    print(f"Found {len(files)} parquet files across {SPLITS}", flush=True)
    out_jsonl = os.path.join(OUT_DIR, "lines.jsonl")
    tmp_jsonl = out_jsonl + ".tmp"
    total_rows = 0
    total_full = 0
    total_dl = 0
    manifest_files = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(fetch_one, item) for item in files]
        with open(tmp_jsonl, "w", encoding="utf-8") as out:
            for idx, fut in enumerate(futs, 1):
                path, n, full_size, dl_bytes, rows = fut.result()
                for rec in rows:
                    out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                total_rows += n
                total_full += full_size
                total_dl += dl_bytes
                manifest_files.append({
                    "file": path,
                    "rows": n,
                    "full_bytes": full_size,
                    "downloaded_bytes": dl_bytes,
                })
                if idx % 50 == 0 or idx == len(files):
                    print(
                        f"  [{idx}/{len(files)}] rows={total_rows} "
                        f"dl={total_dl/1e6:.1f} MB / {total_full/1e9:.2f} GB "
                        f"({time.time()-t0:.1f}s)",
                        flush=True,
                    )

    os.replace(tmp_jsonl, out_jsonl)
    manifest = {
        "dataset": REPO,
        "url": f"https://huggingface.co/datasets/{REPO}",
        "license": "CC BY 4.0",
        "files_count": len(files),
        "total_rows": total_rows,
        "total_parquet_bytes": total_full,
        "downloaded_bytes": total_dl,
        "elapsed_sec": round(time.time() - t0, 2),
        "files": manifest_files,
    }
    with open(os.path.join(OUT_DIR, "manifest.json"), "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, ensure_ascii=False, indent=2)
    print(f"Done: {total_rows} rows written to {out_jsonl}", flush=True)


if __name__ == "__main__":
    main()
PYEOF

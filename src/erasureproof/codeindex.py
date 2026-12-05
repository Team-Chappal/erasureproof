"""Code retrieval over the target repository.

SIE arm: BAAI/bge-m3 dense + sparse vectors over function-sized chunks, fused, then the top 20
are reranked by Qwen/Qwen3-Reranker-0.6B.
Baseline arm: idf-weighted keyword match over the same chunks (a fair `grep -r` with ranking).
"""

from __future__ import annotations

import ast
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from erasureproof.detect.sie_detect import cosine
from erasureproof.sie.client import Sie

TOKEN = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")


@dataclass(frozen=True)
class Chunk:
    path: str
    start: int
    end: int
    symbol: str
    text: str


def chunk_file(root: Path, f: Path, max_lines: int = 60) -> list[Chunk]:
    rel = f.relative_to(root).as_posix()
    src = f.read_text(encoding="utf-8")
    lines = src.splitlines()
    out: list[Chunk] = []
    try:
        tree = ast.parse(src)
    except SyntaxError:
        tree = None
    spans: list[tuple[int, int, str]] = []
    if tree:
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                spans.append((node.lineno, node.end_lineno or node.lineno, node.name))
            elif isinstance(node, ast.ClassDef):
                # the class header and its field declarations, up to the first method
                methods = [n.lineno for n in node.body if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)]
                end = (min(methods) - 1) if methods else (node.end_lineno or node.lineno)
                if end >= node.lineno:
                    spans.append((node.lineno, end, node.name))
    covered = set()
    for s, e, _ in spans:
        covered.update(range(s, e + 1))
    # module-level code nobody else covers (imports, constants, signal wiring)
    run: list[int] = []
    for ln in range(1, len(lines) + 2):
        if ln <= len(lines) and ln not in covered:
            run.append(ln)
            continue
        if sum(1 for x in run if lines[x - 1].strip()) >= 3:
            spans.append((run[0], run[-1], "<module>"))
        run = []
    for s, e, name in sorted(spans):
        for ws in range(s, e + 1, max_lines):
            we = min(e, ws + max_lines - 1)
            body = "\n".join(lines[ws - 1 : we])
            out.append(Chunk(rel, ws, we, name, f"# {rel}:{ws} {name}\n{body}"))
    if not out and lines:
        for ws in range(1, len(lines) + 1, max_lines):
            we = min(len(lines), ws + max_lines - 1)
            out.append(Chunk(rel, ws, we, "", f"# {rel}:{ws}\n" + "\n".join(lines[ws - 1 : we])))
    return out


class CodeIndex:
    def __init__(self, root: Path, glob: str, sie: Sie | None) -> None:
        self.root = root
        self.glob = glob
        self.sie = sie
        self.chunks: list[Chunk] = []
        self._dense: list[list[float]] | None = None
        self._sparse: list[dict] | None = None
        self.refresh()

    def refresh(self) -> None:
        files = sorted(p for p in self.root.glob(self.glob) if "migrations" not in p.parts)
        self.chunks = [c for f in files for c in chunk_file(self.root, f)]
        self._dense = self._sparse = None
        df: Counter = Counter()
        for c in self.chunks:
            df.update(set(TOKEN.findall(c.text.lower())))
        n = max(1, len(self.chunks))
        self.idf = {t: math.log(n / (1 + d)) + 1 for t, d in df.items()}

    # ---------------------------------------------------------------- baseline
    def keyword(self, query: str, k: int) -> list[tuple[Chunk, float]]:
        q = TOKEN.findall(query.lower())
        scored = []
        for c in self.chunks:
            low = c.text.lower()
            s = sum(self.idf.get(t, 0) * min(3, low.count(t)) for t in q)
            if s > 0:
                scored.append((c, s))
        scored.sort(key=lambda x: -x[1])
        return scored[:k]

    # ---------------------------------------------------------------- SIE
    def _vectors(self) -> None:
        if self._dense is None:
            texts = [c.text for c in self.chunks]
            self._dense = self.sie.embed(texts, role="embed_code")
            self._sparse = self.sie.sparse(texts, role="embed_code_sparse")

    def semantic(self, query: str, k: int, rerank_top: int = 20) -> list[tuple[Chunk, float]]:
        self._vectors()
        qd = self.sie.embed([query], is_query=True, role="embed_code")[0]
        qs = self.sie.sparse([query], is_query=True, role="embed_code_sparse")[0]
        qmap = dict(zip(qs["indices"], qs["values"], strict=True))
        dense = [cosine(qd, v) for v in self._dense]
        sparse = [sum(qmap.get(i, 0.0) * v for i, v in zip(s["indices"], s["values"], strict=True)) for s in self._sparse]
        smax = max(sparse) or 1.0
        fused = [0.6 * d + 0.4 * (s / smax) for d, s in zip(dense, sparse, strict=True)]
        order = sorted(range(len(self.chunks)), key=lambda i: -fused[i])[:rerank_top]
        cands = [self.chunks[i] for i in order]
        scores = self.sie.rerank(query, [c.text[:2000] for c in cands])
        ranked = sorted(zip(cands, scores, strict=True), key=lambda x: -x[1])
        return ranked[:k]

    def search(self, query: str, k: int = 5, arm: str = "sie") -> list[dict]:
        hits = self.semantic(query, k) if arm == "sie" else self.keyword(query, k)
        return [
            {
                "path": c.path,
                "start_line": c.start,
                "end_line": c.end,
                "symbol": c.symbol,
                "score": round(float(s), 4),
                "preview": c.text.split("\n", 1)[1][:600],
            }
            for c, s in hits
        ]

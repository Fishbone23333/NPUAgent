from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable


TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_@.+-]+")


@dataclass(frozen=True)
class AssetDocument:
    asset_id: str
    asset_type: str
    path: str
    title: str
    text: str
    tokens: list[str]

    def to_dict(self) -> dict:
        data = asdict(self)
        data["token_count"] = len(self.tokens)
        return data


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_PATTERN.findall(text)]


def infer_asset_type(path: Path, root: Path) -> str:
    try:
        first = path.relative_to(root).parts[0]
    except ValueError:
        return "unknown"
    if first == "prompts":
        return "prompt"
    if first == "skills":
        return "skill"
    if first == "docs":
        return "doc"
    return first


def read_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip() or fallback
    return fallback


def iter_asset_files(
    root: Path,
    include_dirs: Iterable[str] = ("prompts", "skills", "docs/benchmark_notes", "docs/failure_cases"),
):
    for include_dir in include_dirs:
        base = root / include_dir
        if not base.exists():
            continue
        for path in sorted(base.rglob("*.md")):
            yield path


def build_asset_index(root: str | Path) -> list[AssetDocument]:
    root_path = Path(root)
    documents: list[AssetDocument] = []
    for path in iter_asset_files(root_path):
        text = path.read_text(encoding="utf-8-sig")
        rel_path = path.relative_to(root_path).as_posix()
        documents.append(
            AssetDocument(
                asset_id=rel_path.replace("/", "::"),
                asset_type=infer_asset_type(path, root_path),
                path=rel_path,
                title=read_title(text, path.stem),
                text=text,
                tokens=tokenize(text + " " + rel_path),
            )
        )
    return documents


def search_assets(documents: list[AssetDocument], query: str, limit: int = 5) -> list[dict]:
    query_tokens = set(tokenize(query))
    if not query_tokens:
        return []

    scored: list[tuple[int, AssetDocument]] = []
    for doc in documents:
        score = sum(1 for token in doc.tokens if token in query_tokens)
        if score > 0:
            scored.append((score, doc))

    scored.sort(key=lambda item: (-item[0], item[1].path))
    return [
        {
            "score": score,
            "asset_id": doc.asset_id,
            "asset_type": doc.asset_type,
            "path": doc.path,
            "title": doc.title,
        }
        for score, doc in scored[:limit]
    ]

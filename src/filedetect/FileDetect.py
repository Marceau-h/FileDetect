# SPDX-FileCopyrightText: 2025-present Marceau <git@marceau-h.fr>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
import os
from collections.abc import Generator, Iterable, Iterator
from enum import Enum
from fnmatch import fnmatchcase
from pathlib import Path

from .Formats import Formats


class StemMode(str, Enum):
    prefix = "prefix"
    exact = "exact"
    glob = "glob"


class TargetType(str, Enum):
    files = "files"
    dirs = "dirs"
    both = "both"


def _normalize_suffix(raw: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f"Invalid suffix type: {raw!r}")
    s = raw.strip().lower()
    if not s.startswith(".") or len(s) == 1:
        raise ValueError(f"Invalid suffix (must start with '.'): {raw!r}")
    return s


def _match_rel_glob(path_parts: tuple[str, ...], pat_parts: tuple[str, ...]) -> bool:
    if not pat_parts:
        return not path_parts
    head, tail = pat_parts[0], pat_parts[1:]
    if head == "**":
        if _match_rel_glob(path_parts, tail):
            return True
        return bool(path_parts) and _match_rel_glob(path_parts[1:], pat_parts)
    if not path_parts:
        return False
    return fnmatchcase(path_parts[0], head) and _match_rel_glob(path_parts[1:], tail)


class FileDetect:
    def __init__(
            self,
            /,
            *args,
            format: str | Formats | Iterable[str | Formats] | None = None,
            deep: int = -1,
            only_stems: str | Iterable[str] | None = None,
            suffixes: str | Iterable[str] | None = None,
            stem_mode: StemMode | str = StemMode.prefix,
            case_sensitive: bool = True,
            target: TargetType | str = TargetType.files,
            follow_symlinks: bool = False,
            **kwargs,
    ):
        if isinstance(deep, bool) or not isinstance(deep, int) or deep < -1:
            raise ValueError(f"Invalid deep threshold: {deep!r}")

        stem_mode = StemMode(stem_mode)
        target = TargetType(target)
        if format is not None and suffixes is not None:
            raise ValueError("Cannot specify both 'format' and 'suffixes'")

        resolved_format = format
        normalized_suffixes: frozenset[str] | None = None

        if isinstance(format, Formats):
            normalized_suffixes = format.value
        elif isinstance(format, str):
            try:
                resolved_format = Formats[format.strip().lower()]
            except KeyError as exc:
                raise ValueError(f"Invalid format: {format!r}") from exc
            normalized_suffixes = resolved_format.value
        elif isinstance(format, Iterable) and not isinstance(format, (bytes, dict)):
            collected: set[str] = set()
            for item in format:
                if isinstance(item, Formats):
                    collected.update(item.value)
                elif isinstance(item, str):
                    key = item.strip().lower()
                    if key in Formats.__members__:
                        collected.update(Formats[key].value)
                    elif item.strip().startswith("."):
                        collected.add(_normalize_suffix(item))
                    else:
                        raise ValueError(f"Invalid format: {item!r}")
                else:
                    raise ValueError(f"Invalid format: {item!r}")
            normalized_suffixes = frozenset(collected)
        elif format is not None:
            raise ValueError(f"Invalid format: {format!r}")
        elif suffixes is not None:
            if isinstance(suffixes, str):
                normalized_suffixes = frozenset((_normalize_suffix(suffixes),))
            elif isinstance(suffixes, Iterable) and not isinstance(suffixes, (bytes, dict)):
                normalized_suffixes = frozenset(_normalize_suffix(s) for s in suffixes)
            else:
                raise ValueError(f"Invalid suffixes: {suffixes!r}")

        normalized_stems: set[str] | None = None
        if only_stems is not None:
            if isinstance(only_stems, str):
                raw_stems: Iterable[str] = (only_stems,)
            elif isinstance(only_stems, Iterable) and not isinstance(only_stems, (bytes, dict)):
                raw_stems = only_stems
            else:
                raise ValueError(f"Invalid only_stems: {only_stems!r}")
            normalized_stems = set()
            for s in raw_stems:
                if not isinstance(s, str):
                    raise ValueError(f"Invalid stem: {s!r}")
                if s:
                    normalized_stems.add(s)

        self.format = resolved_format
        self.deep = deep
        self.only_stems: set[str] | None = normalized_stems
        self.suffixes: frozenset[str] | None = normalized_suffixes
        self._simple_suffixes: frozenset[str] = (
            frozenset(s for s in normalized_suffixes if s.count(".") == 1)
            if normalized_suffixes is not None else frozenset()
        )
        self._compound_suffixes: tuple[str, ...] = (
            tuple(sorted((s for s in normalized_suffixes if s.count(".") > 1), key=len, reverse=True))
            if normalized_suffixes is not None else ()
        )
        self.stem_mode = stem_mode
        self.case_sensitive = case_sensitive
        self.target = target
        self.follow_symlinks = follow_symlinks
        self.result: set[Path] = set()

    def _matches_suffix(self, filename: str) -> bool:
        if self.suffixes is None:
            return True
        lower_name = filename.lower()
        dot = lower_name.rfind(".")
        if dot > 0 and lower_name[dot:] in self._simple_suffixes:
            return True
        if self._compound_suffixes and any(
            lower_name.endswith(sfx) and len(lower_name) > len(sfx) for sfx in self._compound_suffixes
        ):
            return True
        return False

    def _match_text(self, candidate: str, pattern: str) -> bool:
        if not self.case_sensitive:
            candidate = candidate.lower()
            pattern = pattern.lower()
        if self.stem_mode == StemMode.exact:
            return candidate == pattern
        if self.stem_mode == StemMode.glob:
            return fnmatchcase(candidate, pattern)
        return candidate.startswith(pattern)

    def _matches_stem(self, stem: str) -> bool:
        if self.only_stems is None:
            return True
        return any(self._match_text(stem, pat) for pat in self.only_stems)

    def _matches_dir(self, dir_path: Path, root: Path) -> bool:
        if self.only_stems is None:
            return True
        rel_parts: tuple[str, ...] | None = None
        rel_posix: str | None = None
        for pat in self.only_stems:
            clean_pat = pat.rstrip("/") if pat != "/" else pat
            if "/" in clean_pat:
                if rel_parts is None:
                    rel_parts = dir_path.relative_to(root).parts
                if self.stem_mode == StemMode.glob:
                    pat_parts = tuple(p for p in clean_pat.split("/") if p and p != ".")
                    c_parts = rel_parts if self.case_sensitive else tuple(p.lower() for p in rel_parts)
                    p_parts = pat_parts if self.case_sensitive else tuple(p.lower() for p in pat_parts)
                    if _match_rel_glob(c_parts, p_parts):
                        return True
                else:
                    if rel_posix is None:
                        rel_posix = "/".join(rel_parts)
                    if self._match_text(rel_posix, clean_pat):
                        return True
            else:
                if self._match_text(dir_path.name, clean_pat):
                    return True
        return False

    def _scan(
            self,
            current: Path,
            remaining_depth: int,
            root: Path,
            visited: set[tuple[int, int]],
    ) -> Generator[Path, None, None]:
        try:
            with os.scandir(current) as entries:
                snapshot = list(entries)
        except OSError:
            return

        for entry in snapshot:
            try:
                is_dir = entry.is_dir(follow_symlinks=self.follow_symlinks)
            except OSError:
                continue

            if is_dir:
                entry_path = Path(entry.path)
                if self.target in (TargetType.dirs, TargetType.both) and self._matches_dir(entry_path, root):
                    yield entry_path
                if remaining_depth != 0:
                    if self.follow_symlinks:
                        try:
                            st = entry.stat(follow_symlinks=True)
                        except OSError:
                            continue
                        key = (st.st_dev, st.st_ino)
                        if key in visited:
                            continue
                        visited.add(key)
                    next_depth = -1 if remaining_depth == -1 else remaining_depth - 1
                    yield from self._scan(entry_path, next_depth, root, visited)
                continue

            if self.target in (TargetType.files, TargetType.both):
                try:
                    is_file = entry.is_file(follow_symlinks=self.follow_symlinks)
                except OSError:
                    continue
                if is_file and self._matches_suffix(entry.name):
                    entry_path = Path(entry.path)
                    if self._matches_stem(entry_path.stem):
                        yield entry_path

    def run(self, path: str | Path, *args, **kwargs) -> set[Path]:
        self.result |= set(self(path))
        return self.result

    def __call__(self, path: str | Path, *args, **kwargs) -> Generator[Path, None, None]:
        if isinstance(path, str):
            path = Path(path)
        elif not isinstance(path, Path):
            raise ValueError(f"Invalid path: {path!r}")

        if not path.is_dir():
            return

        visited: set[tuple[int, int]] = set()
        if self.follow_symlinks:
            try:
                st = path.stat()
                visited.add((st.st_dev, st.st_ino))
            except OSError:
                return

        yield from self._scan(path, self.deep, path, visited)

    def __len__(self) -> int:
        return len(self.result)

    def __iter__(self) -> Iterator[Path]:
        return iter(sorted(self.result))

    @classmethod
    def find(
            cls,
            path: str | Path,
            *args,
            deep: int = -1,
            format: str | Formats | Iterable[str | Formats] | None = None,
            only_stems: str | Iterable[str] | None = None,
            suffixes: str | Iterable[str] | None = None,
            stem_mode: StemMode | str = StemMode.prefix,
            case_sensitive: bool = True,
            target: TargetType | str = TargetType.files,
            follow_symlinks: bool = False,
            **kwargs,
    ) -> "FileDetect":
        finder = cls(
            deep=deep,
            format=format,
            only_stems=only_stems,
            suffixes=suffixes,
            stem_mode=stem_mode,
            case_sensitive=case_sensitive,
            target=target,
            follow_symlinks=follow_symlinks,
            **kwargs,
        )
        finder.run(path, *args, **kwargs)
        return finder

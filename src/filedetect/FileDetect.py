# SPDX-FileCopyrightText: 2025-present Marceau <git@marceau-h.fr>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
from collections.abc import Generator, Iterable
from pathlib import Path

from .Formats import Formats


def _normalize_suffix(raw: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f"Invalid suffix type: {raw!r}")
    s = raw.strip().lower()
    if not s.startswith(".") or len(s) == 1:
        raise ValueError(f"Invalid suffix (must start with '.'): {raw!r}")
    return s


class FileDetect:
    def __init__(
            self,
            /,
            *args,
            format: str | Formats | Iterable[str | Formats] | None = None,
            deep: int = -1,
            only_stems: str | Iterable[str] | None = None,
            suffixes: str | Iterable[str] | None = None,
            **kwargs,
    ):
        if isinstance(deep, bool) or not isinstance(deep, int) or deep < -1:
            raise ValueError(f"Invalid deep threshold: {deep!r}")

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

    def run(self, path: str | Path, *args, **kwargs) -> set[Path]:
        self.result |= set(self(path))
        return self.result

    def __call__(self, path: str | Path, *args, **kwargs) -> Generator[Path, None, None]:
        if self.deep != -1 and self.deep < 0:
            self.deep -= 1

        if isinstance(path, str):
            path = Path(path)
        elif not isinstance(path, Path):
            raise ValueError(f"Invalid path: {path!r}")

        for file in path.glob("*"):
            if file.is_dir():
                if self.deep != 0:
                    yield from self(file)
            elif self._matches_suffix(file.name):
                if self.only_stems is not None:
                    if any(file.stem.startswith(stem) for stem in self.only_stems):
                        yield file
                else:
                    yield file

    def __len__(self) -> int:
        return len(self.result)

    def __iter__(self):
        return iter(self.result)

    @classmethod
    def find(
            cls,
            path: str | Path,
            *args,
            deep: int = -1,
            format: str | Formats | Iterable[str | Formats] | None = None,
            only_stems: str | Iterable[str] | None = None,
            suffixes: str | Iterable[str] | None = None,
            **kwargs,
    ) -> "FileDetect":
        finder = cls(
            deep=deep,
            format=format,
            only_stems=only_stems,
            suffixes=suffixes,
            **kwargs,
        )
        finder.run(path, *args, **kwargs)
        return finder

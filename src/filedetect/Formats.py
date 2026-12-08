# SPDX-FileCopyrightText: 2025-present Marceau <git@marceau-h.fr>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
from enum import Enum
from typing import Any


class Formats(Enum):
    video = frozenset((
        ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".mpeg",
        ".mpg", ".3gp", ".3g2", ".vob", ".ts", ".m2ts", ".rmvb", ".mxf", ".drc",
        ".amv", ".f4v", ".svi", ".m1v", ".m2v",
    ))
    image = frozenset((
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp",
        ".svg", ".heif", ".heic", ".avif", ".ico", ".raw", ".jp2", ".jxl", ".ppm",
    ))
    audio = frozenset((
        ".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a", ".opus",
        ".alac", ".aif", ".aiff", ".mid", ".midi",
    ))
    plain_text = frozenset((".txt",))
    csv = frozenset((".csv",))
    json = frozenset((".json",))
    html = frozenset((".html", ".htm"))
    xml = frozenset((".xml",))
    excel = frozenset((".xls", ".xlsx", ".odf", ".ods"))
    pdf = frozenset((".pdf",))
    doc = frozenset((".doc", ".docx", ".odt"))
    ppt = frozenset((".ppt", ".pptx", ".odp"))
    archive = frozenset((
        ".zip", ".tar", ".tgz", ".gz", ".bz2", ".xz", ".zst", ".7z", ".rar",
        ".tar.gz", ".tar.bz2", ".tar.xz", ".tar.zst",
    ))
    text = frozenset((
        ".txt", ".csv", ".tsv", ".json", ".xml", ".html", ".htm", ".py", ".java",
        ".c", ".cpp", ".h", ".js", ".css", ".md", ".rst", ".tex", ".sql",
        ".yaml", ".yml", ".toml", ".ini", ".properties", ".log",
    ))

    def __hash__(self) -> int:
        return hash(self.value)

    def __eq__(self, other: Any) -> bool:
        if isinstance(other, Formats):
            return self.value == other.value
        return False

    def __ne__(self, other: Any) -> bool:
        if isinstance(other, Formats):
            return self.value != other.value
        return True

    def __contains__(self, other: Any) -> bool:
        if not isinstance(other, str):
            return False
        s = other.strip().lower()
        if not s.startswith(".") or len(s) == 1:
            return False
        return s in self.value

    @staticmethod
    def _coerce_other(other: Any) -> frozenset[str] | None:
        if isinstance(other, Formats):
            return other.value
        if isinstance(other, (set, frozenset)):
            out = set()
            for item in other:
                if not isinstance(item, str):
                    return None
                s = item.strip().lower()
                if not s.startswith(".") or len(s) == 1:
                    raise ValueError(f"Invalid suffix (must start with '.'): {item!r}")
                out.add(s)
            return frozenset(out)
        return None

    def __or__(self, other: "Formats | set[str] | frozenset[str]") -> frozenset[str]:
        coerced = self._coerce_other(other)
        if coerced is None:
            return NotImplemented
        return self.value | coerced

    def __ror__(self, other: "Formats | set[str] | frozenset[str]") -> frozenset[str]:
        coerced = self._coerce_other(other)
        if coerced is None:
            return NotImplemented
        return coerced | self.value

# FileDetect

[![PyPI - Version](https://img.shields.io/pypi/v/filedetect.svg)](https://pypi.org/project/filedetect)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/filedetect.svg)](https://pypi.org/project/filedetect)

-----

## Table of Contents

- [Installation](#installation)
- [Description](#description)
- [Usage](#usage)
- [License](#license)

## Installation

```bash
pip install filedetect
```

## Description
`filedetect` is a Python package that provides a simple way to detect files or directories in a directory tree. One can specify the suffixes or formats to detect, the maximum depth of detection, entry target (`files`, `dirs`, or `both`), and stem filters (`prefix`, `exact`, or `glob`).

For convenience, common suffixes are already defined for the following formats:
- `video` => {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".mpeg", ".mpg", ".3gp", ".3g2", ".vob", ".ts", ".m2ts", ".rmvb", ".mxf", ".drc", ".amv", ".f4v", ".svi", ".m1v", ".m2v"}
- `audio` => {".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a", ".opus", ".alac", ".aif", ".aiff", ".mid", ".midi"}
- `image` => {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp", ".svg", ".heif", ".heic", ".avif", ".ico", ".raw", ".jp2", ".jxl", ".ppm"}
- `plain_text` => {".txt"}
- `csv` => {".csv"}
- `json` => {".json"}
- `html` => {".html", ".htm"}
- `xml` => {".xml"}
- `excel` => {".xls", ".xlsx", ".odf", ".ods"}
- `pdf` => {".pdf"}
- `doc` => {".doc", ".docx", ".odt"}
- `ppt` => {".ppt", ".pptx", ".odp"}
- `archive` => {".zip", ".tar", ".tgz", ".gz", ".bz2", ".xz", ".zst", ".7z", ".rar", ".tar.gz", ".tar.bz2", ".tar.xz", ".tar.zst"}
- `text` => {".txt", ".csv", ".tsv", ".json", ".xml", ".html", ".htm", ".py", ".java", ".c", ".cpp", ".h", ".js", ".css", ".md", ".rst", ".tex", ".sql", ".yaml", ".yml", ".toml", ".ini", ".properties", ".log"}

You can also combine formats (`Formats.image | Formats.pdf` or `[Formats.doc, Formats.xml]`) or specify your own suffixes with the `suffixes` parameter (suffixes must start with `.` and are matched case-insensitively).
Suggestions and PRs are welcome on the [GitHub repository](https://github.com/Marceau-h/filedetect/).

## Usage
### CLI
```bash
filedetect [-h] [--list-formats] [--version] path
           [--format {video,image,audio,plain_text,csv,json,html,xml,excel,pdf,doc,ppt,archive,text} | --suffixes sfx1,sfx2]
           [--deep int] [--only-stems stem1,stem2] [--stem-mode {prefix,exact,glob}]
           [-i] [--target {files,dirs,both}] [--follow-symlinks]
```

- `path`: directory to scan.
- `--format` and `--suffixes`: mutually exclusive; omit both to match all suffixes.
- `--deep`: `0` scans only `path`, `N > 0` recurses `N` subdirectory levels, `-1` (default) scans to unlimited depth.
- `--only-stems`: comma-separated stem or name filters.
- `--stem-mode`: how `--only-stems` matches (`prefix` by default, `exact`, or `glob`).
- `-i` / `--ignore-case`: match `--only-stems` case-insensitively.
- `--target`: entry types to return (`files` by default, `dirs`, or `both`).
- `--follow-symlinks`: follow symlinked directories (with cycle protection).
- `--list-formats`, `--version`, `--help`: print info and exit.

### Python
```python
from filedetect import FileDetect, Formats

detector = FileDetect.find(
    path="path/to/dir",
    format=Formats.image | Formats.pdf, # or "image", [Formats.image, Formats.xml], None
    deep=-1, # 0 for root only, N > 0 for N levels, -1 for unlimited
    only_stems="page-*", # str or iterable of str
    stem_mode="glob", # "prefix" | "exact" | "glob"
    case_sensitive=False,
    target="files", # "files" | "dirs" | "both"
    follow_symlinks=False,
)
for path in detector: # sorted Paths
    print(path)
```

or

```python
from filedetect import FileDetect

detector = FileDetect(suffixes=[".png", ".tif"], deep=0)
detector.run("path/to/dir_a")
detector.run("path/to/dir_b")
print(sorted(detector.result))
```

## License

`filedetect` is distributed under the terms of the [AGPLv3](https://www.gnu.org/licenses/agpl-3.0.html) license.

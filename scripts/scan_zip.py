#!/usr/bin/env python3
"""只读列出zip内容和UTF-8 CSV记录数，不解压、不执行、不推定页面完成率。"""
import argparse
import csv
import io
import zipfile
from pathlib import PurePosixPath
from common import output, sha256


def scan(path, max_csv_bytes=8 * 1024 * 1024):
    members, ignored = [], []
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            name = info.filename
            parts = PurePosixPath(name.replace("\\", "/")).parts
            if info.is_dir():
                continue
            if "__MACOSX" in parts or PurePosixPath(name).name.startswith("._"):
                ignored.append(name)
                continue
            unsafe = name.startswith(("/", "\\")) or ".." in parts or (len(parts) > 0 and ":" in parts[0])
            row = {"name": name, "bytes": info.file_size, "compressed_bytes": info.compress_size,
                   "unsafe_extraction_path": unsafe}
            if name.lower().endswith(".csv"):
                if info.file_size > max_csv_bytes:
                    row["csv_analysis"] = "skipped_large_file"
                else:
                    try:
                        text = archive.read(info).decode("utf-8-sig")
                        records = list(csv.reader(io.StringIO(text)))
                        row.update(csv_header=records[0] if records else [],
                                   csv_data_rows=max(0, len(records) - 1))
                    except (UnicodeError, csv.Error, RuntimeError) as error:
                        row["csv_analysis"] = "unreadable: " + type(error).__name__
            members.append(row)
    return {"sha256": sha256(path), "members": members, "ignored_metadata": ignored,
            "extracted": False, "semantic_inventory": "not inferred; AI must read the source and classify scope"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip")
    parser.add_argument("--output")
    parser.add_argument("--max-csv-bytes", type=int, default=8 * 1024 * 1024)
    args = parser.parse_args()
    try:
        output(scan(args.zip, args.max_csv_bytes), args.output)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()

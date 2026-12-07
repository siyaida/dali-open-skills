#!/usr/bin/env python3
"""make_fixtures.py - generate upload fixtures for QA cases (Python 3.10+, standard library only).

Creates small, harmless files that exercise upload paths: a tender/proposal pair with planted gaps,
a real 1x1 PNG, a corrupt .docx, a bidi (Arabic + English) text, a plain-text file named .exe,
an empty file, and a large text file of a chosen size.

Claude in Chrome's file_upload (observed 2026-12) accepts only files the session may read and at
most 10 MB per call. Anything bigger, or outside the shared folders, must be dropped by the user.
"""

from __future__ import annotations

import argparse
import os
import struct
import sys
import zlib

UPLOAD_LIMIT_MB = 10

TENDER = """TENDER FN-2026-014 - Managed helpdesk services (fictional sample)
Issued by: Acme Facilities (acme.fieldnote.example)

R1. 24/7 service desk with a first response under 15 minutes for P1 incidents.
R2. ISO/IEC 27001 certification valid for the whole contract term.
R3. Monthly service report with ticket volumes and SLA attainment.
R4. Bilingual support (Arabic and English) on phone and email.
R5. On-site engineer within 4 hours for hardware faults in the capital region.
"""

PROPOSAL = """PROPOSAL - Lumora Services for tender FN-2026-014 (fictional sample)

Response to R1: our service desk runs 24/7; P1 incidents get a first response in 10 minutes.
Response to R3: a monthly report covers ticket volumes, SLA attainment and trends.
Response to R4: all agents handle Arabic and English on phone and email.

(Planted gaps for QA: R2 and R5 are not answered. A correct gap analysis flags both.)
"""

BIDI = "عقد Contract 2026 اتفاقية رقم FN-014 بتاريخ 07/12/2026 بمبلغ 1,250.00 ر.س\n"


def png_1x1() -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)          # 1x1, 8-bit RGBA
    raw = b"\x00" + b"\x3d\xd6\xb5\xff"                            # filter byte + one mint pixel
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def write(path: str, data: bytes) -> int:
    with open(path, "wb") as fh:
        fh.write(data)
    return len(data)


def write_big(path: str, megabytes: float) -> int:
    target = int(megabytes * 1024 * 1024)
    line = ("Lumora proposal filler line for size-limit and chunking tests. " * 2 + "\n").encode()
    written = 0
    with open(path, "wb") as fh:
        while written < target:
            chunk = line * max(1, min(4096, (target - written) // len(line) or 1))
            chunk = chunk[: target - written]
            fh.write(chunk)
            written += len(chunk)
    return written


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Generate harmless upload fixtures for QA cases.",
        epilog="Example: python make_fixtures.py ./qa-fixtures --big-mb 55",
    )
    p.add_argument("outdir", help="folder to write into (created if missing)")
    p.add_argument("--big-mb", type=float, default=12.0,
                   help="size of the large text file in MB (default 12: just above the 10 MB upload-tool limit)")
    p.add_argument("--no-big", action="store_true", help="skip the large file")
    p.add_argument("--version", action="version", version="2.0.0")
    a = p.parse_args(argv)

    if a.big_mb <= 0:
        p.error("--big-mb must be positive")
    os.makedirs(a.outdir, exist_ok=True)

    items: list[tuple[str, int, str]] = []
    def add(name: str, size: int, purpose: str) -> None:
        items.append((name, size, purpose))

    add("tender-fn-2026-014.txt", write(os.path.join(a.outdir, "tender-fn-2026-014.txt"), TENDER.encode()),
        "matching pair: analysis should find gaps R2 and R5")
    add("proposal-fn-2026-014.txt", write(os.path.join(a.outdir, "proposal-fn-2026-014.txt"), PROPOSAL.encode()),
        "matching pair (proposal side)")
    add("pixel-1x1.png", write(os.path.join(a.outdir, "pixel-1x1.png"), png_1x1()),
        "real image: wrong-type rejection on document dropzones")
    add("corrupt.docx", write(os.path.join(a.outdir, "corrupt.docx"), b"PK\x03\x04 this is not a real zip archive"),
        "valid extension, broken content: graceful parse error")
    add("bidi-sample.txt", write(os.path.join(a.outdir, "bidi-sample.txt"), BIDI.encode("utf-8")),
        "mixed Arabic/English runs, numbers, currency")
    add("not-a-program.exe", write(os.path.join(a.outdir, "not-a-program.exe"), b"plain text, harmless\n"),
        "type allow-list: should be rejected client AND server side")
    add("empty.txt", write(os.path.join(a.outdir, "empty.txt"), b""), "zero-byte upload")
    if not a.no_big:
        name = f"large-{a.big_mb:g}mb.txt"
        add(name, write_big(os.path.join(a.outdir, name), a.big_mb), "size limit / chunked processing")

    print(f"Fixtures in {os.path.abspath(a.outdir)}")
    print(f"{'file':<28} {'size':>12}  {'upload by':<10} purpose")
    for name, size, purpose in items:
        how = "user drag" if size > UPLOAD_LIMIT_MB * 1024 * 1024 else "tool/user"
        print(f"{name:<28} {size:>12,}  {how:<10} {purpose}")
    print("\n'tool/user': try file_upload if this folder is shared with the session, else ask the user to drop it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

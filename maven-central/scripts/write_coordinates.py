#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 INDUSTRIA DE DISENO TEXTIL S.A. (INDITEX S.A.)
# SPDX-License-Identifier: Apache-2.0
"""List the Maven coordinates of the bundle staged for Central.

The central-publishing plugin stages every uploaded module under
``target/central-staging/<groupPath>/<artifactId>/<version>/``. A module is
part of the bundle only when that directory holds its ``.pom``, so an
aggregator that was not uploaded never appears. Writes one sorted
``groupId:artifactId:version`` line per module.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import NoReturn


def fail(message: str) -> NoReturn:
    print(f"Coordinates failed: {message}", file=sys.stderr)
    raise SystemExit(1)


def collect_coordinates(staging: Path) -> list[str]:
    if not staging.is_dir():
        fail(f"staging directory does not exist: {staging}")
    coordinates: set[str] = set()
    for pom in staging.rglob("*.pom"):
        parts = pom.parent.relative_to(staging).parts
        # groupPath needs at least one segment, plus artifactId and version.
        if len(parts) < 3 or pom.name != f"{parts[-2]}-{parts[-1]}.pom":
            continue
        coordinates.add(f"{'.'.join(parts[:-2])}:{parts[-2]}:{parts[-1]}")
    if not coordinates:
        fail(f"no staged module pom found under {staging}")
    return sorted(coordinates)


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--staging-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    try:
        arguments = parser.parse_args(argv[1:])
    except SystemExit:
        fail("invalid arguments")
    coordinates = collect_coordinates(arguments.staging_dir)
    arguments.output.write_text("\n".join(coordinates) + "\n", encoding="utf-8")
    print(f"wrote {len(coordinates)} staged coordinates to {arguments.output}")


if __name__ == "__main__":
    main(sys.argv)

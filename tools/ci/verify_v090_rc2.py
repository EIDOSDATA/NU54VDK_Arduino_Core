#!/usr/bin/env python3
"""! @brief 고정한 제품 소스에서 공개 RC2·RC3 자산을 재현하고 파일별 해시를 검사합니다. """
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

from host_native_package import git, load_package


REPOSITORY = Path(__file__).resolve().parents[2]
EVIDENCE_DIR = REPOSITORY / "00_Docs/04_검증 기록/evidence"


def verify(product: Path, output: Path, candidate: str = "rc2") -> None:
    """! @brief 선택한 후보의 고정 소스와 자산 원장을 대조합니다. """
    versions = {"rc2": "0.9.0-rc.2", "rc3": "0.9.0-rc.3"}
    expected_version = versions[candidate]
    evidence = EVIDENCE_DIR / f"m41-v090-{candidate}-package.json"
    record = json.loads(evidence.read_bytes())
    if record["version"] != expected_version or record["release_tag"] != "v" + expected_version:
        raise ValueError("Release candidate does not match its evidence")
    version = record["version"]
    source = record["source_revision"]
    board = product / "board_package/NU54DK_Zephyr_DTS"
    for tree, revision in [(product, source), (board, record["board_revision"])]:
        if git(tree, "rev-parse", "HEAD") != revision:
            raise ValueError(f"{tree.name}: checkout revision differs from the release candidate evidence")
        if git(tree, "status", "--porcelain=v1", "--untracked-files=all"):
            raise ValueError(f"{tree.name}: expected a clean checkout")
    if output.exists() or output.is_relative_to(product):
        raise ValueError("Choose a new output directory outside the product checkout")

    ## @brief 제품 커밋의 패키저에 이번 후보만 임시 등록합니다.
    sys.dont_write_bytecode = True
    package = load_package(product)
    package.configure_release_candidates(package.RELEASE_CANDIDATE_VERSIONS + (version,))
    assets = package.build_package(product, output, version, source)
    package.validate_archive(assets["archive"], expected_version=version, expected_commit=source)
    index = package.generate_index(output, [version])
    package.validate_index(index, artifact_dir=output)

    expected = record["assets"]
    if {p.name for p in output.iterdir()} != set(expected):
        raise ValueError("Generated asset names differ from the release candidate evidence")
    for name, identity in expected.items():
        payload = (output / name).read_bytes()
        if len(payload) != identity["size"] or hashlib.sha256(payload).hexdigest() != identity["sha256"]:
            raise ValueError(f"{name}: generated size or SHA-256 differs from the release candidate evidence")
    print(f"Verified {len(expected)} release assets for v{version} at {source}.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", type=Path, help="Clean tagged checkout including the board submodule")
    parser.add_argument("output", type=Path, help="New output directory for the release assets")
    parser.add_argument("--candidate", choices=("rc2", "rc3"), default="rc2")
    args = parser.parse_args()
    try:
        verify(args.product.resolve(), args.output.resolve(), args.candidate)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

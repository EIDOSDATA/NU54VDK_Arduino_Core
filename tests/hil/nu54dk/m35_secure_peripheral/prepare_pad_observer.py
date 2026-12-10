#!/usr/bin/env python3
"""Prepare the secure pad observer in a scratch copy of the pinned sample."""

import argparse
import hashlib
from pathlib import Path
import shutil

SAMPLE = Path("nrf/samples/tfm/tfm_secure_peripheral")
PARTITION = Path("secure_peripheral_partition/secure_peripheral_partition.c")
PARTITION_SHA256 = "78b4e97cb485c8f7d7445040d52efe9416ee1fa7f12877f348aefea465e43ecb"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    sdk = args.sdk.resolve()
    scratch = args.scratch.resolve()
    if scratch.is_relative_to(sdk):
        parser.error("scratch must be outside the SDK")

    source = sdk / SAMPLE / PARTITION
    if hashlib.sha256(source.read_bytes()).hexdigest() != PARTITION_SHA256:
        parser.error("the Secure Peripheral partition differs from the pinned NCS 3.4.2 source")

    text = source.read_text()
    hooks = (
        ("static void send_msg(void)", '#include "pad_observer.h"\n\nstatic void send_msg(void)'),
        ("\tspim_send(msg_buf, msg_len);", "\tpad_observer_send(msg_buf, msg_len);"),
        ("\tspim_init(SCK_PIN, MOSI_PIN);", "\tspim_init(SCK_PIN, MOSI_PIN);\n\tpad_observer_init(SCK_PIN, MOSI_PIN);"),
    )
    for marker, replacement in hooks:
        if text.count(marker) != 1:
            parser.error(f"unexpected observer hook count for {marker!r}")
        text = text.replace(marker, replacement)

    shutil.copytree(sdk / SAMPLE, scratch)
    output = scratch / PARTITION
    output.write_text(text)
    shutil.copy2(Path(__file__).with_name("pad_observer.h"), output.parent)


if __name__ == "__main__":
    main()

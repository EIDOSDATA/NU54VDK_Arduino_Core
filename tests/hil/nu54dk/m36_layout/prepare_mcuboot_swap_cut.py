#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Prepare an instrumented copy of the pinned NCS 3.4.2 MCUboot module."""

import argparse
from hashlib import sha256
from pathlib import Path
import shutil

SWAP_OFFSET = Path('boot/bootutil/src/swap_offset.c')
PINNED = '35762a5728ad1c7906820766b3223d05e6e8d9b44fab355ac7c44861a16d78e1'

CUTOFF = '''        if (rc == 0 && idx == M36_CUT_SECTOR && bs->swap_type == BOOT_SWAP_TYPE_TEST &&
            !skip_primary && !skip_secondary) {
            uint32_t align = BOOT_WRITE_SZ(state);
            uint32_t address = flash_area_get_off(fap_pri) + boot_status_off(fap_pri) +
                               boot_status_internal_off(bs, align);

            BOOT_LOG_INF("M36 SWAP_CUT_READY sector=%d status_idx=%u phase=%u address=0x%x align=%u",
                         idx, (unsigned int)bs->idx, (unsigned int)bs->state, address, align);
            for (;;) {
                __asm__ volatile("wfe");
            }
        }
'''

RESUME = '''    if (bs->swap_type == BOOT_SWAP_TYPE_TEST &&
        bs->idx == M36_CUT_SECTOR + BOOT_STATUS_IDX_0 && bs->state == BOOT_STATUS_STATE_1) {
        /* USB 재열거 후에도 재개 지점을 UART로 포착할 수 있도록 기다립니다. */
        k_busy_wait(5000000);
        BOOT_LOG_INF("M36 SWAP_RESUMED sector=%u status_idx=%u phase=%u",
                     (unsigned int)M36_CUT_SECTOR, (unsigned int)bs->idx,
                     (unsigned int)bs->state);
    }
'''


def replace_one(text, before, after):
    if text.count(before) != 1:
        raise ValueError('the pinned MCUboot instrumentation point did not match exactly once')
    return text.replace(before, after)


def prepare(sdk, output):
    if output.is_relative_to(sdk) or output.name != 'mcuboot':
        raise ValueError('the scratch module must be named mcuboot and located outside the SDK')
    source = sdk / 'bootloader/mcuboot'
    original = (source / SWAP_OFFSET).read_bytes()
    if sha256(original).hexdigest() != PINNED:
        raise ValueError('swap_offset.c differs from the pinned NCS 3.4.2 source')

    text = original.decode()
    text = replace_one(text, '#include <stddef.h>\n',
                       '#include <stddef.h>\n#include <zephyr/kernel.h>\n')
    text = replace_one(text, '#ifdef MCUBOOT_SWAP_USING_OFFSET\n',
                       '#ifdef MCUBOOT_SWAP_USING_OFFSET\n\n#define M36_CUT_SECTOR 8\n')
    first, remaining = text.split('static void boot_swap_sectors_revert(', 1)
    point = '''        rc = boot_write_status(state, bs);
        bs->state = BOOT_STATUS_STATE_1;
'''
    first = replace_one(first, point, point.splitlines(keepends=True)[0] + CUTOFF +
                        '        bs->state = BOOT_STATUS_STATE_1;\n')
    text = first + 'static void boot_swap_sectors_revert(' + remaining
    point = '    BOOT_LOG_INF("Starting swap using offset algorithm.");\n'
    text = replace_one(text, point, point + '\n' + RESUME)
    shutil.copytree(source, output, ignore=shutil.ignore_patterns('.git'))
    (output / SWAP_OFFSET).write_text(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sdk', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        prepare(args.sdk.resolve(), args.output.resolve())
    except (OSError, ValueError) as error:
        parser.exit(1, f'M36 MCUboot source preparation failed: {error}\n')


if __name__ == '__main__':
    main()

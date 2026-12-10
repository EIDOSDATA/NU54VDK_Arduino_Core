#!/usr/bin/env python3
"""Prepare the M36 Nordic TF-M layout in a scratch SDK module."""

import argparse
from pathlib import Path
import shutil
import sys

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / 'tools/nu54-builder/src'))
from nu54_builder_impl.signed_update_layout import (
    BOOT_HOOK, PRIMARY, REGIONS, SECTOR, STAGING, prepare_platform, region_overlay, replace_once, size,
)


def prepare(sdk, scratch, trial, stage_cut=False, stage_valid_cut=False, confirm_cut=False, ble_update=False):
    if (stage_cut or stage_valid_cut or confirm_cut) and not trial:
        raise ValueError('a power-cut checkpoint requires an unconfirmed trial image')
    if ble_update and trial:
        raise ValueError('BLE staging is only available in the confirmed baseline fixture')
    if sum((stage_cut, stage_valid_cut, confirm_cut)) > 1:
        raise ValueError('select only one power-cut checkpoint')
    addresses = {
        'M36_TRIAL': int(trial),
        'M36_STAGE_CUT': int(stage_cut),
        'M36_STAGE_VALID_CUT': int(stage_valid_cut),
        'M36_CONFIRM_CUT': int(confirm_cut),
        'M36_BLE_UPDATE': int(ble_update),
        'M36_SECTOR_BYTES': SECTOR,
        'M36_TRAILER_BYTES': size(PRIMARY['trailer']),
        'M36_STAGE_PREFIX_BYTES': SECTOR,
        'M36_SETTINGS_START': REGIONS['storage_partition'][0],
        'M36_SETTINGS_SIZE': size(REGIONS['storage_partition']),
        'M36_SETTINGS_COPY': STAGING['settings_copy'][0],
        'M36_JOURNAL_A': STAGING['journal_a'][0],
        'M36_JOURNAL_B': STAGING['journal_b'][0],
        'M36_STORE_START': REGIONS['arduino_fs_partition'][0],
        'M36_STORE_END': REGIONS['storage_partition'][1],
        'M36_NS_START': PRIMARY['nonsecure'][0],
        'M36_PRIMARY_TRAILER': PRIMARY['trailer'][0],
        'M36_PRIMARY_END': PRIMARY['trailer'][1],
        'M36_SLOT1_START': REGIONS['slot1_partition'][0],
        'M36_SLOT1_END': REGIONS['slot1_partition'][1],
    }
    module = prepare_platform(sdk, scratch, addresses)

    shutil.copyfile(Path(__file__).with_name('secure_stage.h'), module / BOOT_HOOK.parent / 'secure_stage.h')
    if confirm_cut:
        shutil.copyfile(Path(__file__).with_name('confirm_request.h'),
                        module / BOOT_HOOK.parent / 'confirm_request.h')
    if ble_update:
        for header in ('secure_ble_update.h', 'ble_update_request.h'):
            shutil.copyfile(REPO / 'variants/nu54dk/signed_update' / header, module / BOOT_HOOK.parent / header)
    if confirm_cut or ble_update:
        with (module / 'secure_fw/CMakeLists.txt').open('a') as cmake:
            cmake.write('\ntarget_link_options(tfm_s PRIVATE "LINKER:--wrap=tfm_platform_hal_ioctl")\n')
    boot_hook = (module / BOOT_HOOK).read_text()
    boot_hook = replace_once(boot_hook, '#include "uart_stdout.h"',
                             '#include "uart_stdout.h"\n#include "secure_stage.h"')
    (module / BOOT_HOOK).write_text(replace_once(boot_hook, 'return TFM_HAL_SUCCESS;',
                                               'return m36_observe_stage();'))
    (scratch / 'nonsecure.overlay').write_text(region_overlay(trial))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sdk', type=Path)
    parser.add_argument('scratch', type=Path)
    parser.add_argument('--trial', action='store_true')
    checkpoint = parser.add_mutually_exclusive_group()
    checkpoint.add_argument('--stage-cut', action='store_true')
    checkpoint.add_argument('--stage-valid-cut', action='store_true')
    checkpoint.add_argument('--confirm-cut', action='store_true')
    checkpoint.add_argument('--ble-update', action='store_true')
    args = parser.parse_args()
    try:
        prepare(args.sdk.resolve(), args.scratch.resolve(), args.trial,
                args.stage_cut, args.stage_valid_cut, args.confirm_cut, args.ble_update)
    except (ValueError, OSError) as error:
        parser.exit(1, f'M36 TF-M source preparation failed: {error}\n')


if __name__ == '__main__':
    main()

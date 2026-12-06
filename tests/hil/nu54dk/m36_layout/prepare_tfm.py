#!/usr/bin/env python3
"""Prepare the M36 Nordic TF-M layout in a scratch SDK module."""

import argparse
from hashlib import sha256
from pathlib import Path
import re
import shutil

from validate_layout import PRIMARY, REGIONS, SECTOR, STAGING, size


PLATFORM = Path('platform/ext/target/nordic_nrf')
PARTITION = PLATFORM / 'common/nrf54l15/partition'
LAYOUT = PARTITION / 'flash_layout.h'
REGION = PARTITION / 'region_defs.h'
TARGET = PLATFORM / 'common/core/target_cfg_54l.c'
BOOT_HOOK = PLATFORM / 'common/core/tfm_hal_platform_common.c'
PINNED = {
    LAYOUT: '3a3429ced8916ea05bc79eacb89a802d10ca21c287a513de5704dfd82c988872',
    REGION: '0db6eb6229629eb2dbe7fe809591d885d0e96e141ab90179de74cc3b5b7d6f6c',
    TARGET: 'd03fe000a75837a088bcb86d6f6616fcbefcd0d848d1a76eb966edb0a4274527',
    BOOT_HOOK: '6a15d51f094639c8b49955e2b789a9387d3774bd014f395c19c5504aef18e462',
}


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'unexpected source context: {old!r}')
    return text.replace(old, new)


def region_overlay(trial):
    parts = {
        'tfm_ps_partition': REGIONS['tfm_ps_partition'],
        'tfm_its_partition': REGIONS['tfm_its_partition'],
        'tfm_otp_partition': REGIONS['tfm_otp_partition'],
        'slot0_partition': PRIMARY['secure'],
        'slot0_ns_partition': PRIMARY['nonsecure'],
        'arduino_fs_partition': REGIONS['arduino_fs_partition'],
        'storage_partition': REGIONS['storage_partition'],
    }
    nodes = ''.join(f'''
        {label}: partition@{start:x} {{
            compatible = "zephyr,mapped-partition";
            label = "{label}";
            reg = <0x{start:x} 0x{end-start:x}>;
        }};
''' for label, (start, end) in parts.items())
    status = 'okay' if trial else 'disabled'
    return '''/ {
    chosen { zephyr,code-partition = &slot0_ns_partition; };
    m36_trial: m36-trial { status = "''' + status + '''"; };
};
&cpuapp_rram {
    /delete-node/ partitions;
    partitions {
        #address-cells = <1>;
        #size-cells = <1>;
        ranges;
''' + nodes + '    };\n};\n'


def prepare(sdk, scratch, trial, stage_cut=False, stage_valid_cut=False, confirm_cut=False, ble_update=False):
    source = sdk / 'modules/tee/tf-m/trusted-firmware-m'
    if (stage_cut or stage_valid_cut or confirm_cut) and not trial:
        raise ValueError('a power-cut checkpoint requires an unconfirmed trial image')
    if ble_update and trial:
        raise ValueError('BLE staging is only available in the confirmed baseline fixture')
    if sum((stage_cut, stage_valid_cut, confirm_cut)) > 1:
        raise ValueError('select only one power-cut checkpoint')
    if scratch.is_relative_to(sdk):
        raise ValueError('scratch must be outside the SDK')
    for file, digest in PINNED.items():
        if sha256((source / file).read_bytes()).hexdigest() != digest:
            raise ValueError(f'{file} differs from the pinned NCS 3.4.2 source')

    module = scratch / 'trusted-firmware-m'
    shutil.copytree(source, module, ignore=shutil.ignore_patterns('.git'))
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
    defines = '#pragma once\n' + ''.join(f'#define {name} 0x{value:x}U\n'
                                        for name, value in addresses.items())
    (module / TARGET.parent / 'm36_addresses.h').write_text(defines)

    layout = (module / LAYOUT).read_text()
    macros = {
        'FLASH_S_PARTITION_SIZE': size(PRIMARY['secure']),
        'FLASH_NS_PARTITION_SIZE': size(PRIMARY['nonsecure']),
        'SECURE_STORAGE_PARTITIONS_START': REGIONS['tfm_ps_partition'][0],
        'SECURE_IMAGE_OFFSET': PRIMARY['secure'][0],
        'NON_SECURE_IMAGE_OFFSET': PRIMARY['nonsecure'][0],
        'NRF_FLASH_NS_STORAGE_AREA_SIZE': size(REGIONS['storage_partition']),
    }
    for name, value in macros.items():
        layout, count = re.subn(rf'^#define {name}\s+.*$', f'#define {name} (0x{value:x})',
                                layout, flags=re.M)
        if count != 1:
            raise ValueError(f'unexpected macro count for {name}')
    (module / LAYOUT).write_text(layout)
    regions = (module / REGION).read_text()
    (module / REGION).write_text(replace_once(regions,
        'NS_ROM_ALIAS(SECURE_STORAGE_PARTITIONS_END)', 'NS_ROM_ALIAS(NON_SECURE_IMAGE_OFFSET)'))

    target = (module / TARGET).read_text()
    # TF-M must keep the trailer, update slot and migration staging Secure.
    target = '#include "m36_addresses.h"\n' + target
    begin = target.index('\t/* Configures SAU regions to be non-secure */')
    end = target.index('\t/* Configures veneers region', begin)
    target = target[:begin] + '''    SAU->RNR = 0;
    SAU->RBAR = NS_CODE_START & SAU_RBAR_BADDR_Msk;
    SAU->RLAR = (NS_CODE_LIMIT & SAU_RLAR_LADDR_Msk) | SAU_RLAR_ENABLE_Msk;

    SAU->RNR = 1;
    SAU->RBAR = M36_STORE_START & SAU_RBAR_BADDR_Msk;
    /* The four-region SAU shares this range with FICR. MPC restricts physical access. */
    SAU->RLAR = ((NRF_UICR_S_BASE - 1U) & SAU_RLAR_LADDR_Msk) | SAU_RLAR_ENABLE_Msk;

''' + target[end:]
    target = replace_once(target, 'override.endaddr = NRF_UICR_S_BASE;', '''override.endaddr = NS_CODE_LIMIT + 1U;
		override.permmask |= MPC_OVERRIDE_PERM_WRITE_Msk;''')
    marker = '\t/* Configure the non-secure partition of the volatile memory */'
    target = replace_once(target, marker, '''    /* Expose the existing user data without granting execution. */
    {
        struct mpc_region_override override;
        init_mpc_region_override(&override);
        override.start_address = M36_STORE_START;
        override.endaddr = M36_STORE_END;
        override.permmask |= MPC_OVERRIDE_PERM_EXECUTE_Msk;
        override.index = index++;
        mpc_configure_override(NRF_MPC00, &override);
    }
    {
        struct mpc_region_override override;
        init_mpc_region_override(&override);
        override.start_address = NRF_FICR_NS_BASE;
        override.endaddr = NRF_UICR_S_BASE;
        override.index = index++;
        mpc_configure_override(NRF_MPC00, &override);
    }
''' + marker)
    (module / TARGET).write_text(target)

    shutil.copyfile(Path(__file__).with_name('secure_stage.h'), module / BOOT_HOOK.parent / 'secure_stage.h')
    if confirm_cut:
        shutil.copyfile(Path(__file__).with_name('confirm_request.h'),
                        module / BOOT_HOOK.parent / 'confirm_request.h')
    if ble_update:
        for header in ('secure_ble_update.h', 'ble_update_request.h'):
            shutil.copyfile(Path(__file__).with_name(header), module / BOOT_HOOK.parent / header)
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

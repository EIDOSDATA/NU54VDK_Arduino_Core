#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Send an aligned image to the bonded M36 BLE fixture."""

import argparse
import asyncio
from hashlib import sha256
import importlib.metadata
import json
from pathlib import Path
import struct
import sys

from bleak import BleakClient, BleakScanner
from bleak.exc import BleakGATTProtocolError

IMAGE_MARKER = 'fc93a761-cafd-480f-b6a7-8e4843156802'
UPDATE_SERVICE = 'fc93a761-cafd-480f-b6a7-8e4843156811'
UPDATE_CHARACTERISTIC = 'fc93a761-cafd-480f-b6a7-8e4843156812'
MAX_CHUNK = 232
BEGIN, WRITE, ARM, REBOOT = range(1, 5)


async def read_marker(client):
    for attempt in range(4):
        try:
            return bytes(await client.read_gatt_char(IMAGE_MARKER))
        except BleakGATTProtocolError as error:
            if error.code not in (5, 15) or attempt == 3:
                raise
            await asyncio.sleep(0.4)
    raise RuntimeError('Unable to read the fixture marker')


def record(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


async def transfer(peer, image, stop_after, checkpoint):
    def expected(candidate, advertisement):
        return candidate.address.lower() == peer and UPDATE_SERVICE in advertisement.service_uuids

    device = await BleakScanner.find_device_by_filter(
        expected, timeout=25, service_uuids=[UPDATE_SERVICE], cb={'use_bdaddr': False},
    )
    if device is None:
        raise RuntimeError('The existing bonded M36 update fixture did not advertise')

    disconnected = asyncio.Event()
    async with BleakClient(device, timeout=15, disconnected_callback=lambda _: disconnected.set()) as client:
        marker = await read_marker(client)
        if marker != b'm36-baseline' or client.services.get_characteristic(UPDATE_CHARACTERISTIC) is None:
            raise RuntimeError('The protected GATT database is not the M36 baseline update fixture')

        async def send(opcode, argument=0, payload=b''):
            packet = struct.pack('<II', opcode, argument) + payload
            await client.write_gatt_char(UPDATE_CHARACTERISTIC, packet, response=True)

        chunk_size = min(MAX_CHUNK, client.mtu_size - 11) // 4 * 4
        if chunk_size < 4:
            raise RuntimeError('The BLE MTU is too small for update records')
        limit = stop_after if stop_after is not None else len(image)
        await send(BEGIN, len(image))
        for offset in range(0, limit, chunk_size):
            await send(WRITE, offset, image[offset:min(offset+chunk_size, limit)])
            if offset and offset % (128*chunk_size) == 0:
                print(f'M36 BLE ACKNOWLEDGED {offset} / {limit}', file=sys.stderr, flush=True)

        report = {
            'marker': marker.decode(),
            'peer_sha256': sha256(peer.encode()).hexdigest(),
            'bleak': importlib.metadata.version('bleak'),
            'declared_bytes': len(image),
            'first_write_offset': 0,
            'acknowledged_bytes': limit,
            'chunk_bytes': chunk_size,
            'acknowledged_sha256': sha256(image[:limit]).hexdigest(),
            'begin_confirmed': True,
            'armed': stop_after is None,
        }
        if stop_after is not None:
            await client.disconnect()
            report['client_disconnected_intentionally'] = not client.is_connected
        else:
            await send(ARM)
            record(checkpoint, report)
            command = await asyncio.to_thread(sys.stdin.readline)
            if command.strip() != 'reboot':
                raise RuntimeError('The observer ended the session before reboot')
            await send(REBOOT)
            await asyncio.wait_for(disconnected.wait(), timeout=12)
            report['reboot_command_acknowledged'] = True
            report['disconnected_after_reboot_command'] = True
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--peer-file', type=Path, required=True)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--checkpoint', type=Path, required=True)
    parser.add_argument('--stop-after', type=int)
    args = parser.parse_args()
    peer = args.peer_file.read_text().strip().lower()
    image = args.image.read_bytes()
    if not peer or len(image) < 4096 or len(image) % 4:
        parser.error('The image must be aligned to 4 bytes and the bonded peer must be specified')
    if args.stop_after is not None and (
        not 0 < args.stop_after < len(image) or args.stop_after % 4
    ):
        parser.error('--stop-after must be an aligned prefix shorter than the image')
    try:
        report = asyncio.run(transfer(peer, image, args.stop_after, args.checkpoint))
    except Exception as error:
        parser.exit(1, f'{type(error).__name__}: {str(error).replace(peer, "[peer]")}\n')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Test NUS echo on the Mac while the second Nordic DK transmits radio challenges."""

import argparse
import asyncio
import hashlib
import importlib.metadata
import json
import re
import secrets
import sys
import time
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

import serial
from bleak import BleakClient, BleakScanner

NUS = '6e400001-b5a3-f393-e0a9-e50e24dcca9e'
RX = '6e400002-b5a3-f393-e0a9-e50e24dcca9e'
TX = '6e400003-b5a3-f393-e0a9-e50e24dcca9e'


class Uart:
    def __init__(self, handle, name, events, start):
        self.handle = handle
        self.name = name
        self.events = events
        self.start = start
        self.buffer = bytearray()
        handle.reset_input_buffer()

    def log(self, direction, text):
        self.events.append({'t_ms': round((time.monotonic() - self.start) * 1000),
                            'uart': self.name, direction: text})

    async def expect(self, prefix, timeout=8):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.buffer.extend(self.handle.read(self.handle.in_waiting))
            while b'\n' in self.buffer:
                data, _, self.buffer = self.buffer.partition(b'\n')
                line = data.decode('ascii', errors='replace').strip()
                if line.startswith('M39 '):
                    self.log('rx', line)
                if line.startswith('M39 COEX ECHO_ERROR') or line == 'M39 BAD_COMMAND':
                    raise RuntimeError(line)
                if line.startswith(prefix):
                    return line
            await asyncio.sleep(0.01)
        raise TimeoutError(f'{self.name}: waiting for {prefix}')

    async def command(self, command, prefix, expected=None):
        self.log('tx', command)
        self.handle.write((command + '\n').encode('ascii'))
        line = await self.expect(prefix)
        if expected is not None and line != expected:
            raise RuntimeError(f'{self.name}: expected {expected}, received {line}')
        return line

    async def stats(self):
        line = await self.command('STATS', 'M39 STATS ')
        return {key: int(value) for key, value in
                (item.split('=') for item in line.split()[2:])}

    async def wait_idle(self):
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            stats = await self.stats()
            if not stats['busy']:
                return stats
            await asyncio.sleep(0.05)
        raise TimeoutError('Peer radio stayed busy after sending')


async def challenge(client, notifications, payload, exchanges, start):
    evidence = {'tx_hex': payload.hex(), 'write_ms': round((time.monotonic() - start) * 1000)}
    exchanges.append(evidence)
    await asyncio.wait_for(client.write_gatt_char(RX, payload, response=True), timeout=8)
    echo = await asyncio.wait_for(notifications.get(), timeout=8)
    evidence.update(rx_hex=echo.hex(), notify_ms=round((time.monotonic() - start) * 1000))
    if echo != payload:
        raise RuntimeError('NUS notification payload mismatch')


async def run(args, report):
    start = time.monotonic()
    name = f'NU54-M39-{args.protocol}'
    channel = 20 if args.protocol == '154' else 40
    report['advertised_name'] = name
    report['radio_config'] = {'channel': channel, 'pipe': 0} if args.protocol == 'ESB' else {
        'channel': channel, 'pan_id': 20053, 'peer_address': 1, 'dut_address': 2}
    with ExitStack() as stack:
        def open_uart(path, label):
            handle = stack.enter_context(serial.Serial(path, 115200, timeout=0, write_timeout=2))
            return Uart(handle, label, report['uart_events'], start)

        peer = open_uart(args.peer_port, 'peer')
        dut = open_uart(args.dut_port, 'dut')
        await peer.command('HELLO', 'M39 HELLO ', f'M39 HELLO {args.protocol}')
        await dut.command('B', 'M39 COEX BLE ', 'M39 COEX BLE 1 monitor=1')
        cleanup = [(dut, 'E', 'M39 COEX END monitor=', 'M39 COEX END monitor=1')]
        try:
            await dut.command('R', 'M39 COEX START ', 'M39 COEX START 1')
            cleanup.append((dut, 'S', 'M39 COEX STOP ', 'M39 COEX STOP 1'))
            device = await BleakScanner.find_device_by_filter(
                lambda _, adv: adv.local_name == name and NUS in adv.service_uuids,
                service_uuids=[NUS], timeout=25)
            if device is None:
                raise RuntimeError('DUT name and NUS service not found')
            report['ble_peer_sha256'] = hashlib.sha256(device.address.encode()).hexdigest()
            notifications = asyncio.Queue()
            disconnected = asyncio.Event()
            async with BleakClient(device, timeout=15, disconnected_callback=lambda _: disconnected.set()) as client:
                if client.services.get_characteristic(TX) is None or client.services.get_characteristic(RX) is None:
                    raise RuntimeError('NUS characteristics missing')
                await client.start_notify(TX, lambda _, value: notifications.put_nowait(bytes(value)))
                await peer.command(f'BEGIN TX {channel} 20053 1 2 0', 'M39 BEGIN ', 'M39 BEGIN 1')
                cleanup.append((peer, 'STOP', 'M39 STOP ', 'M39 STOP 1'))
                before = await peer.stats()
                report['peer_before'] = before
                for i in range(3):
                    if i == 2:
                        await dut.command('?', 'M39 COEX STATS ')
                        await dut.command('S', 'M39 COEX STOP ', 'M39 COEX STOP 1')
                        paused = report['ble_while_radio_stopped'] = []
                        await challenge(client, notifications, ('P' + secrets.token_hex(5) + '\n').encode(), paused, start)
                        await dut.command('R', 'M39 COEX START ', 'M39 COEX START 1')
                    # NUS challenges bracket the radio transfer on the same BLE connection.
                    nonce = secrets.token_hex(5)
                    sequence = secrets.randbelow(1 << 24)
                    token = 'R' + nonce
                    sample = {'sequence': sequence, 'radio_payload_hex': token.encode().hex(),
                              'after_radio_restart': i == 2, 'ble': []}
                    report['samples'].append(sample)
                    await challenge(client, notifications, f'A{nonce}\n'.encode(), sample['ble'], start)
                    await peer.command(f'SEND {sequence} {token}', 'M39 SEND ', 'M39 SEND 1')
                    line = await dut.expect(f'M39 COEX RX {sequence} ')
                    if line != f'M39 COEX RX {sequence} 1 0 1 {token.encode().hex()}':
                        raise RuntimeError(f'DUT radio content, hash, duplicate or BLE link mismatch: {line}')
                    await challenge(client, notifications, f'B{nonce}\n'.encode(), sample['ble'], start)
                    if not client.is_connected or disconnected.is_set():
                        raise RuntimeError('BLE link lost during radio transfer')
                    sample['peer_after'] = await peer.wait_idle()
                    if (sample['peer_after']['ack'] - before['ack'] != i + 1
                            or sample['peer_after']['failed'] != before['failed']):
                        raise RuntimeError('Peer did not ACK the expected number of radio frames')
                await dut.command('?', 'M39 COEX STATS ')
                while cleanup:
                    port, *command = cleanup[-1]
                    await port.command(*command)
                    cleanup.pop()
                await asyncio.wait_for(disconnected.wait(), timeout=8)
                report['dut_end_disconnected_mac'] = True
        except Exception:
            for port, command, prefix in [(peer, 'STATS', 'M39 STATS '), (dut, '?', 'M39 COEX STATS ')]:
                try:
                    await port.command(command, prefix)
                except Exception as error:
                    report.setdefault('diagnostic_errors', []).append(f'{port.name}: {type(error).__name__}')
            raise
        finally:
            # Preserve the first error while attempting to release every started role.
            if cleanup:
                for port, *command in reversed(cleanup):
                    try:
                        await port.command(*command)
                    except Exception as error:
                        report.setdefault('cleanup_errors', []).append(
                            f'{port.name} {command[0]}: {type(error).__name__}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('protocol', choices=['154', 'ESB'])
    parser.add_argument('--dut-port', required=True)
    parser.add_argument('--peer-port', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.dut_port == args.peer_port:
        parser.error('DUT and peer must use separate UARTs')
    report = {'protocol': args.protocol, 'status': 'FAIL', 'observed_utc': datetime.now(timezone.utc).isoformat(),
              'bleak': importlib.metadata.version('bleak'), 'uart_events': [], 'samples': []}
    try:
        asyncio.run(run(args, report))
        report['status'] = 'PASS'
    except Exception as error:
        reason = str(error).replace(args.peer_port, '[peer UART]').replace(args.dut_port, '[DUT UART]')
        report['error'] = type(error).__name__ + ': ' + re.sub(
            r'(?i)\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b', '[UUID]', reason)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f"{args.protocol} {report['status']} {report.get('error', '')}", flush=True)
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())

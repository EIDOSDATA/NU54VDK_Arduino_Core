# SPDX-License-Identifier: MIT
"""Drive the M36 MCUboot console SMP transport over an open UART."""

from hashlib import sha256
import struct
import time

import cbor2
from smp import packet

from validate_layout import PRIMARY, REGIONS, SECTOR, size


HEADER = struct.Struct('>BBHHBB')
READ, WRITE = 0, 2
OS, IMAGE = 0, 1
STATE, UPLOAD, SLOT_INFO = 0, 1, 6
RESET = 5
SECONDARY = 2
CHUNK_BYTES = 512
MAX_IMAGE_BYTES = size(REGIONS['slot1_partition']) - SECTOR - size(PRIMARY['trailer'])


class SerialRecovery:
    """Send one request at a time and match its SMP response."""

    def __init__(self, uart):
        self.uart = uart
        self.sequence = 0
        self.slots = None

    def request(self, operation, group, command, payload, timeout=4.0):
        sequence = self.sequence
        self.sequence = (sequence + 1) % 256
        body = cbor2.dumps(payload)
        message = HEADER.pack(operation, 0, len(body), group, sequence, command) + body
        self.uart.write(b''.join(packet.encode(message)))
        self.uart.flush()

        deadline = time.monotonic() + timeout
        decoder = None
        line = bytearray()
        while time.monotonic() < deadline:
            fragment = self.uart.readline(256)
            if not fragment:
                time.sleep(0.002)
                continue
            line.extend(fragment)
            if not fragment.endswith(b'\n') and len(line) <= 256:
                continue
            if line.startswith(packet.START_DELIMITER):
                decoder = packet.decode()
                next(decoder)
            if decoder is not None and line.startswith((packet.START_DELIMITER, packet.CONTINUE_DELIMITER)):
                try:
                    decoder.send(bytes(line))
                except StopIteration as assembled:
                    response = assembled.value
                    header = HEADER.unpack_from(response)
                    data = response[HEADER.size:]
                    if header == (operation + 1, 0, len(data), group, sequence, command):
                        value = cbor2.loads(data)
                        if isinstance(value, dict):
                            return value
                        raise RuntimeError('MCUboot SMP returned a non-map response')
                    decoder = None
            line.clear()
        raise TimeoutError(f'MCUboot SMP response timed out for group {group}, command {command}')

    def identify(self, timeout=0.6):
        result = self.request(READ, IMAGE, SLOT_INFO, {}, timeout)
        images = result.get('images', [])
        if len(images) != 1 or images[0].get('image') != 0:
            raise RuntimeError(f'Unexpected MCUboot image layout: {result!r}')
        regions = ('slot0_partition', 'slot1_partition')
        slots = {(slot['slot'], slot.get('upload_image_id'), slot.get('size'))
                 for slot in images[0].get('slots', [])}
        expected = {(index, index + 1, size(REGIONS[name])) for index, name in enumerate(regions)}
        if slots != expected:
            raise RuntimeError(f'Unexpected MCUboot slot map: {result!r}')
        self.slots = result
        return result

    def upload(self, image, *, stop_after=None, progress=lambda offset: None):
        if self.slots is None:
            raise RuntimeError('Identify the M36 slot map before uploading')
        if len(image) < SECTOR or len(image) > MAX_IMAGE_BYTES or len(image) % 4:
            raise ValueError('The signed image must fit the aligned M36 secondary payload area')
        if stop_after is not None and (not 0 < stop_after < len(image) or stop_after % 4):
            raise ValueError('The interruption point must be an aligned prefix of the image')

        limit = len(image) if stop_after is None else stop_after
        chunks = 0
        for offset in range(0, limit, CHUNK_BYTES):
            data = image[offset:offset + min(CHUNK_BYTES, limit - offset)]
            body = {'off': offset, 'data': data}
            if offset == 0:
                body.update(image=SECONDARY, len=len(image))
            reply = self.request(WRITE, IMAGE, UPLOAD, body, 15.0 if offset == 0 else 4.0)
            next_offset = offset + len(data)
            if reply.get('rc') != 0 or reply.get('off') != next_offset:
                raise RuntimeError(f'MCUboot rejected UART image data at offset {offset}: {reply!r}')
            chunks += 1
            if chunks % 64 == 0:
                progress(next_offset)
        return {'upload_image_id': SECONDARY, 'first_write_offset': 0, 'declared_bytes': len(image),
                'acknowledged_bytes': limit, 'acknowledged_sha256': sha256(image[:limit]).hexdigest(),
                'chunk_bytes': CHUNK_BYTES, 'acknowledged_chunks': chunks}

    def image_state(self):
        return self.request(READ, IMAGE, STATE, {})

    def request_trial(self, signed_hash):
        if self.slots is None or len(signed_hash) != 32:
            raise ValueError('A verified slot map and signed image SHA-256 are required')
        return self.request(WRITE, IMAGE, STATE, {'hash': signed_hash, 'confirm': False})

    def reset(self):
        response = self.request(WRITE, OS, RESET, {})
        if response != {'rc': 0}:
            raise RuntimeError(f'MCUboot rejected UART reset: {response!r}')
        return response

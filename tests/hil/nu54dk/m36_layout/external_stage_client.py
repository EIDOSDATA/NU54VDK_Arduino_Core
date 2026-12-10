# SPDX-License-Identifier: MIT
"""Transfer fixture images to the external NOR using the guarded SWD session."""

from hashlib import sha256
from pathlib import Path
import re
import struct
import subprocess
import time

from validate_layout import PRIMARY, REGIONS, SECTOR, size


READY = 0x4D333658
NOR_OFFSET = 0x700000
NOR_SLOT_SIZE = size(REGIONS['slot1_partition'])
MAX_IMAGE_BYTES = NOR_SLOT_SIZE - SECTOR - size(PRIMARY['trailer'])
OFFSET_READY, OFFSET_COMMAND, OFFSET_ARGS, OFFSET_STATUS = 0, 4, 8, 16
OFFSET_GEOMETRY, OFFSET_RECEIVED, OFFSET_DATA = 20, 40, 48
BLANK, BEGIN, WRITE, READ, TRIAL, CLEAR, BOOT = range(1, 8)


def mailbox_address(elf: Path, nm: Path):
    listing = subprocess.check_output([nm, '-S', '--defined-only', elf], text=True)
    matches = re.findall(r'^([0-9a-f]+) ([0-9a-f]+) [bB] m36_external_mailbox$', listing, re.M)
    if len(matches) != 1:
        raise RuntimeError('The MCUboot ELF must define exactly one M36 external mailbox')
    address, length = (int(part, 16) for part in matches[0])
    if not 0x20000000 <= address < 0x20040000 or address % 4 or length != OFFSET_DATA + SECTOR:
        raise RuntimeError('The M36 mailbox does not match the expected SRAM layout')
    return address


class ExternalStage:
    """Send mailbox requests to the bootloader hook while the DK is running."""

    def __init__(self, target, address):
        self.target = target
        self.address = address
        self.identified = False

    def identify(self):
        deadline = time.monotonic() + 5
        while self.target.read32(self.address + OFFSET_READY) != READY:
            if time.monotonic() >= deadline:
                raise TimeoutError('The MCUboot SPI NOR fixture did not become ready')
            time.sleep(0.025)
        values = self.target.read_memory_block32(self.address + OFFSET_GEOMETRY, 5)
        jedec, offset, length, sector, alignment = values
        if values != [0xC22817, NOR_OFFSET, NOR_SLOT_SIZE, SECTOR, 1]:
            raise RuntimeError(f'Unexpected SPI NOR identity or geometry: {values!r}')
        self.identified = True
        return {'jedec': f'{jedec:06x}', 'slot_offset': hex(offset), 'slot_bytes': length,
                'sector_bytes': sector, 'write_alignment_bytes': alignment}

    def _request(self, command, *, offset=0, length=0, data=b''):
        if not self.identified or self.target.read32(self.address + OFFSET_READY) != READY:
            raise RuntimeError('The external stage is not active')
        if self.target.read32(self.address + OFFSET_COMMAND) != 0:
            raise RuntimeError('An external stage command is still running')
        if data:
            padded = data.ljust((len(data) + 3) & ~3, b'\xff')
            words = struct.unpack(f'<{len(padded) // 4}I', padded)
            self.target.write_memory_block32(self.address + OFFSET_DATA, words)
        self.target.write_memory_block32(self.address + OFFSET_ARGS, [offset, length])
        self.target.write32(self.address + OFFSET_COMMAND, command)
        deadline = time.monotonic() + 25
        while self.target.read32(self.address + OFFSET_COMMAND) != 0:
            if time.monotonic() >= deadline:
                raise TimeoutError(f'The SPI NOR fixture did not acknowledge command {command}')
            time.sleep(0.01)
        status = self.target.read32(self.address + OFFSET_STATUS)
        return status - 2**32 if status >= 2**31 else status

    def _expect_ok(self, command, **kwargs):
        status = self._request(command, **kwargs)
        if status != 0:
            raise RuntimeError(f'The SPI NOR fixture rejected command {command} with {status}')

    def require_blank(self):
        self._expect_ok(BLANK)

    def clear(self):
        self._expect_ok(CLEAR)

    def release(self):
        self._expect_ok(BOOT)
        self.identified = False

    def request_trial(self):
        return self._request(TRIAL)

    def upload(self, image, *, stop_after=None, progress=lambda offset: None):
        if not SECTOR <= len(image) <= MAX_IMAGE_BYTES:
            raise ValueError('The image must fit the external secondary payload area')
        if stop_after is not None and not 0 < stop_after < len(image):
            raise ValueError('The interruption point must be a strict prefix of the image')
        limit = len(image) if stop_after is None else stop_after
        self._expect_ok(BEGIN, length=len(image))
        chunks = 0
        for offset in range(0, limit, SECTOR):
            data = image[offset:min(offset + SECTOR, limit)]
            self._expect_ok(WRITE, offset=offset, length=len(data), data=data)
            next_offset = self.target.read32(self.address + OFFSET_RECEIVED)
            if next_offset != offset + len(data):
                raise RuntimeError(f'Unexpected SPI NOR receipt at offset {offset}: {next_offset}')
            chunks += 1
            if chunks % 8 == 0:
                progress(next_offset)
        return {'first_write_offset': 0, 'declared_bytes': len(image), 'acknowledged_bytes': limit,
                'acknowledged_sha256': sha256(image[:limit]).hexdigest(), 'block_bytes': SECTOR,
                'acknowledged_blocks': chunks}

    def read(self, offset, length):
        if not 0 <= offset < offset + length <= NOR_SLOT_SIZE:
            raise ValueError('SPI NOR reads are limited to the fixture slot')
        result = bytearray()
        for relative in range(offset, offset + length, SECTOR):
            amount = min(SECTOR, offset + length - relative)
            self._expect_ok(READ, offset=relative, length=amount)
            words = self.target.read_memory_block32(self.address + OFFSET_DATA, (amount + 3) // 4)
            result.extend(struct.pack(f'<{len(words)}I', *words)[:amount])
        return bytes(result)

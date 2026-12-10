/* SPDX-License-Identifier: MIT */

#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "bd/lfs_rambd.h"

#define BLOCK_SIZE 4096U
#define BLOCK_COUNT 8U
#define FILE_SIZE 4321U

static uint8_t disk[BLOCK_SIZE * BLOCK_COUNT];
static uint8_t payload[FILE_SIZE];

int main(void)
{
    lfs_rambd_t device;
    lfs_t lfs;
    lfs_file_t file;
    const struct lfs_rambd_config ram = {
        .read_size = 16,
        .prog_size = 16,
        .erase_size = BLOCK_SIZE,
        .erase_count = BLOCK_COUNT,
        .buffer = disk,
    };
    const struct lfs_config config = {
        .context = &device,
        .read = lfs_rambd_read,
        .prog = lfs_rambd_prog,
        .erase = lfs_rambd_erase,
        .sync = lfs_rambd_sync,
        .read_size = ram.read_size,
        .prog_size = ram.prog_size,
        .block_size = BLOCK_SIZE,
        .block_count = BLOCK_COUNT,
        .cache_size = 64,
        .lookahead_size = 32,
        .block_cycles = 512,
    };

    memset(disk, 0xff, sizeof(disk));
    for (size_t i = 0; i < sizeof(payload); ++i)
    {
        payload[i] = (uint8_t)(i * 37U + (i >> 8) * 13U + 0x5aU);
    }
    if (lfs_rambd_create(&config, &ram) != 0 || lfs_format(&lfs, &config) != 0 ||
        lfs_mount(&lfs, &config) != 0 ||
        lfs_file_open(&lfs, &file, "retained.bin", LFS_O_WRONLY | LFS_O_CREAT | LFS_O_EXCL) != 0 ||
        lfs_file_write(&lfs, &file, payload, sizeof(payload)) != sizeof(payload) ||
        lfs_file_close(&lfs, &file) != 0 || lfs_unmount(&lfs) != 0 ||
        lfs_rambd_destroy(&config) != 0 || fwrite(disk, 1, sizeof(disk), stdout) != sizeof(disk) ||
        fflush(stdout) != 0)
    {
        fputs("Could not create the M36 LittleFS fixture\n", stderr);
        return 1;
    }
    return 0;
}

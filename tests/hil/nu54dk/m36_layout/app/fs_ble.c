/** @file @brief LittleFS 파일과 기존 L4 본딩으로만 읽을 수 있는 시험 GATT를 확인합니다.
 * SPDX-License-Identifier: MIT
 */

#include <errno.h>
#include <psa/crypto.h>
#include <zephyr/bluetooth/bluetooth.h>
#include <zephyr/bluetooth/conn.h>
#include <zephyr/bluetooth/gatt.h>
#include <zephyr/devicetree.h>
#include <zephyr/settings/settings.h>
#include <zephyr/sys/printk.h>
#ifdef CONFIG_M36_BLE_UPDATE
#include <tfm_platform_api.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/byteorder.h>
#include <zephyr/sys/reboot.h>
#include "../../../../../variants/nu54dk/signed_update/ble_update_request.h"
#endif
#ifdef CONFIG_FILE_SYSTEM_LITTLEFS
#include <zephyr/fs/fs.h>
#include <zephyr/fs/littlefs.h>
#include <zephyr/storage/flash_map.h>
#endif

#define SERVICE_UUID BT_UUID_128_ENCODE(0xfc93a761, 0xcafd, 0x480f, 0xb6a7, 0x8e4843156801)
#define CHAR_UUID BT_UUID_128_ENCODE(0xfc93a761, 0xcafd, 0x480f, 0xb6a7, 0x8e4843156802)
#ifdef CONFIG_M36_BLE_UPDATE
#define UPDATE_SERVICE_UUID BT_UUID_128_ENCODE(0xfc93a761, 0xcafd, 0x480f, 0xb6a7, 0x8e4843156811)
#define UPDATE_CHAR_UUID BT_UUID_128_ENCODE(0xfc93a761, 0xcafd, 0x480f, 0xb6a7, 0x8e4843156812)
#endif
#ifdef CONFIG_FILE_SYSTEM_LITTLEFS
#define FIXTURE_PATH "/m36/retained.bin"
#define FIXTURE_BYTES 4321U

FS_LITTLEFS_DECLARE_DEFAULT_CONFIG(fixture_fs);
static struct fs_mount_t fixture_mount = {
    .type = FS_LITTLEFS,
    .fs_data = &fixture_fs,
    .storage_dev = (void *)PARTITION_ID(arduino_fs_partition),
    .mnt_point = "/m36",
    .flags = FS_MOUNT_FLAG_NO_FORMAT | FS_MOUNT_FLAG_READ_ONLY,
};
#endif

static struct bt_uuid_128 service_uuid = BT_UUID_INIT_128(SERVICE_UUID);
static struct bt_uuid_128 char_uuid = BT_UUID_INIT_128(CHAR_UUID);
static bt_addr_le_t saved_peer;
static unsigned int saved_bonds;
static char peer_hash[65];

static void to_hex(const uint8_t digest[32], char hex[65])
{
    static const char digits[] = "0123456789abcdef";
    for (size_t i = 0; i < 32; ++i)
    {
        hex[2 * i] = digits[digest[i] >> 4];
        hex[2 * i + 1] = digits[digest[i] & 15U];
    }
    hex[64] = '\0';
}

#ifdef CONFIG_FILE_SYSTEM_LITTLEFS
static int verify_file(void)
{
    struct fs_file_t file;
    uint8_t data[256];
    uint8_t digest[32];
    char hex[65];
    size_t digest_size = 0;
    size_t bytes = 0;
    psa_hash_operation_t hash = PSA_HASH_OPERATION_INIT;
    int status = fs_mount(&fixture_mount);
    if (status != 0)
    {
        return status;
    }

    fs_file_t_init(&file);
    status = fs_open(&file, FIXTURE_PATH, FS_O_READ);
    if (status == 0)
    {
        psa_status_t result = psa_hash_setup(&hash, PSA_ALG_SHA_256);
        while (result == PSA_SUCCESS)
        {
            ssize_t count = fs_read(&file, data, sizeof(data));
            if (count <= 0)
            {
                status = (int)count;
                break;
            }
            bytes += (size_t)count;
            result = psa_hash_update(&hash, data, (size_t)count);
        }
        const int close_status = fs_close(&file);
        if (status == 0 && result == PSA_SUCCESS)
        {
            result = psa_hash_finish(&hash, digest, sizeof(digest), &digest_size);
        }
        psa_hash_abort(&hash);
        if (status == 0 && (result != PSA_SUCCESS || digest_size != sizeof(digest) ||
                            bytes != FIXTURE_BYTES || close_status != 0))
        {
            status = -EIO;
        }
    }

    const int unmount_status = fs_unmount(&fixture_mount);
    if (status != 0 || unmount_status != 0)
    {
        return status != 0 ? status : unmount_status;
    }
    to_hex(digest, hex);
    printk("M36 LFS bytes=%u sha256=%s readonly=1 no_format=1\n", (unsigned int)bytes, hex);
    return 0;
}
#endif

static void remember_bond(const struct bt_bond_info *info, void *context)
{
    ARG_UNUSED(context);
    bt_addr_le_copy(&saved_peer, &info->addr);
    ++saved_bonds;
}

static int fingerprint_bond(void)
{
    char identity[14];
    uint8_t digest[32];
    size_t size = 0;
    const uint8_t *value = saved_peer.a.val;
    const int length = snprintk(identity, sizeof(identity), "%u%02x%02x%02x%02x%02x%02x",
                                saved_peer.type, value[0], value[1], value[2], value[3], value[4], value[5]);
    if (length != 13 || psa_hash_compute(PSA_ALG_SHA_256, (const uint8_t *)identity, length,
                                        digest, sizeof(digest), &size) != PSA_SUCCESS || size != 32U)
    {
        return -EIO;
    }
    to_hex(digest, peer_hash);
    return 0;
}

static bool bonded_peer(struct bt_conn *conn)
{
    const bt_addr_le_t *peer = bt_conn_get_dst(conn);
    return bt_addr_le_eq(peer, &saved_peer) && bt_le_bond_exists(BT_ID_DEFAULT, peer);
}

static bool bonded_l4(struct bt_conn *conn)
{
    return bt_conn_get_security(conn) == BT_SECURITY_L4 && bt_conn_enc_key_size(conn) == 16 &&
           bonded_peer(conn);
}

static enum bt_security_err deny_pairing(struct bt_conn *conn,
                                         const struct bt_conn_pairing_feat *const features)
{
    ARG_UNUSED(conn);
    ARG_UNUSED(features);
    printk("M36 BLE PAIRING_DENIED\n");
    return BT_SECURITY_ERR_PAIR_NOT_SUPPORTED;
}

static const struct bt_conn_auth_cb auth = {.pairing_accept = deny_pairing};

static int start_advertising(void);

#ifdef CONFIG_M36_BLE_UPDATE
static void advertise_again(struct k_work *work)
{
    ARG_UNUSED(work);
    const int status = start_advertising();
    if (status != 0 && status != -EALREADY)
    {
        printk("M36 BLE UPDATE_ADV_RESTART status=%d\n", status);
    }
}

K_WORK_DEFINE(advertise_again_work, advertise_again);

static void recycled(void)
{
    k_work_submit(&advertise_again_work);
}
#endif

static void connected(struct bt_conn *conn, uint8_t err)
{
    if (err == 0 && bonded_peer(conn))
    {
        const int status = bt_conn_set_security(conn, BT_SECURITY_L4);
        if (status != 0)
        {
            printk("M36 BLE SECURITY_REQUEST status=%d\n", status);
        }
    }
}

static void security_changed(struct bt_conn *conn, bt_security_t level, enum bt_security_err err)
{
    printk("M36 BLE SECURITY level=%u key_bytes=%u bonded=%u err=%u\n", (unsigned int)level,
           bt_conn_enc_key_size(conn), bonded_peer(conn), (unsigned int)err);
}

BT_CONN_CB_DEFINE(bond_callbacks) = {
    .connected = connected,
    .security_changed = security_changed,
#ifdef CONFIG_M36_BLE_UPDATE
    .recycled = recycled,
#endif
};

static ssize_t read_marker(struct bt_conn *conn, const struct bt_gatt_attr *attr, void *buf,
                           uint16_t len, uint16_t offset)
{
#if DT_NODE_HAS_STATUS(DT_NODELABEL(m36_trial), okay)
    const char marker[] = "m36-trial";
#else
    const char marker[] = "m36-baseline";
#endif
    if (!bonded_l4(conn))
    {
        return BT_GATT_ERR(BT_ATT_ERR_AUTHENTICATION);
    }
    printk("M36 BLE READ_L4 peer_sha256=%s\n", peer_hash);
    return bt_gatt_attr_read(conn, attr, buf, len, offset, marker, sizeof(marker) - 1);
}

BT_GATT_SERVICE_DEFINE(bond_service, BT_GATT_PRIMARY_SERVICE(&service_uuid.uuid),
                       BT_GATT_CHARACTERISTIC(&char_uuid.uuid, BT_GATT_CHRC_READ,
                                              BT_GATT_PERM_READ_AUTHEN | BT_GATT_PERM_READ_LESC,
                                              read_marker, NULL, NULL));

#ifdef CONFIG_M36_BLE_UPDATE
static struct bt_uuid_128 update_service_uuid = BT_UUID_INIT_128(UPDATE_SERVICE_UUID);
static struct bt_uuid_128 update_char_uuid = BT_UUID_INIT_128(UPDATE_CHAR_UUID);

static void update_reboot(struct k_work *work)
{
    ARG_UNUSED(work);
    sys_reboot(SYS_REBOOT_COLD);
}

K_WORK_DELAYABLE_DEFINE(update_reboot_work, update_reboot);

static ssize_t write_update(struct bt_conn *conn, const struct bt_gatt_attr *attr,
                            const void *buf, uint16_t len, uint16_t offset, uint8_t flags)
{
    ARG_UNUSED(attr);
    if (!bonded_l4(conn))
    {
        return BT_GATT_ERR(BT_ATT_ERR_AUTHENTICATION);
    }
    if (offset != 0U || flags != 0U || len < M36_BLE_UPDATE_HEADER_BYTES ||
        len > M36_BLE_UPDATE_HEADER_BYTES + M36_BLE_UPDATE_CHUNK_BYTES)
    {
        return BT_GATT_ERR(BT_ATT_ERR_INVALID_ATTRIBUTE_LEN);
    }
    const uint8_t *packet = buf;
    if (sys_get_le32(packet) == M36_BLE_UPDATE_REBOOT)
    {
        if (len != M36_BLE_UPDATE_HEADER_BYTES || sys_get_le32(packet + 4) != 0U)
        {
            return BT_GATT_ERR(BT_ATT_ERR_INVALID_ATTRIBUTE_LEN);
        }
        printk("M36 BLE UPDATE_REBOOT\n");
        k_work_reschedule(&update_reboot_work, K_MSEC(500));
        return len;
    }
    psa_invec data = {.base = packet, .len = len};
    const enum tfm_platform_err_t status = tfm_platform_ioctl(M36_HIL_BLE_UPDATE_REQUEST, &data, NULL);
    return status == TFM_PLATFORM_ERR_SUCCESS ? len : BT_GATT_ERR(BT_ATT_ERR_UNLIKELY);
}

BT_GATT_SERVICE_DEFINE(update_service, BT_GATT_PRIMARY_SERVICE(&update_service_uuid.uuid),
                       BT_GATT_CHARACTERISTIC(&update_char_uuid.uuid, BT_GATT_CHRC_WRITE,
                                              BT_GATT_PERM_WRITE_AUTHEN | BT_GATT_PERM_WRITE_LESC,
                                              NULL, write_update, NULL));
#endif

static int block_settings_write(struct settings_store *store, const char *name, const char *value,
                                size_t size)
{
    ARG_UNUSED(store);
    ARG_UNUSED(name);
    ARG_UNUSED(value);
    ARG_UNUSED(size);
    return -EROFS;
}

static const struct settings_store_itf read_only_settings = {.csi_save = block_settings_write};
static struct settings_store settings_sink = {.cs_itf = &read_only_settings};

static int start_advertising(void)
{
    const struct bt_data ad[] = {
        BT_DATA_BYTES(BT_DATA_FLAGS, (BT_LE_AD_GENERAL | BT_LE_AD_NO_BREDR)),
#ifdef CONFIG_M36_BLE_UPDATE
        BT_DATA_BYTES(BT_DATA_UUID128_ALL, UPDATE_SERVICE_UUID),
#else
        BT_DATA_BYTES(BT_DATA_UUID128_ALL, SERVICE_UUID),
#endif
    };
    const int status = bt_le_adv_start(BT_LE_ADV_CONN_FAST_1, ad, ARRAY_SIZE(ad), NULL, 0);
    if (status == 0)
    {
#ifdef CONFIG_M36_BLE_UPDATE
        printk("M36 BLE UPDATE_ADVERTISING\n");
#endif
        printk("M36 BLE ADV loaded_bonds=%u peer_sha256=%s pairing_disabled=1\n", saved_bonds, peer_hash);
    }
    return status;
}

int m36_start_bond_check(void)
{
    int status = 0;
#ifdef CONFIG_FILE_SYSTEM_LITTLEFS
    status = verify_file();
    if (status != 0)
    {
        return status;
    }
#endif
    /* 본딩이나 GATT 캐시 처리 중에도 ZMS의 기존 키와 메타데이터를 그대로 둡니다. */
    settings_dst_register(&settings_sink);
    status = bt_enable(NULL);
    if (status == 0)
    {
        status = settings_load_subtree("bt");
    }
    if (status == 0)
    {
        bt_foreach_bond(BT_ID_DEFAULT, remember_bond, NULL);
        status = saved_bonds == 1 ? fingerprint_bond() : -ENOENT;
    }
    if (status != 0)
    {
        return status;
    }
    bt_set_bondable(false);
    status = bt_conn_auth_cb_register(&auth);
    if (status == 0)
    {
        status = start_advertising();
    }
    return status;
}

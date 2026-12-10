/**
 * @file tfm_dfu_ble.c
 * @brief 기존 BLE 본딩에서 받은 서명 업데이트를 TF-M에 전달합니다.
 * SPDX-License-Identifier: MIT
 */

#include <errno.h>
#include <tfm_platform_api.h>
#include <zephyr/bluetooth/bluetooth.h>
#include <zephyr/bluetooth/conn.h>
#include <zephyr/bluetooth/gatt.h>
#include <zephyr/bluetooth/hci.h>
#include <zephyr/init.h>
#include <zephyr/kernel.h>
#include <zephyr/settings/settings.h>
#include <zephyr/sys/byteorder.h>
#include <zephyr/sys/reboot.h>
#include <zephyr/sys/util.h>

#include "../variants/nu54dk/signed_update/ble_update_request.h"

#define SERVICE_UUID BT_UUID_128_ENCODE(0xfc93a761, 0xcafd, 0x480f, 0xb6a7, 0x8e4843156811)
#define UPDATE_UUID BT_UUID_128_ENCODE(0xfc93a761, 0xcafd, 0x480f, 0xb6a7, 0x8e4843156812)

static struct bt_uuid_128 service_uuid = BT_UUID_INIT_128(SERVICE_UUID);
static struct bt_uuid_128 update_uuid = BT_UUID_INIT_128(UPDATE_UUID);
static struct bt_conn *update_owner;
static bool update_armed;

static bool bonded_peer(struct bt_conn *conn)
{
    return bt_le_bond_exists(BT_ID_DEFAULT, bt_conn_get_dst(conn));
}

static void reboot(struct k_work *work)
{
    ARG_UNUSED(work);
    sys_reboot(SYS_REBOOT_COLD);
}

K_WORK_DELAYABLE_DEFINE(reboot_work, reboot);

static ssize_t write_update(struct bt_conn *conn, const struct bt_gatt_attr *attr,
                            const void *buf, uint16_t len, uint16_t offset, uint8_t flags)
{
    ARG_UNUSED(attr);
    if (bt_conn_get_security(conn) != BT_SECURITY_L4 || bt_conn_enc_key_size(conn) != 16 ||
        !bonded_peer(conn))
    {
        return BT_GATT_ERR(BT_ATT_ERR_AUTHENTICATION);
    }
    if (offset != 0U || flags != 0U || len < M36_BLE_UPDATE_HEADER_BYTES ||
        len > M36_BLE_UPDATE_HEADER_BYTES + M36_BLE_UPDATE_CHUNK_BYTES)
    {
        return BT_GATT_ERR(BT_ATT_ERR_INVALID_ATTRIBUTE_LEN);
    }
    const uint8_t *packet = buf;
    const uint32_t operation = sys_get_le32(packet);
    /* 연결이 바뀌면 보조 슬롯은 BEGIN부터 다시 전송합니다. */
    if (operation != M36_BLE_UPDATE_BEGIN && update_owner != conn)
    {
        return BT_GATT_ERR(BT_ATT_ERR_WRITE_NOT_PERMITTED);
    }
    if (operation == M36_BLE_UPDATE_REBOOT)
    {
        if (!update_armed || len != M36_BLE_UPDATE_HEADER_BYTES || sys_get_le32(packet + 4) != 0U)
        {
            return BT_GATT_ERR(BT_ATT_ERR_WRITE_NOT_PERMITTED);
        }
        update_armed = false;
        k_work_reschedule(&reboot_work, K_MSEC(500));
        return len;
    }
    psa_invec data = {.base = packet, .len = len};
    if (tfm_platform_ioctl(M36_HIL_BLE_UPDATE_REQUEST, &data, NULL) != TFM_PLATFORM_ERR_SUCCESS)
    {
        return BT_GATT_ERR(BT_ATT_ERR_UNLIKELY);
    }
    if (operation == M36_BLE_UPDATE_BEGIN)
    {
        update_owner = conn;
        update_armed = false;
    }
    else if (operation == M36_BLE_UPDATE_ARM)
    {
        update_armed = true;
    }
    return len;
}

BT_GATT_SERVICE_DEFINE(dfu_service, BT_GATT_PRIMARY_SERVICE(&service_uuid.uuid),
                      BT_GATT_CHARACTERISTIC(&update_uuid.uuid, BT_GATT_CHRC_WRITE,
                                             BT_GATT_PERM_WRITE_AUTHEN | BT_GATT_PERM_WRITE_LESC,
                                             NULL, write_update, NULL));

static void start_advertising(struct k_work *work)
{
    ARG_UNUSED(work);
    const struct bt_data data[] = {
        BT_DATA_BYTES(BT_DATA_FLAGS, BT_LE_AD_GENERAL | BT_LE_AD_NO_BREDR),
        BT_DATA_BYTES(BT_DATA_UUID128_ALL, SERVICE_UUID),
    };
    bt_le_adv_start(BT_LE_ADV_CONN_FAST_1, data, ARRAY_SIZE(data), NULL, 0);
}

K_WORK_DEFINE(advertising_work, start_advertising);

static void connected(struct bt_conn *conn, uint8_t error)
{
    if (error == 0 && (!bonded_peer(conn) || bt_conn_set_security(conn, BT_SECURITY_L4) != 0))
    {
        bt_conn_disconnect(conn, BT_HCI_ERR_AUTH_FAIL);
    }
}

static void disconnected(struct bt_conn *conn, uint8_t reason)
{
    ARG_UNUSED(reason);
    if (update_owner == conn)
    {
        update_owner = NULL;
        update_armed = false;
    }
}

static void recycled(void)
{
    k_work_submit(&advertising_work);
}

BT_CONN_CB_DEFINE(dfu_callbacks) = {
    .connected = connected,
    .disconnected = disconnected,
    .recycled = recycled,
};

static void found_bond(const struct bt_bond_info *info, void *context)
{
    ARG_UNUSED(info);
    *(bool *)context = true;
}

static enum bt_security_err deny_pairing(struct bt_conn *conn,
                                         const struct bt_conn_pairing_feat *const features)
{
    ARG_UNUSED(conn);
    ARG_UNUSED(features);
    return BT_SECURITY_ERR_PAIR_NOT_SUPPORTED;
}

static const struct bt_conn_auth_cb auth = {.pairing_accept = deny_pairing};

static void initialize_dfu(struct k_work *work)
{
    ARG_UNUSED(work);
    bool has_bond = false;
    if (settings_subsys_init() != 0 || bt_enable(NULL) != 0 ||
        settings_load_subtree("bt") != 0 || bt_conn_auth_cb_register(&auth) != 0)
    {
        return;
    }
    /* 검증된 기존 본딩만 사용하며 새 본딩은 만들지 않습니다. */
    bt_set_bondable(false);
    bt_foreach_bond(BT_ID_DEFAULT, found_bond, &has_bond);
    if (has_bond)
    {
        k_work_submit(&advertising_work);
    }
}

K_WORK_DEFINE(initialize_dfu_work, initialize_dfu);

static int schedule_dfu(void)
{
    k_work_submit(&initialize_dfu_work);
    return 0;
}

SYS_INIT(schedule_dfu, APPLICATION, CONFIG_APPLICATION_INIT_PRIORITY);

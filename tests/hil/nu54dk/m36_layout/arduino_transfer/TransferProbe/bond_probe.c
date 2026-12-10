/**
 * @file bond_probe.c
 * @brief 기존 L4 본딩을 사용한 보호된 GATT 읽기를 확인합니다.
 * SPDX-License-Identifier: MIT
 */

#if defined(CONFIG_NUCODE_ARDUINO_TFM_DFU_BLE) && !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include <string.h>
#include <zephyr/bluetooth/bluetooth.h>

#include <zephyr/bluetooth/conn.h>
#include <zephyr/bluetooth/gatt.h>

extern const char transferRole[];

static struct bt_uuid_128 service = BT_UUID_INIT_128(
    BT_UUID_128_ENCODE(0xfc93a761, 0xcafd, 0x480f, 0xb6a7, 0x8e4843156801));
static struct bt_uuid_128 marker = BT_UUID_INIT_128(
    BT_UUID_128_ENCODE(0xfc93a761, 0xcafd, 0x480f, 0xb6a7, 0x8e4843156802));

static ssize_t read_role(struct bt_conn *conn, const struct bt_gatt_attr *attr,
                         void *buffer, uint16_t length, uint16_t offset)
{
    if (bt_conn_get_security(conn) != BT_SECURITY_L4 || bt_conn_enc_key_size(conn) != 16 ||
        !bt_le_bond_exists(BT_ID_DEFAULT, bt_conn_get_dst(conn)))
    {
        return BT_GATT_ERR(BT_ATT_ERR_AUTHENTICATION);
    }
    return bt_gatt_attr_read(conn, attr, buffer, length, offset, transferRole, strlen(transferRole));
}

BT_GATT_SERVICE_DEFINE(transfer_bond_probe,
                       BT_GATT_PRIMARY_SERVICE(&service.uuid),
                       BT_GATT_CHARACTERISTIC(&marker.uuid, BT_GATT_CHRC_READ,
                                              BT_GATT_PERM_READ_AUTHEN | BT_GATT_PERM_READ_LESC,
                                              read_role, NULL, NULL));
#endif

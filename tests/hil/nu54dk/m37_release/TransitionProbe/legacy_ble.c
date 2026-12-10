// SPDX-License-Identifier: MIT
#include "role.h"
#if M37_LEGACY && !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include <zephyr/bluetooth/bluetooth.h>
#include <zephyr/bluetooth/conn.h>
#include <zephyr/bluetooth/hci.h>
#include <zephyr/bluetooth/uuid.h>
#include <zephyr/settings/settings.h>

static void advertise(struct k_work *work)
{
    ARG_UNUSED(work);
    const struct bt_data data[] = {
        BT_DATA_BYTES(BT_DATA_FLAGS, BT_LE_AD_GENERAL | BT_LE_AD_NO_BREDR),
        BT_DATA_BYTES(BT_DATA_UUID128_ALL,
                      BT_UUID_128_ENCODE(0xfc93a761, 0xcafd, 0x480f, 0xb6a7, 0x8e4843156811)),
    };
    int status = bt_le_adv_start(BT_LE_ADV_CONN_FAST_1, data, ARRAY_SIZE(data), NULL, 0);
    printk("M37 LEGACY_ADVERTISE %d\n", status);
}

K_WORK_DEFINE(advertising, advertise);

static void connected(struct bt_conn *conn, uint8_t error)
{
    if (error == 0 && (!bt_le_bond_exists(BT_ID_DEFAULT, bt_conn_get_dst(conn)) ||
                       bt_conn_set_security(conn, BT_SECURITY_L4) != 0))
    {
        bt_conn_disconnect(conn, BT_HCI_ERR_AUTH_FAIL);
    }
}

static void recycled(void)
{
    k_work_submit(&advertising);
}

BT_CONN_CB_DEFINE(transition_callbacks) = {.connected = connected, .recycled = recycled};

static enum bt_security_err deny_pairing(struct bt_conn *conn,
                                         const struct bt_conn_pairing_feat *const features)
{
    ARG_UNUSED(conn);
    ARG_UNUSED(features);
    return BT_SECURITY_ERR_PAIR_NOT_SUPPORTED;
}

static const struct bt_conn_auth_cb auth = {.pairing_accept = deny_pairing};

static void count_bond(const struct bt_bond_info *info, void *context)
{
    ARG_UNUSED(info);
    ++*(unsigned int *)context;
}

static int reject_settings_write(struct settings_store *store, const char *name,
                                 const char *value, size_t length)
{
    ARG_UNUSED(store);
    ARG_UNUSED(name);
    ARG_UNUSED(value);
    ARG_UNUSED(length);
    return -EROFS;
}

static const struct settings_store_itf read_only = {.csi_save = reject_settings_write};
static struct settings_store read_only_sink = {.cs_itf = &read_only};

int startTransitionBond(void)
{
    static bool started;
    if (started)
    {
        return 0;
    }
    int status = bt_enable(NULL);
    if (status == 0)
    {
        settings_dst_register(&read_only_sink);
        status = settings_load_subtree("bt");
    }
    if (status == 0)
    {
        bt_set_bondable(false);
        status = bt_conn_auth_cb_register(&auth);
    }
    if (status == 0)
    {
        unsigned int count = 0;
        bt_foreach_bond(BT_ID_DEFAULT, count_bond, &count);
        if (count != 1)
        {
            return -ENOENT;
        }
        started = true;
        k_work_submit(&advertising);
    }
    return status;
}
#endif

/**
 * @file KeyOwnerFixture.cpp
 * @brief 두 사용자 스레드가 같은 키 ID를 제출하도록 실기에서 대조합니다.
 * SPDX-License-Identifier: MIT
 */

#include <Arduino.h>
#include "KeyOwnerFixture.h"

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include <NUCODE_TfmKeyClients.h>
#include <zephyr/app_memory/app_memdomain.h>
#include <zephyr/sys/atomic.h>

#include <string.h>

extern "C"
{
    K_APPMEM_PARTITION_DEFINE(key_owner_evidence);
}

namespace
{
    constexpr uint8_t message[] = {'N', 'U', '5', '4', 'D', 'K'};
    enum Stage
    {
        ownerReady = 1,
        peerDone,
        ownerDone,
    };

    struct Results
    {
        atomic_t stage;
        bool ownerUser;
        bool peerUser;
        bool ownerTagMatches;
        bool peerOutputPreserved;
        uint32_t ownerKey;
        uint32_t peerRequestKey;
        uint32_t peerKey;
        int32_t ownerCreate;
        int32_t ownerFirstUse;
        int32_t peerUseOwner;
        int32_t peerDeleteOwner;
        int32_t peerCreate;
        int32_t peerUseOwn;
        int32_t peerDeleteOwn;
        int32_t ownerSecondUse;
        int32_t ownerDelete;
        int32_t ownerUseDeleted;
    };

    K_APP_BMEM(key_owner_evidence) Results results;

    void owner(void *, void *, void *)
    {
        uint8_t firstTag[NUCODE_TFM_HMAC_SIZE] = {};
        uint8_t secondTag[NUCODE_TFM_HMAC_SIZE] = {};

        results.ownerUser = k_is_user_context();
        uint32_t key = 0;
        results.ownerCreate = nucode_tfm_hmac_generate(&key);
        results.ownerKey = key;
        results.ownerFirstUse = nucode_tfm_hmac_compute(key, message, sizeof(message), firstTag);
        atomic_set(&results.stage, ownerReady);

        while (atomic_get(&results.stage) < peerDone)
        {
            k_msleep(2);
        }

        results.ownerSecondUse = nucode_tfm_hmac_compute(key, message, sizeof(message), secondTag);
        results.ownerTagMatches = memcmp(firstTag, secondTag, sizeof(firstTag)) == 0;
        results.ownerDelete = nucode_tfm_hmac_destroy(key);
        results.ownerUseDeleted = nucode_tfm_hmac_compute(key, message, sizeof(message), secondTag);
        atomic_set(&results.stage, ownerDone);
    }

    void peer(void *, void *, void *)
    {
        while (atomic_get(&results.stage) < ownerReady)
        {
            k_msleep(2);
        }

        uint8_t tag[NUCODE_TFM_HMAC_SIZE];
        uint8_t sentinel[NUCODE_TFM_HMAC_SIZE];
        memset(sentinel, 0xa5, sizeof(sentinel));
        memcpy(tag, sentinel, sizeof(tag));
        results.peerUser = k_is_user_context();
        results.peerRequestKey = results.ownerKey;
        results.peerUseOwner = nucode_tfm_hmac_compute(results.peerRequestKey, message,
                                                     sizeof(message), tag);
        results.peerOutputPreserved = memcmp(tag, sentinel, sizeof(tag)) == 0;
        results.peerDeleteOwner = nucode_tfm_hmac_destroy(results.peerRequestKey);

        uint32_t ownKey = 0;
        results.peerCreate = nucode_tfm_hmac_generate(&ownKey);
        results.peerKey = ownKey;
        results.peerUseOwn = nucode_tfm_hmac_compute(ownKey, message, sizeof(message), tag);
        results.peerDeleteOwn = nucode_tfm_hmac_destroy(ownKey);
        atomic_set(&results.stage, peerDone);
    }

    void report(const char *name, long value)
    {
        Serial.print("M35_OWNER ");
        Serial.print(name);
        Serial.print(" ");
        Serial.println(value);
    }
}

void beginKeyOwnerFixture()
{
    Serial.begin(115200);
    report("DOMAIN", k_mem_domain_add_partition(&k_mem_domain_default, &key_owner_evidence));
    report("OWNER_START", nucode_tfm_start_key_client(NUCODE_TFM_KEY_CLIENT_FIRST, owner, nullptr));
    report("PEER_START", nucode_tfm_start_key_client(NUCODE_TFM_KEY_CLIENT_SECOND, peer, nullptr));
}

void pollKeyOwnerFixture()
{
    static bool reported = false;
    if (!reported && atomic_get(&results.stage) == ownerDone)
    {
        report("OWNER_USER", results.ownerUser);
        report("PEER_USER", results.peerUser);
        report("OWNER_KEY", results.ownerKey);
        report("PEER_REQUEST_KEY", results.peerRequestKey);
        report("PEER_OWN_KEY", results.peerKey);
        report("OWNER_CREATE", results.ownerCreate);
        report("OWNER_FIRST_USE", results.ownerFirstUse);
        report("PEER_USE_OWNER", results.peerUseOwner);
        report("PEER_OUTPUT_PRESERVED", results.peerOutputPreserved);
        report("PEER_DELETE_OWNER", results.peerDeleteOwner);
        report("PEER_CREATE", results.peerCreate);
        report("PEER_USE_OWN", results.peerUseOwn);
        report("PEER_DELETE_OWN", results.peerDeleteOwn);
        report("OWNER_SECOND_USE", results.ownerSecondUse);
        report("OWNER_TAG_MATCHES", results.ownerTagMatches);
        report("OWNER_DELETE", results.ownerDelete);
        report("OWNER_USE_DELETED", results.ownerUseDeleted);
        Serial.println("M35_OWNER END");
        reported = true;
    }
    delay(2);
}
#endif

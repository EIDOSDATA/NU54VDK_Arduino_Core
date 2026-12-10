/** @file @brief 슬롯 128에 저장된 동일한 AES-128-GCM 키를 각 부팅에서 검증합니다.
 * SPDX-License-Identifier: MIT
 */

#include <cracen_psa_kmu.h>
#include <psa/crypto.h>
#include <string.h>
#include <zephyr/device.h>
#include <zephyr/drivers/uart.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/printk.h>
#include <zephyr/sys/util.h>

#define SLOT 128U
#define KEY_ID PSA_KEY_ID_FROM_CRACEN_KMU_SLOT(CRACEN_KMU_KEY_USAGE_SCHEME_PROTECTED, SLOT)
#define LIFETIME PSA_KEY_LIFETIME_FROM_PERSISTENCE_AND_LOCATION(PSA_KEY_PERSISTENCE_DEFAULT, \
                                                              PSA_KEY_LOCATION_CRACEN_KMU)
#define NONCE_BYTES 12U
#define TAG_BYTES 16U

static const uint8_t plaintext[] = "StandardKMU HIL!";
static const uint8_t aad[] = {'K', 'M', 'U', 1};
#define MESSAGE_BYTES (sizeof(plaintext) - 1U)
#define FRAME_BYTES (NONCE_BYTES + MESSAGE_BYTES + TAG_BYTES)

/** @brief M34의 키 형식과 내보내기 제한을 대조합니다. */
static psa_status_t slot_policy(void)
{
    psa_key_attributes_t attr = PSA_KEY_ATTRIBUTES_INIT;
    const psa_status_t status = psa_get_key_attributes(KEY_ID, &attr);
    const psa_algorithm_t algorithm = psa_get_key_algorithm(&attr);
    const psa_key_usage_t usage = psa_get_key_usage_flags(&attr);
    const psa_key_usage_t required = PSA_KEY_USAGE_ENCRYPT | PSA_KEY_USAGE_DECRYPT;
    const bool matches = psa_get_key_lifetime(&attr) == LIFETIME &&
                         psa_get_key_id(&attr) == KEY_ID &&
                         psa_get_key_type(&attr) == PSA_KEY_TYPE_AES &&
                         psa_get_key_bits(&attr) == 128 &&
                         (usage & (required | PSA_KEY_USAGE_EXPORT | PSA_KEY_USAGE_COPY)) == required &&
                         (algorithm == PSA_ALG_GCM ||
                          algorithm == PSA_ALG_AEAD_WITH_AT_LEAST_THIS_LENGTH_TAG(PSA_ALG_GCM, 4));
    psa_reset_key_attributes(&attr);
    return status == PSA_SUCCESS && !matches ? PSA_ERROR_NOT_PERMITTED : status;
}

static psa_status_t decrypt(const uint8_t frame[FRAME_BYTES], const uint8_t associated_data[sizeof(aad)],
                            bool *matches, size_t *written)
{
    uint8_t output[MESSAGE_BYTES];
    const psa_status_t status = psa_aead_decrypt(KEY_ID, PSA_ALG_GCM, frame, NONCE_BYTES, associated_data, sizeof(aad),
                                               frame + NONCE_BYTES, FRAME_BYTES - NONCE_BYTES,
                                               output, sizeof(output), written);
    *matches = status == PSA_SUCCESS && *written == sizeof(output) &&
               memcmp(plaintext, output, sizeof(output)) == 0;
    return status;
}

static bool fingerprint(const uint8_t frame[FRAME_BYTES])
{
    uint8_t digest[32];
    char hex[2 * sizeof(digest) + 1];
    size_t written = 0;
    const psa_status_t status = psa_hash_compute(PSA_ALG_SHA_256, frame, FRAME_BYTES, digest,
                                                sizeof(digest), &written);
    if (status != PSA_SUCCESS || written != sizeof(digest) ||
        bin2hex(digest, sizeof(digest), hex, sizeof(hex)) == 0)
    {
        printk("M36 KMU HASH status=%d bytes=%u\n", status, (unsigned int)written);
        return false;
    }
    printk("M36 KMU FRAME_SHA256 %s\n", hex);
    return true;
}

static void verify(uint8_t frame[FRAME_BYTES])
{
    const psa_status_t policy = slot_policy();
    printk("M36 KMU POLICY status=%d\n", policy);
    if (policy != PSA_SUCCESS || !fingerprint(frame))
    {
        return;
    }

    bool matches;
    size_t written = 0;
    const psa_status_t authentic = decrypt(frame, aad, &matches, &written);
    printk("M36 KMU DECRYPT status=%d bytes=%u matches=%u\n", authentic, (unsigned int)written, matches);

    uint8_t altered_aad[sizeof(aad)];
    memcpy(altered_aad, aad, sizeof(aad));
    altered_aad[sizeof(aad) - 1] ^= 1U;
    written = 0;
    const psa_status_t wrong_aad = decrypt(frame, altered_aad, &matches, &written);
    printk("M36 KMU AAD_TAMPER status=%d bytes=%u\n", wrong_aad, (unsigned int)written);

    frame[FRAME_BYTES - 1] ^= 1U;
    written = 0;
    const psa_status_t tampered = decrypt(frame, aad, &matches, &written);
    printk("M36 KMU TAG_TAMPER status=%d bytes=%u\n", tampered, (unsigned int)written);
}

#ifndef CONFIG_TRUSTED_EXECUTION_NONSECURE
/** @brief 기존 경로에서 빈 슬롯에 시험 키를 만들고 암호문을 한 번 생성합니다. */
static void seed(void)
{
    psa_status_t status = slot_policy();
    if (status != PSA_ERROR_INVALID_HANDLE && status != PSA_ERROR_DOES_NOT_EXIST)
    {
        printk("M36 KMU SEED_REFUSED status=%d\n", status);
        return;
    }
    printk("M36 KMU EMPTY_BEFORE_SEED status=%d\n", status);

    psa_key_attributes_t attr = PSA_KEY_ATTRIBUTES_INIT;
    psa_set_key_id(&attr, KEY_ID);
    psa_set_key_type(&attr, PSA_KEY_TYPE_AES);
    psa_set_key_bits(&attr, 128);
    psa_set_key_algorithm(&attr, PSA_ALG_GCM);
    psa_set_key_lifetime(&attr, LIFETIME);
    psa_set_key_usage_flags(&attr, PSA_KEY_USAGE_ENCRYPT | PSA_KEY_USAGE_DECRYPT);
    psa_key_id_t key = 0;
    status = psa_generate_key(&attr, &key);
    psa_reset_key_attributes(&attr);
    printk("M36 KMU GENERATED status=%d\n", status);
    if (status != PSA_SUCCESS || key != KEY_ID)
    {
        return;
    }

    uint8_t frame[FRAME_BYTES];
    size_t written = 0;
    status = psa_generate_random(frame, NONCE_BYTES);
    if (status == PSA_SUCCESS)
    {
        status = psa_aead_encrypt(key, PSA_ALG_GCM, frame, NONCE_BYTES, aad, sizeof(aad),
                                  plaintext, MESSAGE_BYTES, frame + NONCE_BYTES,
                                  sizeof(frame) - NONCE_BYTES, &written);
    }
    printk("M36 KMU ENCRYPT status=%d bytes=%u\n", status, (unsigned int)written);
    if (status == PSA_SUCCESS && written == FRAME_BYTES - NONCE_BYTES)
    {
        char hex[2 * sizeof(frame) + 1];
        if (bin2hex(frame, sizeof(frame), hex, sizeof(hex)) != 0)
        {
            printk("M36 KMU FRAME %s\n", hex);
        }
    }
}

/** @brief 생성한 시험 키의 암호문을 대조한 뒤에만 슬롯을 정리합니다. */
static void cleanup(const uint8_t frame[FRAME_BYTES])
{
    bool matches;
    size_t written = 0;
    if (slot_policy() != PSA_SUCCESS || decrypt(frame, aad, &matches, &written) != PSA_SUCCESS || !matches)
    {
        printk("M36 KMU CLEANUP_REFUSED\n");
        return;
    }
    const psa_status_t status = psa_destroy_key(KEY_ID);
    printk("M36 KMU CLEANUP status=%d remaining=%d\n", status, slot_policy());
}
#endif

static void command(const char *line, size_t len)
{
    uint8_t frame[FRAME_BYTES];
    if (strcmp(line, "STATUS") == 0)
    {
        printk("M36 KMU SLOT slot=%u status=%d\n", SLOT, slot_policy());
    }
#ifndef CONFIG_TRUSTED_EXECUTION_NONSECURE
    else if (strcmp(line, "SEED") == 0)
    {
        seed();
    }
    else if (len == 2 + 2 * FRAME_BYTES && strncmp(line, "C ", 2) == 0 &&
             hex2bin(line + 2, len - 2, frame, sizeof(frame)) == sizeof(frame))
    {
        cleanup(frame);
    }
#endif
    else if (len == 2 + 2 * FRAME_BYTES && strncmp(line, "V ", 2) == 0 &&
             hex2bin(line + 2, len - 2, frame, sizeof(frame)) == sizeof(frame))
    {
        verify(frame);
    }
    else
    {
        printk("M36 KMU UNEXPECTED_COMMAND\n");
    }
    printk("M36 KMU END\n");
}

void m36_kmu_console(void)
{
    const struct device *uart = DEVICE_DT_GET(DT_CHOSEN(zephyr_console));
    if (!device_is_ready(uart))
    {
        printk("M36 NS FAIL kmu_uart\n");
        return;
    }

    printk("M36 KMU READY slot=%u\n", SLOT);
    char line[2 + 2 * FRAME_BYTES + 1];
    size_t used = 0;
    bool overflow = false;
    for (;;)
    {
        unsigned char byte;
        if (uart_poll_in(uart, &byte) != 0)
        {
            k_sleep(K_MSEC(1));
        }
        else if (byte == '\n')
        {
            if (used > 0 && !overflow)
            {
                line[used] = '\0';
                command(line, used);
            }
            used = 0;
            overflow = false;
        }
        else if (byte != '\r' && !overflow)
        {
            overflow = used == sizeof(line) - 1;
            if (!overflow)
            {
                line[used++] = byte;
            }
        }
    }
}

#ifndef CONFIG_TRUSTED_EXECUTION_NONSECURE
int main(void)
{
    const psa_status_t status = psa_crypto_init();
    if (status == PSA_SUCCESS)
    {
        m36_kmu_console();
    }
    printk("M36 KMU STANDALONE_EXIT status=%d\n", status);
    return 0;
}
#endif

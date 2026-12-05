/**
 * @file tfm_key_clients.c
 * @brief Zephyr 사용자 스레드의 TF-M 키 요청을 호출자별로 분리합니다.
 * SPDX-License-Identifier: MIT
 */

#include <NUCODE_TfmKeyClients.h>

#include <psa/crypto.h>
#include <tfm_ns_client_ext.h>
#include <zephyr/devicetree.h>
#include <zephyr/init.h>
#include <zephyr/internal/syscall_handler.h>
#include <zephyr/irq.h>
#include <cmsis_core.h>
#include <errno.h>

enum
{
    CLIENT_COUNT = 2,
    DEFAULT_NSID = -1,
    FIRST_CLIENT_NSID = -2,
    CONTEXT_IRQ = DT_IRQN(DT_NODELABEL(egu10)),
};

static struct k_thread clients[CLIENT_COUNT];
static bool client_started[CLIENT_COUNT];
K_THREAD_STACK_ARRAY_DEFINE(client_stacks, CLIENT_COUNT, 2048);
K_MUTEX_DEFINE(client_start_lock);
static uint32_t context_token = TFM_NS_CLIENT_INVALID_TOKEN;

/* SDK의 Non-secure PSA dispatcher와 동일한 재진입 가능 mutex입니다. */
extern struct k_mutex tfm_mutex;

BUILD_ASSERT(!DT_NODE_HAS_STATUS_OKAY(DT_NODELABEL(egu10)),
             "TF-M owner contexts reserve the software-pended EGU10 interrupt");

static volatile int32_t pending_nsid;
static volatile bool context_loaded;

ISR_DIRECT_DECLARE(context_irq)
{
    if (context_token == TFM_NS_CLIENT_INVALID_TOKEN && tfm_nsce_init(1) == 1)
    {
        context_token = tfm_nsce_acquire_ctx(0, 0);
    }
    context_loaded = context_token != TFM_NS_CLIENT_INVALID_TOKEN &&
                     tfm_nsce_load_ctx(context_token, pending_nsid) == TFM_NS_CLIENT_ERR_SUCCESS;
    return 0;
}

static void load_context(int32_t nsid)
{
    context_loaded = false;
    pending_nsid = nsid;
    NVIC_SetPendingIRQ((IRQn_Type)CONTEXT_IRQ);
    __DSB();
    __ISB();
    if (!context_loaded)
    {
        /* 다음 호출자에 이전 NSID가 남지 않도록 재시작합니다. */
        k_panic();
    }
}

static int init_key_clients(void)
{
    /* Nordic의 PRE_KERNEL_1 Platform 서비스보다 앞서 기본 호출자를 설정합니다. */
    IRQ_DIRECT_CONNECT(CONTEXT_IRQ, 0, context_irq, IRQ_ZERO_LATENCY);
    irq_enable(CONTEXT_IRQ);
    load_context(DEFAULT_NSID);
    return 0;
}

SYS_INIT(init_key_clients, EARLY, 0);

int nucode_tfm_start_key_client(enum nucode_tfm_key_client client, k_thread_entry_t entry,
                              void *argument)
{
    if (k_is_user_context() || k_is_in_isr())
    {
        return -EPERM;
    }
    if ((unsigned int)client >= CLIENT_COUNT || entry == NULL)
    {
        return -EINVAL;
    }

    k_mutex_lock(&client_start_lock, K_FOREVER);
    if (client_started[client])
    {
        k_mutex_unlock(&client_start_lock);
        return -EALREADY;
    }
    client_started[client] = true;
    k_thread_create(&clients[client], client_stacks[client],
                    K_THREAD_STACK_SIZEOF(client_stacks[client]), entry, argument,
                    NULL, NULL, K_PRIO_PREEMPT(1), K_USER, K_FOREVER);
    k_thread_start(&clients[client]);
    k_mutex_unlock(&client_start_lock);
    return 0;
}

static int32_t caller_nsid(void)
{
    if (!k_is_user_context() && !k_is_in_isr())
    {
        k_tid_t caller = k_current_get();
        for (int index = 0; index < CLIENT_COUNT; ++index)
        {
            if (caller == &clients[index])
            {
                return FIRST_CLIENT_NSID - index;
            }
        }
    }
    return DEFAULT_NSID;
}

static psa_status_t generate_key(psa_key_id_t *key_id)
{
    psa_key_attributes_t attributes = PSA_KEY_ATTRIBUTES_INIT;
    psa_set_key_type(&attributes, PSA_KEY_TYPE_HMAC);
    psa_set_key_bits(&attributes, 256);
    psa_set_key_algorithm(&attributes, PSA_ALG_HMAC(PSA_ALG_SHA_256));
    psa_set_key_usage_flags(&attributes, PSA_KEY_USAGE_SIGN_MESSAGE);
    psa_status_t status = psa_generate_key(&attributes, key_id);
    psa_reset_key_attributes(&attributes);
    return status;
}

enum operation
{
    KEY_GENERATE,
    KEY_COMPUTE,
    KEY_DESTROY,
};

static psa_status_t run_request(enum operation operation, psa_key_id_t *key_id,
                                const uint8_t *message, size_t length, uint8_t *tag)
{
    const int32_t nsid = caller_nsid();
    if (nsid == DEFAULT_NSID)
    {
        return PSA_ERROR_NOT_PERMITTED;
    }

    /* dispatcher mutex를 미리 소유해 NSID가 활성인 상태의 대기를 막습니다. */
    k_mutex_lock(&tfm_mutex, K_FOREVER);
    k_sched_lock();
    /* 전용 직접 IRQ만 허용하고 일반 NS 인터럽트가 활성 NSID를 공유하지 않게 합니다. */
    const unsigned int irq_key = irq_lock();
    load_context(nsid);
    psa_status_t status;
    size_t tag_length = 0;
    switch (operation)
    {
        case KEY_GENERATE:
            status = generate_key(key_id);
            break;
        case KEY_COMPUTE:
            status = psa_mac_compute(*key_id, PSA_ALG_HMAC(PSA_ALG_SHA_256), message, length,
                                     tag, NUCODE_TFM_HMAC_SIZE, &tag_length);
            if (status == PSA_SUCCESS && tag_length != NUCODE_TFM_HMAC_SIZE)
            {
                status = PSA_ERROR_GENERIC_ERROR;
            }
            break;
        case KEY_DESTROY:
            status = psa_destroy_key(*key_id);
            break;
        default:
            status = PSA_ERROR_INVALID_ARGUMENT;
            break;
    }
    load_context(DEFAULT_NSID);
    irq_unlock(irq_key);
    k_sched_unlock();
    k_mutex_unlock(&tfm_mutex);
    return status;
}

int32_t z_impl_nucode_tfm_hmac_generate(uint32_t *key_id)
{
    if (key_id == NULL)
    {
        return PSA_ERROR_INVALID_ARGUMENT;
    }

    psa_key_id_t generated = PSA_KEY_ID_NULL;
    const psa_status_t status = run_request(KEY_GENERATE, &generated, NULL, 0, NULL);
    if (status == PSA_SUCCESS)
    {
        *key_id = generated;
    }
    return status;
}

int32_t z_impl_nucode_tfm_hmac_compute(uint32_t key_id, const uint8_t *message,
                                     size_t length, uint8_t *tag)
{
    if (length > NUCODE_TFM_HMAC_MAX_INPUT || (message == NULL && length != 0) || tag == NULL)
    {
        return PSA_ERROR_INVALID_ARGUMENT;
    }
    psa_key_id_t key = key_id;
    return run_request(KEY_COMPUTE, &key, message, length, tag);
}

int32_t z_impl_nucode_tfm_hmac_destroy(uint32_t key_id)
{
    psa_key_id_t key = key_id;
    return run_request(KEY_DESTROY, &key, NULL, 0, NULL);
}

static inline int32_t z_vrfy_nucode_tfm_hmac_generate(uint32_t *key_id)
{
    if (K_SYSCALL_MEMORY_WRITE(key_id, sizeof(*key_id)))
    {
        return PSA_ERROR_INVALID_ARGUMENT;
    }

    uint32_t generated = 0;
    psa_status_t status = z_impl_nucode_tfm_hmac_generate(&generated);
    if (status == PSA_SUCCESS && k_usermode_to_copy(key_id, &generated, sizeof(generated)) != 0)
    {
        (void)z_impl_nucode_tfm_hmac_destroy(generated);
        return PSA_ERROR_INVALID_ARGUMENT;
    }
    return status;
}
#include <zephyr/syscalls/nucode_tfm_hmac_generate_mrsh.c>

static inline int32_t z_vrfy_nucode_tfm_hmac_compute(uint32_t key_id,
                                                  const uint8_t *message, size_t length,
                                                  uint8_t *tag)
{
    uint8_t input[NUCODE_TFM_HMAC_MAX_INPUT];
    uint8_t output[NUCODE_TFM_HMAC_SIZE];
    if (length > sizeof(input) || K_SYSCALL_MEMORY_WRITE(tag, sizeof(output)) ||
        (length != 0 && k_usermode_from_copy(input, message, length) != 0))
    {
        return PSA_ERROR_INVALID_ARGUMENT;
    }

    const psa_status_t status = z_impl_nucode_tfm_hmac_compute(key_id, input, length, output);
    if (status == PSA_SUCCESS && k_usermode_to_copy(tag, output, sizeof(output)) != 0)
    {
        return PSA_ERROR_INVALID_ARGUMENT;
    }
    return status;
}
#include <zephyr/syscalls/nucode_tfm_hmac_compute_mrsh.c>

static inline int32_t z_vrfy_nucode_tfm_hmac_destroy(uint32_t key_id)
{
    return z_impl_nucode_tfm_hmac_destroy(key_id);
}
#include <zephyr/syscalls/nucode_tfm_hmac_destroy_mrsh.c>

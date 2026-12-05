/**
 * @file m34_psa_aead_signature.ino
 * @brief AES-GCM과 ECDSA의 정상 및 변조 거부를 확인하는 실기입니다.
 * SPDX-License-Identifier: MIT
 */
#include <NUCODE_Crypto.h>
#include <string.h>

namespace
{
    using namespace nucode::crypto;
    constexpr Bytes empty{nullptr, 0};

    template <size_t size>
    Bytes view(const uint8_t (&data)[size])
    {
        return {data, size};
    }

    bool check(const char *name, bool passed)
    {
        Serial.print("M34 ");
        Serial.print(passed ? "PASS " : "FAIL ");
        Serial.println(name);
        return passed;
    }

    bool rejectCiphertext(KeyId key, const AesGcmNonce &nonce, Bytes aad, Bytes ciphertext)
    {
        uint8_t output[17];
        const uint8_t cleared[16]{};
        memset(output, 0xa5, sizeof(output));
        size_t written = sizeof(output);
        const auto result = aes128GcmDecrypt(key, nonce, aad, ciphertext, output, sizeof(output), written);
        return result == Status::authenticationFailed && written == 0 &&
               memcmp(output, cleared, sizeof(cleared)) == 0 && output[16] == 0xa5;
    }

    void testAes()
    {
        // McGrew–Viega GCM 사양 Appendix B Test Case 2입니다.
        const Aes128Key publicTestKey{};
        const AesGcmNonce zeroNonce{};
        const uint8_t zeroBlock[16]{};
        const uint8_t knownAnswer[] = {
            0x03, 0x88, 0xda, 0xce, 0x60, 0xb6, 0xa3, 0x92, 0xf3, 0x28, 0xc2, 0xb9, 0x71, 0xb2, 0xfe, 0x78,
            0xab, 0x6e, 0x47, 0xd4, 0x2c, 0xec, 0x13, 0xbd, 0xf5, 0x3a, 0x67, 0xb2, 0x12, 0x57, 0xbd, 0xdf,
        };
        KeyId testKey = invalidKey;
        uint8_t ciphertext[sizeof(knownAnswer)]{};
        uint8_t recovered[sizeof(zeroBlock)]{};
        size_t written = 0;
        if (!check("AES_VECTOR_KEY_IMPORT", importAes128GcmKey(publicTestKey, testKey) == Status::ok))
        {
            return;
        }
        check("AES_VECTOR_ENCRYPT", aes128GcmEncrypt(testKey, zeroNonce, empty, view(zeroBlock),
                   ciphertext, sizeof(ciphertext), written) == Status::ok && written == sizeof(knownAnswer) &&
                   memcmp(ciphertext, knownAnswer, sizeof(ciphertext)) == 0);
        check("AES_VECTOR_DECRYPT", aes128GcmDecrypt(testKey, zeroNonce, empty, view(knownAnswer),
                   recovered, sizeof(recovered), written) == Status::ok && written == sizeof(zeroBlock) &&
                   memcmp(recovered, zeroBlock, sizeof(recovered)) == 0);
        check("AES_VECTOR_KEY_DESTROY", destroyKey(testKey) == Status::ok && testKey == invalidKey);

        KeyId key = invalidKey;
        if (!check("AES_KEY_GENERATE", generateAes128GcmKey(key) == Status::ok))
        {
            return;
        }
        AesGcmNonce nonce{};
        const uint8_t message[16] = {1, 2, 3, 4};
        const uint8_t aad[] = {5, 6, 7};
        const uint8_t changedAad[] = {5, 6, 8};
        const bool encrypted = randomBytes(nonce, sizeof(nonce)) == Status::ok &&
            aes128GcmEncrypt(key, nonce, view(aad), view(message), ciphertext, sizeof(ciphertext),
                             written) == Status::ok && written == sizeof(ciphertext);
        if (check("AES_ROUND_TRIP", encrypted &&
                  aes128GcmDecrypt(key, nonce, view(aad), view(ciphertext), recovered, sizeof(recovered),
                                   written) == Status::ok && written == sizeof(recovered) &&
                  memcmp(recovered, message, sizeof(message)) == 0))
        {
            ciphertext[0] ^= 1;
            check("AES_CIPHERTEXT_REJECTED_NO_PLAINTEXT", rejectCiphertext(key, nonce, view(aad), view(ciphertext)));
            ciphertext[0] ^= 1;
            ciphertext[sizeof(ciphertext) - 1] ^= 1;
            check("AES_TAG_REJECTED_NO_PLAINTEXT", rejectCiphertext(key, nonce, view(aad), view(ciphertext)));
            ciphertext[sizeof(ciphertext) - 1] ^= 1;
            check("AES_AAD_REJECTED_NO_PLAINTEXT", rejectCiphertext(key, nonce, view(changedAad), view(ciphertext)));
            nonce[0] ^= 1;
            check("AES_NONCE_REJECTED_NO_PLAINTEXT", rejectCiphertext(key, nonce, view(aad), view(ciphertext)));
            nonce[0] ^= 1;
            check("AES_SHORT_OUTPUT_REJECTED", aes128GcmDecrypt(key, nonce, view(aad), view(ciphertext),
                  recovered, sizeof(recovered) - 1, written) == Status::bufferTooSmall && written == 0);

            nonce[sizeof(nonce) - 1] ^= 1;
            uint8_t tagOnly[aesGcmTagSize]{};
            check("AES_EMPTY_PLAINTEXT", aes128GcmEncrypt(key, nonce, view(aad), empty,
                  tagOnly, sizeof(tagOnly), written) == Status::ok && written == sizeof(tagOnly) &&
                  aes128GcmDecrypt(key, nonce, view(aad), view(tagOnly), nullptr, 0, written) == Status::ok &&
                  written == 0);
        }
        const KeyId stale = key;
        check("AES_KEY_DESTROY", destroyKey(key) == Status::ok && key == invalidKey);
        check("AES_DELETED_KEY_REJECTED", aes128GcmDecrypt(stale, nonce, view(aad), view(ciphertext),
              recovered, sizeof(recovered), written) == Status::invalidKey && written == 0);
    }

    void testEcdsaVector()
    {
        // RFC 6979 A.2.5 (P-256, SHA-256, "sample")의 공개 키와 서명입니다.
        const uint8_t message[] = {'s', 'a', 'm', 'p', 'l', 'e'};
        const EcdsaP256PublicKey publicKey = {
            0x04, 0x60, 0xfe, 0xd4, 0xba, 0x25, 0x5a, 0x9d, 0x31, 0xc9, 0x61, 0xeb,
            0x74, 0xc6, 0x35, 0x6d, 0x68, 0xc0, 0x49, 0xb8, 0x92, 0x3b, 0x61, 0xfa,
            0x6c, 0xe6, 0x69, 0x62, 0x2e, 0x60, 0xf2, 0x9f, 0xb6, 0x79, 0x03, 0xfe,
            0x10, 0x08, 0xb8, 0xbc, 0x99, 0xa4, 0x1a, 0xe9, 0xe9, 0x56, 0x28, 0xbc,
            0x64, 0xf2, 0xf1, 0xb2, 0x0c, 0x2d, 0x7e, 0x9f, 0x51, 0x77, 0xa3, 0xc2,
            0x94, 0xd4, 0x46, 0x22, 0x99,
        };
        const EcdsaP256Signature signature = {
            0xef, 0xd4, 0x8b, 0x2a, 0xac, 0xb6, 0xa8, 0xfd, 0x11, 0x40, 0xdd, 0x9c,
            0xd4, 0x5e, 0x81, 0xd6, 0x9d, 0x2c, 0x87, 0x7b, 0x56, 0xaa, 0xf9, 0x91,
            0xc3, 0x4d, 0x0e, 0xa8, 0x4e, 0xaf, 0x37, 0x16, 0xf7, 0xcb, 0x1c, 0x94,
            0x2d, 0x65, 0x7c, 0x41, 0xd4, 0x36, 0xc7, 0xa1, 0xb6, 0xe2, 0x9f, 0x65,
            0xf3, 0xe9, 0x00, 0xdb, 0xb9, 0xaf, 0xf4, 0x06, 0x4d, 0xc4, 0xab, 0x2f,
            0x84, 0x3a, 0xcd, 0xa8,
        };
        KeyId verifier = invalidKey;
        if (check("ECDSA_VECTOR_KEY_IMPORT", importEcdsaP256PublicKey(publicKey, verifier) == Status::ok))
        {
            check("ECDSA_VECTOR_VERIFY", ecdsaP256Verify(verifier, view(message), signature) == Status::ok);
            check("ECDSA_VECTOR_KEY_DESTROY", destroyKey(verifier) == Status::ok);
        }
    }

    void testEcdsa()
    {
        const uint8_t message[] = {1, 2, 3, 4};
        const uint8_t changedMessage[] = {1, 2, 3, 5};
        KeyId signer = invalidKey;
        KeyId verifier = invalidKey;
        if (!check("ECDSA_KEY_GENERATE", generateEcdsaP256Key(signer) == Status::ok))
        {
            return;
        }

        EcdsaP256PublicKey publicKey{};
        EcdsaP256Signature signature{};
        const bool signedMessage = check("ECDSA_SIGN", ecdsaP256Sign(signer, view(message), signature) == Status::ok);
        if (signedMessage)
        {
            check("ECDSA_KEY_PAIR_VERIFY", ecdsaP256Verify(signer, view(message), signature) == Status::ok);
        }
        const bool exported = check("ECDSA_PUBLIC_KEY_EXPORT",
                                    exportEcdsaP256PublicKey(signer, publicKey) == Status::ok && publicKey[0] == 0x04);
        if (exported &&
            check("ECDSA_PUBLIC_KEY_IMPORT", importEcdsaP256PublicKey(publicKey, verifier) == Status::ok))
        {
            if (signedMessage)
            {
                check("ECDSA_VERIFY", ecdsaP256Verify(verifier, view(message), signature) == Status::ok);
                check("ECDSA_MESSAGE_REJECTED",
                      ecdsaP256Verify(verifier, view(changedMessage), signature) == Status::authenticationFailed);
                signature[sizeof(signature) - 1] ^= 1;
                check("ECDSA_SIGNATURE_REJECTED",
                      ecdsaP256Verify(verifier, view(message), signature) == Status::authenticationFailed);
                signature[sizeof(signature) - 1] ^= 1;
            }
            check("ECDSA_SIGN_WITH_PUBLIC_KEY_REJECTED",
                  ecdsaP256Sign(verifier, view(message), signature) == Status::invalidKey);
            check("ECDSA_PUBLIC_KEY_DESTROY", destroyKey(verifier) == Status::ok && verifier == invalidKey);
        }
        const KeyId stale = signer;
        check("ECDSA_PRIVATE_KEY_DESTROY", destroyKey(signer) == Status::ok && signer == invalidKey);
        check("ECDSA_DELETED_KEY_REJECTED", ecdsaP256Sign(stale, view(message), signature) == Status::invalidKey);
    }
}

void setup()
{
    Serial.begin(115200);
}

void loop()
{
    if (Serial.read() == 'T')
    {
        if (check("CRYPTO_INIT", nucode::crypto::begin() == nucode::crypto::Status::ok))
        {
            testAes();
            testEcdsaVector();
            testEcdsa();
        }
        Serial.println("M34 END");
    }
    delay(1);
}

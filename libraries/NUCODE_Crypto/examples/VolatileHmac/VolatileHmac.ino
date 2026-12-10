/** @nucode_example_setup_begin
 * @brief 이 블록은 `libraries/example-metadata.json`에서 생성한 Arduino IDE 설정 안내입니다.
 * @par 목적
 * 난수 메시지를 만들고 임시 키로 HMAC-SHA-256을 계산한 뒤 키를 삭제합니다.
 * @par Board
 * NU54VDK (nRF54L15, Zephyr)
 * @par Feature set
 * 기본 권장: Standard peripherals (`standard`)
 * 호환 대안: 없음
 * @par 보드와 역할
 * 1대 — 1) VolatileHmac 실행 보드
 * @par Serial Monitor
 * 115200 baud
 * @par 필수 sidecar
 * 없음
 * @par Upload probe
 * NU54VDK의 CMSIS-DAP은 한 대일 때 자동 선택합니다. Nordic nRF54L15 DK는 온보드 J-Link를 선택합니다.
 * @par 추가 조건
 * nRF Connect SDK 3.4.2
 * @par 준비물
 * - NU54VDK 타깃을 실행할 보드 1대
 * - nRF Connect SDK 3.4.2
 * @par 설정
 * - Tools → Feature set에서 `standard` profile을 선택합니다.
 * - Serial Monitor는 115200 baud로 엽니다.
 * @par 실행 순서
 * - 권장 profile로 현재 Sketch와 metadata에 적힌 각 peer 역할 Sketch를 빌드합니다.
 * - J-Link를 사용하거나 CMSIS-DAP이 여러 대이면 `NUCODE_PROBE_UID`에 대상 일련번호를 지정한 환경에서 IDE 또는 CLI를 실행합니다.
 * - peer·외장 조건을 먼저 준비한 뒤 reset 또는 예제에 명시된 입력으로 실행합니다.
 * @par 성공 출력
 * - Serial 문구 `HMAC created and volatile key deleted.`를 포함한 정상 상태 전이를 확인합니다.
 * @par 흔한 오류
 * - 권장 profile과 sidecar가 다르면 기능·Kconfig가 빠질 수 있으므로 먼저 설정을 다시 확인합니다.
 * - CMSIS-DAP이 여러 대이거나 J-Link의 일련번호를 생략하면 업로드 대상을 선택할 수 없습니다.
 * - `PSA initialization or random generation failed.` 출력은 실패이며 원인을 확인한 뒤 재시작합니다.
 * - `Volatile key generation failed.` 출력은 실패이며 원인을 확인한 뒤 재시작합니다.
 * - `HMAC calculation or key deletion failed.` 출력은 실패이며 원인을 확인한 뒤 재시작합니다.
 * @par 다음 예제
 * - `NUCODE_NU54DK/AnalogChannels`
 * - `NUCODE_NU54DK/AnalogReadA0`
 * @par 종료와 재시작
 * - 예제의 stop/end/disconnect 또는 유한 완료 흐름 뒤 오류와 자원 반환을 확인합니다.
 * - 실패 문구와 driver 상태를 확인한 뒤 명시적 reset 또는 예제의 재시작 흐름을 사용합니다.
 * @par 보안
 * - volatile_key_demo
 * - 임시 키를 삭제하고 키 원본과 난수는 출력하지 않습니다.
 * @par 제한
 * - Compile·Host 검사는 실제 보드 runtime 또는 외부 제품 상호운용 PASS를 대신하지 않습니다.
 * - 목적과 metadata 조건 밖의 성능·동시성·정밀도는 이 예제의 보증 범위가 아닙니다.
 * @par Negative
 * - wrong_profile_or_missing_sidecar
 * - missing_or_wrong_role_peer
 * - startup_or_runtime_error_reported
 * @par Traceability
 * Recipe `crypto`; 내부 증거 ID는 metadata에서 관리합니다.
 * 이 프로젝트에서 작성한 예제의 원본 기준은 NCS `f0b8ad4c737745efc407b294d99fbc2279ea09a1`, Zephyr `9133dab6b066f9d43a04aa6f645473f499d97522`입니다.
 * build `clean_installed_compile_required`, runtime `procedure_documented_not_physical_pass`
 * @par Metadata
 * identity `NUCODE_Crypto/VolatileHmac`, sha256 `72486b23c661d8847512832230618b49a1c7af373223f1edf8b7d77260e010eb`
 * @nucode_example_setup_end */

/**
 * @file VolatileHmac.ino
 * @brief 난수 메시지를 만들고 임시 키로 HMAC-SHA-256을 계산한 뒤 키를 삭제합니다.
 * SPDX-License-Identifier: MIT
 */
#include <NUCODE_Crypto.h>

void setup()
{
    using namespace nucode::crypto;
    Serial.begin(115200);
    delay(1500);

    uint8_t message[16]{};
    if (begin() != Status::ok || randomBytes(message, sizeof(message)) != Status::ok)
    {
        Serial.println("PSA initialization or random generation failed.");
        return;
    }

    KeyId key = invalidKey;
    if (generateHmacSha256Key(key) != Status::ok)
    {
        Serial.println("Volatile key generation failed.");
        return;
    }

    HmacSha256Tag tag{};
    const auto operation = hmacSha256(key, message, sizeof(message), tag);
    const auto cleanup = destroyKey(key);
    if (operation != Status::ok || cleanup != Status::ok)
    {
        Serial.println("HMAC calculation or key deletion failed.");
        return;
    }
    Serial.println("HMAC created and volatile key deleted.");
}

void loop()
{
    delay(1000);
}

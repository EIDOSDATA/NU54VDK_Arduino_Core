/** @nucode_example_setup_begin
 * @brief 이 블록은 `libraries/example-metadata.json`에서 생성한 Arduino IDE 설정 안내입니다.
 * @par 목적
 * NU54VDK의 영속 저장소에 부팅 횟수를 기록하고 읽거나 삭제합니다.
 * @par Board
 * NU54VDK (nRF54L15, Zephyr)
 * @par Feature set
 * 기본 권장: Standard peripherals (`standard`)
 * 호환 대안: 없음
 * @par 보드와 역할
 * 1대 — 1) SettingsStorage 실행 보드
 * @par Serial Monitor
 * 115200 baud
 * @par 필수 sidecar
 * 없음
 * @par Upload probe
 * NU54VDK의 CMSIS-DAP은 한 대일 때 자동 선택합니다. Nordic nRF54L15 DK는 온보드 J-Link를 선택합니다.
 * @par 추가 조건
 * 추가 조건 없음
 * @par 준비물
 * - NU54VDK 타깃을 실행할 보드 1대
 * @par 설정
 * - Tools → Feature set에서 `standard` profile을 선택합니다.
 * - Serial Monitor는 115200 baud로 엽니다.
 * @par 실행 순서
 * - 권장 profile로 현재 Sketch와 metadata에 적힌 각 peer 역할 Sketch를 빌드합니다.
 * - J-Link를 사용하거나 CMSIS-DAP이 여러 대이면 `NUCODE_PROBE_UID`에 대상 일련번호를 지정한 환경에서 IDE 또는 CLI를 실행합니다.
 * - peer·외장 조건을 먼저 준비한 뒤 reset 또는 예제에 명시된 입력으로 실행합니다.
 * @par 성공 출력
 * - Serial 문구 `boot count not found`를 포함한 정상 상태 전이를 확인합니다.
 * - Serial 문구 `boot count deleted`를 포함한 정상 상태 전이를 확인합니다.
 * @par 흔한 오류
 * - 권장 profile과 sidecar가 다르면 기능·Kconfig가 빠질 수 있으므로 먼저 설정을 다시 확인합니다.
 * - CMSIS-DAP이 여러 대이거나 J-Link의 일련번호를 생략하면 업로드 대상을 선택할 수 없습니다.
 * - `storage init failed` 출력은 실패이며 원인을 확인한 뒤 재시작합니다.
 * - `storage read failed` 출력은 실패이며 원인을 확인한 뒤 재시작합니다.
 * - `storage write failed` 출력은 실패이며 원인을 확인한 뒤 재시작합니다.
 * @par 다음 예제
 * - `NUCODE_NU54DK/SPI00RuntimePins`
 * - `NUCODE_NU54DK/SystemOffWake`
 * @par 종료와 재시작
 * - 예제의 stop/end/disconnect 또는 유한 완료 흐름 뒤 오류와 자원 반환을 확인합니다.
 * - 실패 문구와 driver 상태를 확인한 뒤 명시적 reset 또는 예제의 재시작 흐름을 사용합니다.
 * @par 보안
 * - no_security_property_claimed
 * - 이 예제는 별도의 보안 속성을 주장하지 않습니다.
 * @par 제한
 * - Compile·Host 검사는 실제 보드 runtime 또는 외부 제품 상호운용 PASS를 대신하지 않습니다.
 * - 목적과 metadata 조건 밖의 성능·동시성·정밀도는 이 예제의 보증 범위가 아닙니다.
 * @par Negative
 * - wrong_profile_or_missing_sidecar
 * - missing_or_wrong_role_peer
 * - startup_or_runtime_error_reported
 * @par Traceability
 * Recipe `storage`; 내부 증거 ID는 metadata에서 관리합니다.
 * 이 프로젝트에서 작성한 예제의 원본 기준은 NCS `99553055607b2e9885fbc80ccd11fa9da81c2df0`, Zephyr `bf801e4e3d19e1ffa76164346480cb7734dd2800`입니다.
 * build `clean_installed_compile_required`, runtime `procedure_documented_not_physical_pass`
 * @par Metadata
 * identity `NUCODE_NU54DK/SettingsStorage`, sha256 `158962820bc8511cdfed6b564bd2cc8ff9ec184af0bf7e08558fd32d9261e987`
 * @nucode_example_setup_end */

/**
 * @file SettingsStorage.ino
 * @brief NU54VDK의 영속 저장소에 부팅 횟수를 기록하고 읽거나 삭제합니다.
 * @details Serial Monitor(115200 baud)에서 `r`로 저장된 횟수를 읽습니다.
 * 전원을 다시 켜면 횟수가 하나 늘어납니다. `d`로 값을 삭제하고 재부팅
 * 전에 `r`을 다시 보내면 `boot count not found`가 표시됩니다.
 *
 * SPDX-License-Identifier: MIT
 */

#include <NUCODE_NU54DK.h>

#include <stdio.h>

using nucode::nu54dk::Error;

namespace
{
    constexpr char boot_count_key[] = "example.boot-count";
    bool storage_ready = false;

    Error readBootCount(std::uint32_t &count)
    {
        std::size_t length = 0U;
        const Error result = NU54DK.storageGet(boot_count_key, &count, sizeof(count), length);
        if (result == Error::none && length != sizeof(count))
        {
            return Error::driver_error;
        }
        return result;
    }

    void printBootCount(const char *label, std::uint32_t count)
    {
        char message[48] = {};
        snprintf(message, sizeof(message), "%s%lu", label, static_cast<unsigned long>(count));
        Serial.println(message);
    }
}

void setup()
{
    Serial.begin(115200);
    delay(200);

    storage_ready = NU54DK.storageBegin() == Error::none;
    if (!storage_ready)
    {
        Serial.println("storage init failed");
        return;
    }

    std::uint32_t boot_count = 0U;
    const Error load_result = readBootCount(boot_count);
    if (load_result != Error::none && load_result != Error::not_found)
    {
        Serial.println("storage read failed");
        return;
    }
    ++boot_count;

    if (NU54DK.storagePut(boot_count_key, &boot_count, sizeof(boot_count)) == Error::none)
    {
        printBootCount("stored boot count=", boot_count);
    }
    else
    {
        Serial.println("storage write failed");
    }
}

void loop()
{
    if (storage_ready && Serial.available() > 0)
    {
        const int command = Serial.read();
        if (command == 'r')
        {
            std::uint32_t count = 0U;
            const Error result = readBootCount(count);
            if (result == Error::none)
            {
                printBootCount("boot count=", count);
            }
            else if (result == Error::not_found)
            {
                Serial.println("boot count not found");
            }
            else
            {
                Serial.println("storage read failed");
            }
        }
        else if (command == 'd')
        {
            if (NU54DK.storageRemove(boot_count_key) == Error::none)
            {
                Serial.println("boot count deleted");
            }
            else
            {
                Serial.println("storage delete failed");
            }
        }
    }
    delay(10);
}

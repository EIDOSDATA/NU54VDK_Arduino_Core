/** @nucode_example_setup_begin
 * @brief 이 블록은 `libraries/example-metadata.json`에서 생성한 Arduino IDE 설정 안내입니다.
 * @par 목적
 * 검색한 서로 다른 두 periodic advertiser에 bounded sync를 생성합니다.
 * @par Board
 * NU54VDK (nRF54L15, Zephyr)
 * @par Feature set
 * 기본 권장: BLE NUS (`ble`)
 * 호환 대안: 없음
 * @par 보드와 역할
 * 3대 — 1) PeriodicAdvertiser 첫 번째 송신기; 2) PeriodicAdvertiser 두 번째 송신기; 3) MultiplePeriodicSyncs (scanner)
 * @par Serial Monitor
 * 115200 baud
 * @par 필수 sidecar
 * prj.conf
 * @par Upload probe
 * NU54VDK의 CMSIS-DAP은 한 대일 때 자동 선택합니다. Nordic nRF54L15 DK는 온보드 J-Link를 선택합니다.
 * @par 추가 조건
 * 두 advertiser는 서로 다른 주소와 SID를 사용해야 합니다.
 * @par 준비물
 * - NU54VDK 타깃을 실행할 보드 3대
 * - 두 advertiser는 서로 다른 주소와 SID를 사용해야 합니다.
 * @par 설정
 * - Tools → Feature set에서 `ble` profile을 선택합니다.
 * - Sketch 폴더의 sidecar를 함께 설치합니다: prj.conf
 * - Serial Monitor는 115200 baud로 엽니다.
 * @par 실행 순서
 * - 권장 profile로 현재 Sketch와 metadata에 적힌 각 peer 역할 Sketch를 빌드합니다.
 * - J-Link를 사용하거나 CMSIS-DAP이 여러 대이면 `NUCODE_PROBE_UID`에 대상 일련번호를 지정한 환경에서 IDE 또는 CLI를 실행합니다.
 * - peer·외장 조건을 먼저 준비한 뒤 reset 또는 예제에 명시된 입력으로 실행합니다.
 * @par 성공 출력
 * - Serial 문구 `two periodic syncs created`를 포함한 정상 상태 전이를 확인합니다.
 * @par 흔한 오류
 * - 권장 profile과 sidecar가 다르면 기능·Kconfig가 빠질 수 있으므로 먼저 설정을 다시 확인합니다.
 * - CMSIS-DAP이 여러 대이거나 J-Link의 일련번호를 생략하면 업로드 대상을 선택할 수 없습니다.
 * - `periodic scan start failed` 출력은 실패이며 원인을 확인한 뒤 재시작합니다.
 * - `periodic sync create failed` 출력은 실패이며 원인을 확인한 뒤 재시작합니다.
 * @par 다음 예제
 * - `NUCODE_BLE/NordicChannelSurvey`
 * - `NUCODE_BLE/NordicConnectionEventQos`
 * @par 종료와 재시작
 * - 예제의 stop/end/disconnect 또는 유한 완료 흐름 뒤 오류와 자원 반환을 확인합니다.
 * - 실패 문구와 driver 상태를 확인한 뒤 명시적 reset 또는 예제의 재시작 흐름을 사용합니다.
 * @par 보안
 * - wireless_example_no_implicit_security_claim
 * - 무선 연결 성공만으로 인증·암호화·상호운용 보안을 주장하지 않습니다.
 * @par 제한
 * - Compile·Host 검사는 실제 보드 runtime 또는 외부 제품 상호운용 PASS를 대신하지 않습니다.
 * - 목적과 metadata 조건 밖의 성능·동시성·정밀도는 이 예제의 보증 범위가 아닙니다.
 * @par Negative
 * - wrong_profile_or_missing_sidecar
 * - missing_or_wrong_role_peer
 * - startup_or_runtime_error_reported
 * @par Traceability
 * Recipe `ble_advertising_scanning`; 내부 증거 ID는 metadata에서 관리합니다.
 * 이 프로젝트에서 작성한 예제의 원본 기준은 NCS `99553055607b2e9885fbc80ccd11fa9da81c2df0`, Zephyr `bf801e4e3d19e1ffa76164346480cb7734dd2800`입니다.
 * build `clean_installed_compile_required`, runtime `procedure_documented_not_physical_pass`
 * @par Metadata
 * identity `NUCODE_BLE/MultiplePeriodicSyncs`, sha256 `61b2f22f20098187f7dbaadf174e8ef5666ffea65238333d1f5e6b37fd24641f`
 * @nucode_example_setup_end */

/**
 * @file MultiplePeriodicSyncs.ino
 * @brief 검색한 서로 다른 두 periodic advertiser에 bounded sync를 생성합니다.
 */

#include <NUCODE_BLE.h>

nucode::ble::BLEScanResult candidates[2];
nucode::ble::BLEPeriodicSyncHandle syncs[2];
size_t candidateCount = 0U;

/** @brief 서로 다른 주소·SID의 periodic advertiser를 두 개까지 보존합니다. */
void onScanResult(const nucode::ble::BLEScanResult &result, void *context)
{
    static_cast<void>(context);
    if (result.periodic_interval == 0U || candidateCount >= 2U)
    {
        return;
    }
    for (size_t index = 0U; index < candidateCount; ++index)
    {
        if (candidates[index].address == result.address &&
            candidates[index].sid == result.sid)
        {
            return;
        }
    }
    candidates[candidateCount++] = result;
}

void setup()
{
    Serial.begin(115200);
    BLEScan.onResult(onScanResult);
    if (!BLEDevice.begin("NU54-MULTI-SYNC") || !BLEScan.startExtended(false))
    {
        Serial.println("periodic scan start failed");
    }
}

void loop()
{
    BLEDevice.poll();
    if (candidateCount == 2U && !syncs[0].valid())
    {
        static_cast<void>(BLEScan.stop());
        for (size_t index = 0U; index < 2U; ++index)
        {
            if (!BLEPeriodicAdvertising.createSync(candidates[index].address,
                                                   candidates[index].sid, syncs[index]))
            {
                Serial.println("periodic sync create failed");
                return;
            }
        }
        Serial.println("two periodic syncs created");
    }
}

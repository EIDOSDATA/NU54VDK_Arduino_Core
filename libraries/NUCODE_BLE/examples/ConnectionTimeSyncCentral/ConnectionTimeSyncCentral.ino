/** @nucode_example_setup_begin
 * @brief 이 블록은 `libraries/example-metadata.json`에서 생성한 Arduino IDE 설정 안내입니다.
 * @par 목적
 * central controller clock의 anchor point와 event counter를 출력합니다.
 * @par Board
 * NU54VDK (nRF54L15, Zephyr)
 * @par Feature set
 * 기본 권장: BLE NUS (`ble`)
 * 호환 대안: 없음
 * @par 보드와 역할
 * 2대 — 1) ConnectionTimeSyncCentral (central); 2) ConnectionTimeSyncPeripheral (peripheral)
 * @par Serial Monitor
 * 115200 baud
 * @par 필수 sidecar
 * prj.conf
 * @par Upload probe
 * NU54VDK의 CMSIS-DAP은 한 대일 때 자동 선택합니다. Nordic nRF54L15 DK는 온보드 J-Link를 선택합니다.
 * @par 추가 조건
 * 두 controller clock domain을 직접 동일시하지 말고 application transport로 기준 anchor를 교환합니다.
 * @par 준비물
 * - NU54VDK 타깃을 실행할 보드 2대
 * - 두 controller clock domain을 직접 동일시하지 말고 application transport로 기준 anchor를 교환합니다.
 * @par 설정
 * - Tools → Feature set에서 `ble` profile을 선택합니다.
 * - Sketch 폴더의 sidecar를 함께 설치합니다: prj.conf
 * - Serial Monitor는 115200 baud로 엽니다.
 * @par 실행 순서
 * - 권장 profile로 현재 Sketch와 metadata에 적힌 각 peer 역할 Sketch를 빌드합니다.
 * - J-Link를 사용하거나 CMSIS-DAP이 여러 대이면 `NUCODE_PROBE_UID`에 대상 일련번호를 지정한 환경에서 IDE 또는 CLI를 실행합니다.
 * - peer·외장 조건을 먼저 준비한 뒤 reset 또는 예제에 명시된 입력으로 실행합니다.
 * @par 성공 출력
 * - Serial Monitor에서 오류 문구 없이 목적 기능의 상태 전이가 완료되는지 확인합니다.
 * @par 흔한 오류
 * - 권장 profile과 sidecar가 다르면 기능·Kconfig가 빠질 수 있으므로 먼저 설정을 다시 확인합니다.
 * - CMSIS-DAP이 여러 대이거나 J-Link의 일련번호를 생략하면 업로드 대상을 선택할 수 없습니다.
 * - `Time sync central start failed` 출력은 실패이며 원인을 확인한 뒤 재시작합니다.
 * @par 다음 예제
 * - `NUCODE_BLE/ConnectionTimeSyncPeripheral`
 * - `NUCODE_BLE/CustomGattCentral`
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
 * Recipe `ble_link_control`; 내부 증거 ID는 metadata에서 관리합니다.
 * 이 프로젝트에서 작성한 예제의 원본 기준은 NCS `99553055607b2e9885fbc80ccd11fa9da81c2df0`, Zephyr `bf801e4e3d19e1ffa76164346480cb7734dd2800`입니다.
 * build `clean_installed_compile_required`, runtime `procedure_documented_not_physical_pass`
 * @par Metadata
 * identity `NUCODE_BLE/ConnectionTimeSyncCentral`, sha256 `fce2c71a8da44887c8b8ab88f9c029180e517574285f9c5708ab5f602e4a3e05`
 * @nucode_example_setup_end */

/**
 * @file ConnectionTimeSyncCentral.ino
 * @brief central controller clock의 anchor point와 event counter를 출력합니다.
 */

#include <NUCODE_BLE.h>

#include <stdio.h>

bool peerFound = false;
nucode::ble::BLEAddress peerAddress;

/** @brief time-sync peripheral 주소를 보존합니다. */
void onScanResult(const nucode::ble::BLEScanResult &result, void *context)
{
    static_cast<void>(context);
    if (!peerFound)
    {
        peerAddress = result.address;
        peerFound = true;
    }
}

/** @brief controller clock 도메인의 anchor timestamp를 출력합니다. */
void onAnchor(const nucode::ble::BLENordicAnchorPointReport &report, void *context)
{
    static_cast<void>(context);
    char message[80] = {};
    snprintf(message, sizeof(message), "Central anchor event/time us: %u/%llu",
             report.event_counter,
             static_cast<unsigned long long>(report.controller_clock_us));
    Serial.println(message);
}

void setup()
{
    Serial.begin(115200);
    BLEScan.onResult(onScanResult);
    BLENordic.onAnchorPoint(onAnchor);
    if (!BLEDevice.begin("NU54-SYNC-C") ||
        !BLENordic.setAnchorPointReports(true) ||
        !BLEScan.filterName("NU54-SYNC-P") || !BLEScan.start(true))
    {
        Serial.println("Time sync central start failed");
    }
}

void loop()
{
    BLEDevice.poll();
    if (peerFound && !BLEConnection.connected() && !BLEConnection.connecting())
    {
        peerFound = false;
        static_cast<void>(BLEConnection.connect(peerAddress));
    }
}

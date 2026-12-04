/** @nucode_example_setup_begin
 * @brief 이 블록은 `libraries/example-metadata.json`에서 생성한 Arduino IDE 설정 안내입니다.
 * @par 목적
 * 연결된 peer가 전달하는 PAST sync를 받고 periodic report를 출력합니다.
 * @par Board
 * NU54VDK (nRF54L15, Zephyr)
 * @par Feature set
 * 기본 권장: BLE NUS (`ble`)
 * 호환 대안: 없음
 * @par 보드와 역할
 * 2대 — 1) PastSender (sender); 2) PastReceiver (receiver)
 * @par Serial Monitor
 * 115200 baud
 * @par 필수 sidecar
 * 없음
 * @par Upload probe
 * NU54VDK의 CMSIS-DAP은 한 대일 때 자동 선택합니다. Nordic nRF54L15 DK는 온보드 J-Link를 선택합니다.
 * @par 추가 조건
 * 추가 조건 없음
 * @par 준비물
 * - NU54VDK 타깃을 실행할 보드 2대
 * @par 설정
 * - Tools → Feature set에서 `ble` profile을 선택합니다.
 * - Serial Monitor는 115200 baud로 엽니다.
 * @par 실행 순서
 * - 권장 profile로 현재 Sketch와 metadata에 적힌 각 peer 역할 Sketch를 빌드합니다.
 * - J-Link를 사용하거나 CMSIS-DAP이 여러 대이면 `NUCODE_PROBE_UID`에 대상 일련번호를 지정한 환경에서 IDE 또는 CLI를 실행합니다.
 * - peer·외장 조건을 먼저 준비한 뒤 reset 또는 예제에 명시된 입력으로 실행합니다.
 * @par 성공 출력
 * - Serial 문구 `PAST sync received`를 포함한 정상 상태 전이를 확인합니다.
 * - Serial 문구 `PAST periodic bytes=`를 포함한 정상 상태 전이를 확인합니다.
 * @par 흔한 오류
 * - 권장 profile과 sidecar가 다르면 기능·Kconfig가 빠질 수 있으므로 먼저 설정을 다시 확인합니다.
 * - CMSIS-DAP이 여러 대이거나 J-Link의 일련번호를 생략하면 업로드 대상을 선택할 수 없습니다.
 * - `PAST subscription failed` 출력은 실패이며 원인을 확인한 뒤 재시작합니다.
 * - `PAST receiver setup failed` 출력은 실패이며 원인을 확인한 뒤 재시작합니다.
 * - `PAST receiver advertising restart failed` 출력은 실패이며 원인을 확인한 뒤 재시작합니다.
 * @par 다음 예제
 * - `NUCODE_BLE/PastSender`
 * - `NUCODE_BLE/PathLossMonitorCentral`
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
 * identity `NUCODE_BLE/PastReceiver`, sha256 `9ce0f47302db3e5521fae41da9527b7be3db9bda07caf9323b75117bab5904f2`
 * @nucode_example_setup_end */

/**
 * @file PastReceiver.ino
 * @brief 연결된 peer가 전달하는 PAST sync를 받고 periodic report를 출력합니다.
 *
 * `PeriodicAdvertiser`와 `PastSender`를 각각 다른 보드에서 실행합니다.
 */

#include <NUCODE_BLE.h>

nucode::ble::BLEConnectionHandle senderLink;
nucode::ble::BLEPeriodicSyncHandle transferredSync;
bool restartAdvertising = false;

/** @brief PAST 구독과 전달된 sync handle을 link별 event에서 처리합니다. */
void onBleEvent(const nucode::ble::BLEEventInfo &information, void *context)
{
    static_cast<void>(context);
    if (information.event == nucode::ble::BLEEvent::connected &&
        information.role == nucode::ble::BLELinkRole::peripheral)
    {
        senderLink = information.connection;
        if (!BLEPeriodicAdvertising.subscribeTransfers(senderLink))
        {
            Serial.println("PAST subscription failed");
        }
    }
    else if (information.event == nucode::ble::BLEEvent::periodic_sync_synchronized)
    {
        transferredSync = information.periodic_sync;
        Serial.println("PAST sync received");
    }
    else if (information.event == nucode::ble::BLEEvent::disconnected &&
             information.connection == senderLink)
    {
        senderLink = nucode::ble::BLEConnectionHandle{};
        restartAdvertising = true;
    }
}

/** @brief 전달받은 sync의 bounded periodic report 길이를 출력합니다. */
void onPeriodicReport(const nucode::ble::BLEPeriodicReport &report, void *context)
{
    static_cast<void>(context);
    if (report.sync == transferredSync)
    {
        Serial.print("PAST periodic bytes=");
        Serial.println(report.payload_length);
    }
}

void setup()
{
    Serial.begin(115200);
    BLEDevice.onEventInfo(onBleEvent);
    BLEPeriodicAdvertising.onReport(onPeriodicReport);
    if (!BLEDevice.begin("NU54-PAST-RX") || !BLEAdvertising.clear() ||
        !BLEAdvertising.setConnectable(true) || !BLEAdvertising.start())
    {
        Serial.println("PAST receiver setup failed");
    }
}

void loop()
{
    BLEDevice.poll();
    if (restartAdvertising && !BLEConnection.connected(senderLink))
    {
        restartAdvertising = false;
        if (!BLEAdvertising.start())
        {
            Serial.println("PAST receiver advertising restart failed");
        }
    }
}

/** @nucode_example_setup_begin
 * @brief 이 블록은 `libraries/example-metadata.json`에서 생성한 Arduino IDE 설정 안내입니다.
 * @par 목적
 * category별 사용자 알림을 ANS로 전송합니다.
 * @par Board
 * NU54VDK (nRF54L15, Zephyr)
 * @par Feature set
 * 기본 권장: BLE NUS (`ble`)
 * 호환 대안: 없음
 * @par 보드와 역할
 * 2대 — 1) ANS alert server; 2) Kind::alert로 설정한 StandardCollector
 * @par Serial Monitor
 * 115200 baud
 * @par 필수 sidecar
 * 없음
 * @par Upload probe
 * NU54VDK의 CMSIS-DAP은 한 대일 때 자동 선택합니다. Nordic nRF54L15 DK는 온보드 J-Link를 선택합니다.
 * @par 추가 조건
 * collector가 email category와 CCC를 허용한 뒤에만 알림을 받습니다. ANCS/Apple 알림 연동과는 다른 표준 ANS입니다.
 * @par 준비물
 * - NU54VDK 타깃을 실행할 보드 2대
 * - collector가 email category와 CCC를 허용한 뒤에만 알림을 받습니다. ANCS/Apple 알림 연동과는 다른 표준 ANS입니다.
 * @par 설정
 * - Tools → Feature set에서 `ble` profile을 선택합니다.
 * - Serial Monitor는 115200 baud로 엽니다.
 * @par 실행 순서
 * - 권장 profile로 현재 Sketch와 metadata에 적힌 각 peer 역할 Sketch를 빌드합니다.
 * - J-Link를 사용하거나 CMSIS-DAP이 여러 대이면 `NUCODE_PROBE_UID`에 대상 일련번호를 지정한 환경에서 IDE 또는 CLI를 실행합니다.
 * - peer·외장 조건을 먼저 준비한 뒤 reset 또는 예제에 명시된 입력으로 실행합니다.
 * @par 성공 출력
 * - Serial 문구 `alert queued`를 포함한 정상 상태 전이를 확인합니다.
 * @par 흔한 오류
 * - 권장 profile과 sidecar가 다르면 기능·Kconfig가 빠질 수 있으므로 먼저 설정을 다시 확인합니다.
 * - CMSIS-DAP이 여러 대이거나 J-Link의 일련번호를 생략하면 업로드 대상을 선택할 수 없습니다.
 * @par 다음 예제
 * - `NUCODE_BLE_Profiles/BondManagement`
 * - `NUCODE_BLE_Profiles/GlucoseSensor`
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
 * Recipe `ble_profiles_and_ecosystems`; 내부 증거 ID는 metadata에서 관리합니다.
 * 이 프로젝트에서 작성한 예제의 원본 기준은 NCS `99553055607b2e9885fbc80ccd11fa9da81c2df0`, Zephyr `bf801e4e3d19e1ffa76164346480cb7734dd2800`입니다.
 * build `clean_installed_compile_required`, runtime `procedure_documented_not_physical_pass`
 * @par Metadata
 * identity `NUCODE_BLE_Profiles/AlertSensor`, sha256 `6a7d8471a7eafa0e794f8b2259f6297e9bb513261508c6bcf8d4f58490d8d645`
 * @nucode_example_setup_end */

/**
 * @file AlertSensor.ino
 * @brief category별 사용자 알림을 ANS로 전송합니다.
 * @par 목적
 * 각 link의 control point 허용 category를 분리해 email 알림을 보냅니다.
 * @par 준비물
 * NU54VDK 2대와 StandardCollector(Kind::alert).
 * @par 설정
 * Feature set BLE NUS, 115200 baud, 별도 장치 없음.
 * @par 실행 순서
 * server와 collector를 시작하고 60초 동안 synthetic email 알림을 관찰합니다.
 * @par 성공 출력
 * alert queued와 collector의 decoded measurement: example email.
 * @par 흔한 오류
 * CCC 구독과 category enable 둘 다 필요합니다. 아직 준비 안 된 link의 send는 false입니다.
 * @par 다음 예제
 * StandardSensor, StandardCollector의 ANS control point 흐름을 참고합니다.
 */
#include <NUCODE_BLE_Profiles.h>
using namespace nucode::ble;
using namespace nucode::ble::profiles;
AlertService alerts;
bool running = false;
uint32_t startedAt = 0U;
uint32_t previousAt = 0U;
void setup()
{
    Serial.begin(115200);
    running = alerts.begin() && BLEDevice.begin("NU54-ALERT") && BLEAdvertising.clear() &&
              BLEAdvertising.addServiceUuid(BLEUuid(0x1811U)) && BLEAdvertising.start();
    startedAt = millis();
    Serial.println(running ? "alert ready" : "alert start failed");
}
void loop()
{
    if (!running)
    {
        return;
    }
    BLEDevice.poll();
    alerts.poll();
    if (millis() - startedAt >= 60000U)
    {
        BLEDevice.end();
        running = false;
        return;
    }
    if (millis() - previousAt >= 2000U)
    {
        previousAt = millis();
        Alert message{1U, 1U, "example email"};
        const auto peer = BLEConnection.handle(BLELinkRole::peripheral);
        if (alerts.send(peer, message))
        {
            Serial.println("alert queued");
        }
    }
}

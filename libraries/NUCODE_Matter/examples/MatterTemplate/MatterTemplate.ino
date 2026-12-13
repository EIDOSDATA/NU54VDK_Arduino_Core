/** @nucode_example_setup_begin
 * @brief 이 블록은 `libraries/example-metadata.json`에서 생성한 Arduino IDE 설정 안내입니다.
 * @par 목적
 * template 모델에서 서버 준비, BLE 등록 창, 패브릭과 Thread 연결을 구분합니다.
 * @par Board
 * NU54VDK (nRF54L15, Zephyr)
 * @par Feature set
 * 기본 권장: Matter over Thread (build only) (`matter`)
 * 호환 대안: 없음
 * @par 보드와 역할
 * 1대 — 1) template 대상 Nordic nRF54L15 DK
 * @par Serial Monitor
 * 115200 baud
 * @par 필수 sidecar
 * 없음
 * @par Upload probe
 * 빌드 전용입니다. 프로브와 장치 기록을 사용하지 않습니다.
 * @par 추가 조건
 * 시리얼 s로 상태 조회, c로 등록 창 요청
 * @par 준비물
 * - NCS 3.4.2와 Nordic nRF54L15 DK 대상 설정. 빌드에는 보드 연결이 필요 없습니다.
 * @par 설정
 * - Tools → Feature set에서 Matter over Thread (build only)를 선택합니다.
 * - Tools → Matter model에서 Template (`template`)을 선택합니다.
 * @par 실행 순서
 * - Verify로 컴파일합니다. 업로드와 디버거는 차단돼 있습니다.
 * @par 성공 출력
 * - 서명된 앱과 빌드 매니페스트의 모델 및 메모리 사용량을 확인합니다.
 * @par 흔한 오류
 * - 모델이 일치하지 않으면 해당 예제의 Matter model 메뉴를 확인합니다.
 * - 기기 키 확인 오류가 발생하면 공장 데이터를 재주입하지 않습니다.
 * @par 다음 예제
 * - `NUCODE_Matter/MatterThermostat`
 * - `NUCODE_Matter/MatterWindowCovering`
 * @par 종료와 재시작
 * - 빌드 산출물 검사에서 종료합니다.
 * - 실물 시작과 재부팅 후 상태 복구는 별도 검증 대상입니다.
 * @par 보안
 * - development_credentials_build_only
 * - 개발용 인증서 전용입니다. 등록 코드와 개인 키를 출력하거나 공장 데이터를 다시 쓰지 않습니다.
 * @par 제한
 * - BLE 등록, Thread 연결, 출력과 구독의 실물 동작은 미검증입니다.
 * - 실제 OTA 수신과 자동 확정은 차단됩니다.
 * @par Negative
 * - 잘못된 프로필 또는 모델
 * - 장치 정보나 키를 확인할 수 없는 상태
 * @par Traceability
 * Matter over Thread 예제의 내부 증거 ID는 metadata에서 관리합니다.
 * 이 프로젝트에서 작성한 예제의 원본 기준은 NCS `f0b8ad4c737745efc407b294d99fbc2279ea09a1`, Zephyr `9133dab6b066f9d43a04aa6f645473f499d97522`입니다.
 * build `clean_installed_compile_required`, runtime `procedure_documented_not_physical_pass`
 * @par Metadata
 * identity `NUCODE_Matter/MatterTemplate`, sha256 `91421309a44a094788c1321fef03402479a36b81e853315e5e58172616823de7`
 * @nucode_example_setup_end */

/**
 * @file MatterTemplate.ino
 * @brief template 모델에서 서버 준비, BLE 등록 창, 패브릭과 Thread 연결을 구분합니다.
 * @details 빌드 전용입니다. 시리얼 모니터에 기기 키나 등록 코드를 출력하지 않습니다.
 */
#include <NUCODE_Matter.h>

using nucode::Matter;
using namespace nucode::matter;

static bool running;

/** @brief 상태 요청과 등록 요청의 완료를 요청 번호로 구별합니다. */
static void onMatter(const Event &event, void *)
{
    Serial.print("event=");
    Serial.print(static_cast<unsigned>(event.type));
    Serial.print(" request=");
    Serial.print(event.request);
    Serial.print(" error=");
    Serial.println(static_cast<unsigned>(event.error));
    const auto &status = event.status;
    Serial.print("ready=");
    Serial.print(status.serverReady);
    Serial.print(" identity=");
    Serial.print(status.identityVerified);
    Serial.print(" window=");
    Serial.print(status.network.windowOpen);
    Serial.print(" BLE=");
    Serial.print(status.network.advertising);
    Serial.print(" fabric=");
    Serial.print(status.network.fabrics);
    Serial.print(" dataset=");
    Serial.print(status.network.provisioned);
    Serial.print(" thread=");
    Serial.print(status.network.attached);
    Serial.print(" dropped=");
    Serial.println(status.droppedEvents);
}

/** @brief 시작 실패를 확인하고 자동 등록 없이 입력을 기다립니다. */
void setup()
{
    Serial.begin(115200);
    running = Matter::begin<Model::basic>();
    if (!running)
    {
        Serial.print("start error=");
        Serial.println(static_cast<unsigned>(Matter::lastError()));
    }
    Matter::onEvent(onMatter);
    Serial.println("s = status, c = open commissioning window");
}

/** @brief 사용자가 요청할 때만 등록 창을 엽니다. */
void loop()
{
    Matter::poll();
    if (running && Serial.available())
    {
        const int key = Serial.read();
        if (key == 'c' || key == 's')
        {
            const auto command = key == 'c' ? Command::open_commissioning : Command::refresh;
            if (!Matter::request(command))
            {
                Serial.print("rejected=");
                Serial.println(static_cast<unsigned>(Matter::lastError()));
            }
        }
    }
    delay(10);
}

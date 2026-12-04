/** @nucode_example_setup_begin
 * @brief 이 블록은 `libraries/example-metadata.json`에서 생성한 Arduino IDE 설정 안내입니다.
 * @par 목적
 * Remote Provisioning Server를 통해 새 node를 scan하고 provisioning합니다.
 * @par Board
 * NU54VDK (nRF54L15, Zephyr)
 * @par Feature set
 * 기본 권장: BLE NUS (`ble`)
 * 호환 대안: 없음
 * @par 보드와 역할
 * 3대 — 1) Remote Provisioning Client; 2) Remote Provisioning Server; 3) unprovisioned node
 * @par Serial Monitor
 * 115200 baud
 * @par 필수 sidecar
 * prj.conf
 * @par Upload probe
 * NU54VDK의 CMSIS-DAP은 한 대일 때 자동 선택합니다. Nordic nRF54L15 DK는 온보드 J-Link를 선택합니다.
 * @par 추가 조건
 * server를 주소 0x0002로 먼저 provisioning한 뒤 scan을 시작합니다.
 * @par 준비물
 * - NU54VDK 타깃을 실행할 보드 3대
 * - server를 주소 0x0002로 먼저 provisioning한 뒤 scan을 시작합니다.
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
 * - `Remote provisioner start failed` 출력은 실패이며 원인을 확인한 뒤 재시작합니다.
 * - `Remote scan start failed` 출력은 실패이며 원인을 확인한 뒤 재시작합니다.
 * @par 다음 예제
 * - `NUCODE_BLE_Mesh_Management/MeshRemoteProvisioningServer`
 * - `NUCODE_BLE_Mesh_Management/MeshSarConfigurationClient`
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
 * Recipe `ble_mesh_management`; 내부 증거 ID는 metadata에서 관리합니다.
 * 이 프로젝트에서 작성한 예제의 원본 기준은 NCS `99553055607b2e9885fbc80ccd11fa9da81c2df0`, Zephyr `bf801e4e3d19e1ffa76164346480cb7734dd2800`입니다.
 * build `clean_installed_compile_required`, runtime `procedure_documented_not_physical_pass`
 * @par Metadata
 * identity `NUCODE_BLE_Mesh_Management/MeshRemoteProvisioner`, sha256 `c054a7dcbd15686047d9ea21e37c855df7e524268a05c473d3222c4082dc3863`
 * @nucode_example_setup_end */

/**
 * @file MeshRemoteProvisioner.ino
 * @brief Remote Provisioning Server를 통해 새 node를 scan하고 provisioning합니다.
 */

#include <NUCODE_BLE_Mesh_Management.h>

const nucode::mesh::ManagementTarget remoteServer{0x0002U, 0U, 7U};
bool provisioning = false;

/** @brief scan report를 main loop에서 PB-Remote provisioning으로 연결합니다. */
void onManagementEvent(const nucode::mesh::ManagementEventRecord &record, void *context)
{
    static_cast<void>(context);
    if (record.event == nucode::mesh::ManagementEvent::remote_device && !provisioning)
    {
        provisioning = NUCODEMeshManagement.provisionRemote(
            record.remote.server, record.remote.uuid, 0U);
        Serial.println(provisioning ? "PB-Remote started" : "PB-Remote failed");
    }
}

void setup()
{
    Serial.begin(115200);
    nucode::mesh::Configuration configuration{};
    configuration.role = nucode::mesh::Role::provisioner;
    configuration.uuid[0] = 0x54U;
    configuration.uuid[1] = 0x21U;
    if (!NUCODEMesh.begin(configuration) || !NUCODEMeshManagement.begin())
    {
        Serial.println("Remote provisioner start failed");
        return;
    }
    NUCODEMeshManagement.onEvent(onManagementEvent);
    if (NUCODEMesh.provisioned() && !NUCODEMeshManagement.startRemoteScan(remoteServer, 20U))
    {
        Serial.println("Remote scan start failed");
    }
}

void loop()
{
    NUCODEMesh.poll();
    NUCODEMeshManagement.poll();
}

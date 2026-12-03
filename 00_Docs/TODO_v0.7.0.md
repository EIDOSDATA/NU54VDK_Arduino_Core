# v0.7.0 개발 계획 — NCS 3.4.2 전체 SDK 전환

**v0.7.0은 NCS 3.4.0에서 3.4.2로 직접 개발·빌드·설치·배포 기준선을 전환하는 릴리스다.**
2026-12-01 사용자 결정에 따라 목표를 NCS 3.4.2로 조정했다. SDK 호환 수정과 기존 기능의
회귀 검증에 집중하며 신기능은 후속 제품선에 배정한다. 별도 작업 ID `SDK-W01~SDK-W06`을 사용하고 기존 M 번호는 유지한다.

| 항목 | 현재 상태 |
| --- | --- |
| 진행 | **3/6 완료**. SDK-W03의 Zephyr 210/210 빌드와 대표 자원 비교 완료. SDK-W05의 설치 후보는 Windows, Linux, macOS에서 각각 204/204 예제 빌드와 9/9 오류 설정 거부를 통과했다. |
| 공개 배포 SDK | NCS **3.4.0** |
| v0.7.0 설치 후보 SDK | NCS **3.4.2 전체 manifest**와 검증된 대응 toolchain·board 조합 |
| 공개 제품명 | v0.7.0 공개 패키지, Arduino IDE 메뉴와 현행 문서의 `NU54VDK` 표기. 후보의 보드명, 패키지명, 예제 라이브러리명과 기존 FQBN을 SDK-W05에 기록했다. |
| 현재 설치·지원 배포 | [v0.6.0 stable](05_릴리스/v0.6.0/README.md), NCS 3.4.0 |
| 전환 전 기준선 | [v0.6.0 검증 근거](05_릴리스/v0.6.0/TESTING.md) |
| Host | [현행 인계](HANDOFF.md)의 승인된 순차 작업. SDK 전환과 실적 분리 |

계획 작성은 SDK 전환·실기 재개·새 Host 지원이나 공개 실행 승인이 아니다. M32 BLOB은 고정
NCS 3.4.0에서 후속 exact 시험을 통과했고 과거 FAIL은 보존한다. 다음 작업은 [HANDOFF](HANDOFF.md),
v0.6.0의 완료 범위는 [v0.6.0 TODO](TODO_v0.6.0.md)에서 관리한다.

## 1. 제품선과 범위

| 제품선 | 배정 작업 | 경계 |
| --- | --- | --- |
| v0.6.0 | M32·M33 | NCS 3.4.0에서 기존 계획을 마감 |
| v0.7.0 | SDK-W01~SDK-W06 | NCS 3.4.2 전체 SDK 전환·기존 기능 유지·전환 검증만 |
| v0.8.0 | M34~M37 | Security·Storage·Update 확장 |
| v0.9.0 | M38~M41 | Radio·Network 확장 |
| v0.10.0 | M42~M45 | Matter |

포함하는 변경은 NCS·Zephyr·nrfxlib/SDC/MPSL·암호화·MCUboot 등 공식 manifest의 전체 의존성,
대응 toolchain, 필요한 Core/Kconfig/DTS 호환 수정과 설치기·Build Adapter·CI·package 계약이다.
SDK 일부 module만 임의 교체하거나 버전 문자열만 바꾸는 작업으로 완료하지 않는다.

새 공개 API, TF-M 적용 범위 확대, 새 storage API, 복수 layout·update transport, 새 radio/network,
Matter, 새 보드·Host 지원은 **v0.7.0 범위 밖**이다. SDK가 새로 제공하는 기능도 자동 노출하지
않는다. 기존 지원 API·profile·저장 형식·layout·기능 의미를 유지하고, 보안·호환성상 변경이
불가피하면 영향과 migration 방안을 별도 결정한 뒤 반영한다. 조용한 기능 삭제·fallback은 금지한다.

기존 `UNSUPPORTED`·`NOT RUN`·사용자 제외 경계는 그대로 출발점으로 삼는다. 새 SDK에 포함됐다는
이유만으로 DF IQ RX, 외부 peer 호환성 또는 미검증 조합을 지원으로 승격하지 않는다.

## 2. 작업 묶음 — 6개

| ID | 작업 | 상태 | 완료 산출물 |
| --- | --- | --- | --- |
| SDK-W01 | 환경·manifest·toolchain·board 기준선 | 완료 | [3.4.2 lock](../tools/ci/ncs-3.4.2.lock.json)과 [영향·회귀 목록](<00_사전 리서치/05_NCS_3.4.2_전환과_회귀_검토.md#변경-모듈과-먼저-대조할-nu54vdk-경로>) |
| SDK-W02 | 기존 코드·Kconfig 호환 수정 | 완료 | 개발 checkout의 SDK lock 연동, 대표 Feature set 12/12 빌드 및 잘못된 조합 9/9 거부 |
| SDK-W03 | 기존 전체 예제·역할 build와 자원 | 완료 | 공개 예제 204/204, 추가 8/8, Zephyr 210/210 및 대표 자원 비교 |
| SDK-W04 | 기존 기능 영향 HIL 회귀 | 미착수 | 적용 기능별 새 image의 runtime·복구·STOP 증거 |
| SDK-W05 | 설치기·빌더·CI·package 전환 | 설치 및 빌드 통과, 실기 대기 | 세 OS의 후보 설치·예제 전수 빌드·오류 설정 거부·펌웨어 비교. IDE 메뉴 화면 확인 후 업로드·런타임·Serial·Debug |
| SDK-W06 | 문서·기계 원장·마감과 공개 승인 | 미착수 | 정합한 지원/증거·완료 판정·별도 exact 공개 승인 |

### SDK-W01 — 비교 가능한 전환 기준선

2026-12-01 `Dev-0.7.0`에서 착수했다. 공개 배포의 검증 소스와 개발 브랜치의 출발 SHA를 각각 기록한다.

| 항목 | SDK-W01 기준선 |
| --- | --- |
| 공개 v0.6.0 | 태그와 ZIP의 Core SHA `0a63c501ccd0d2e26298f1ad98a81a99cddc565f`. ZIP SHA-256 `574e9ca574ab28ebd3d0226af67c88694330eece55e089f708b007b4cb5ecb9a` 대조 완료. [공개 검증](05_릴리스/v0.6.0/RELEASE_CHECKLIST.md) |
| 개발 출발점 | `Dev-0.7.0`의 `aaa907130af4b14106ba0e0d91f063ce26ae3a3b`. 당시 작업 트리는 깨끗했고 [CI 9개 작업](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/46595030908)이 통과했다. |
| 예제와 구성 | 공개 ZIP의 예제 경로 204개와 개발 출발점의 예제 원장이 일치한다. Core·주변장치 29개, Bluetooth·Radio 175개. 공개 `boards.txt`의 Feature set 12개, 기존 역할과 실제 검증 근거는 [M33 원장](../variants/nu54dk/m33-release-readiness.json)과 [v0.6.0 검증 기록](05_릴리스/v0.6.0/TESTING.md)을 따른다. |
| 현행 Windows SDK | `C:/ncs/v3.4.0`의 NCS `99553055607b2e9885fbc80ccd11fa9da81c2df0`, Zephyr `bf801e4e3d19e1ffa76164346480cb7734dd2800`, Windows bundle `dcbdc366a1`, board `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`을 [3.4.0 lock](../tools/ci/ncs-3.4.0.lock.json)과 대조했다. |
| 3.4.0 manifest | `D:/n54v070/w01`에 전체 resolve 72개와 활성 freeze 53개를 기록했다. 활성 저장소 53개의 실제 HEAD가 freeze와 일치한다. [3.4.0 manifest](https://github.com/nrfconnect/sdk-nrf/blob/v3.4.0/west.yml) |
| 3.4.2 Windows 후보 | `D:/n54v070/sdk/v3.4.2`에 SDK와 Windows bundle `5f5ef0cea0`을 설치했다. NCS `f0b8ad4c737745efc407b294d99fbc2279ea09a1`, Zephyr `9133dab6b066f9d43a04aa6f645473f499d97522` 및 공식 manifest 원본과 일치한다. Zephyr SDK 1.0.1과 ARM GCC 14.3.0 실행을 확인했다. [SDK 3.4.2 변경과 회귀](<00_사전 리서치/05_NCS_3.4.2_전환과_회귀_검토.md>) |
| 3.4.2 manifest와 보드 | 전체 resolve 72개, 활성 freeze 53개. 실제 HEAD 53개가 freeze와 일치한다. 3.4.0과 비교해 활성 목록은 같고 10개 모듈의 SHA가 바뀌었다. 기존 board gitlink에서 `west boards`가 양쪽 SDK의 `nrf54l15dk/nrf54l15/cpuapp/nu54dk`를 확인했다. |
| 3.4.2 Linux CI 후보 | `ghcr.io/nrfconnect/sdk-nrf-toolchain`의 `v3.4.2`, toolchain ID `197d1ad490`. 레지스트리에서 `linux/amd64` 및 `sha256:54d1b800cc92602b5206b21a447696982177ac89cdef8c8ca8ef5cab419e0046` 대조 완료. 컨테이너 빌드 미실행. [Nordic 패키지](https://github.com/nrfconnect/sdk-nrf/pkgs/container/sdk-nrf-toolchain/1487528867?tag=v3.4.2) |
| 3.4.2 Host 설치 후보 | Windows x64 `5f5ef0cea0`, Linux x64 `197d1ad490`, macOS ARM64 `fa36dcc52a`. 각 Nordic 인덱스에서 archive와 SHA-512를 확인했고 원본과 `ncs-3.4.2-official-archives.json`을 `D:/n54v070/w01`에 보관했다. Linux와 macOS 설치는 미실행. [Windows](https://files.nordicsemi.com/artifactory/NCS/external/bundles/v3/index-windows-x86_64.json), [Linux](https://files.nordicsemi.com/artifactory/NCS/external/bundles/v3/index-linux-x86_64.json), [macOS](https://files.nordicsemi.com/artifactory/NCS/external/bundles/v3/index-macos-aarch64.json) |

Windows 설치 검증은 번들 Python의 격리 모드(`python -I -m west`)에서 실행했다.
West 출력, 보드 목록과 `active-project-diff-3.4.0-to-3.4.2.json`은 `D:/n54v070/w01`에 보관했다.

| West 출력 파일 | SHA-256 |
| --- | --- |
| `ncs-3.4.0-west-freeze.yml` | `02b1c399a011788efd2ab90bc39214b4e140896c2b6a2c96a32ad4e6c0eefc3d` |
| `ncs-3.4.0-west-resolved.yml` | `db36e9eebcce96f60abb4799121d1c4a2e27b7c208c8e45407ca7673152d127b` |
| `ncs-3.4.2-west-freeze.yml` | `ebf2fc3aee8f668f6d6a5212045a7165749ec18d5c687ed7a64514e1c24115e3` |
| `ncs-3.4.2-west-resolved.yml` | `89fa6d453e8e06fcdd7a842ed11ae063e8a4d7bf863bcf3b5e5aff9d44a2a256` |

SHA가 바뀐 모듈은 `hal_nordic`, `mbedtls`, `mcuboot`, `memfault-firmware-sdk`,
`nrfxlib`, `oberon-psa-crypto`, `psa-arch-tests`, `tf-psa-crypto`, `trusted-firmware-m`, `zephyr`다.
[NCS 3.4.2 lock](../tools/ci/ncs-3.4.2.lock.json)은 두 manifest 원본과 활성 모듈 53개의 checkout SHA를 검증한다.
비활성 19개도 공식 manifest에서 기록했다. 이 중 `nrf-802154`와 `find-my`는 권한이 필요한 원격이라 선언 태그를 유지한다.
다른 비활성 모듈은 선언 SHA 또는 공개 태그의 SHA를 기록했다.
[CI 검증 도구](../tools/ci/verify_ci_lock.py)의 `--lock`으로 이 후보를 선택할 수 있다.
후보의 CI cache key에는 West 모듈 목록의 SHA-256을 포함한다. 검증 도구에서 3.4.0 workspace의
기존 lock, 3.4.2 workspace의 새 lock, `nrfxlib` SHA 불일치 거부를 각각 확인했다.

두 Zephyr 고정 커밋에서 NU54VDK 보드가 직접 참조하는 nRF54L15 DK 보드 정의와
CPUAPP 및 partition DTS 3개가 동일했다. 프로젝트의 3.4.0용 Mesh Friend Clear 패치는
3.4.2 Zephyr 원본에 대해 `git apply --reverse --check`를 통과했다. 새 lock에 같은 패치를
중복 적용하지 않도록 구성하고, 기존 Mesh LPN 해제·재연결 회귀로 동작을 확인한다.
[기존 패치](../tools/nu54-builder/sdk-patches/zephyr/3564414a3b27-friend-clear-confirm.patch),
[Mesh 회귀 기준](TODO_M32.md)

PAwR은 `M28-PAWR-01`과 `PawrAdvertiser`/`PawrScanner`에서 시작한다. MCUboot는
Secure BLE DFU의 이미지 관리 설정과 M32 signed MDFU의 swap 설정을 확인했다.
3.4.2의 최종 `.config`에서 사용 중인 경로를 다시 대조한 뒤 적용 test를 결정한다.
[M28 PAwR 원장](../variants/nu54dk/m28-ble-readiness.json),
[Secure BLE DFU 구성](../variants/nu54dk/profiles/secure_ble_dfu/prj.conf),
[M32 MCUboot 구성](../tests/zephyr/m32_mesh_update_hil/sysbuild/mcuboot.conf)

- [x] v0.6.0에서 수용·마감한 exact source와 기능/예제/role/profile 목록을 전환 기준선으로 고정한다.
  M32의 완료 근거, 공개 Host 지원 범위와 M33-W06의 명시 수락 및 당시 FAIL을 함께 기록한다.
  현행 source의 CI 결과와 공개 v0.6.0의 검증 근거는 각각 해당 SHA에 연결한다.
- [x] 3.4.0의 manifest·module SHA·toolchain·board gitlink·지원 계약과 공개 자산을 보존한다.
  3.4.2는 별도 환경에서 공식 태그, Zephyr import를 포함한 전체 manifest와 OS별 대응
  toolchain을 확인하고 새 exact lock을 만든다.
- [x] 3.4.0에서 3.4.2까지의 누적 변경을 검토한다. 3.4.1과 3.4.2의 공식 릴리스 노트,
  보안 권고, module 이력으로 Kconfig/API/binding과 board 호환성을 대조한다.
  기존 board 변경이 필요하면 전환에 필요한 최소 범위와 변경 사유를 기록한다.
- [x] 현재 사용 조건과 공식 결함 조건을 대조해 적용/비적용/미확정 및 회귀 test ID를 연결한다.
  [변경 모듈별 확인 경로](<00_사전 리서치/05_NCS_3.4.2_전환과_회귀_검토.md#변경-모듈과-먼저-대조할-nu54vdk-경로>)를
  실제 build와 실기 단계의 입력으로 사용한다.

### SDK-W02 — 기존 코드·구성 호환

3.4.0과 3.4.2의 활성 West 프로젝트에 선언된 Kconfig 심볼을 대조했다. 3.4.2에서 선언이
사라진 심볼 5개는 저장소의 프로필·라이브러리·Zephyr 테스트·빌더 설정 fragment에서 참조하지 않는다.
최종 `.config`와 Devicetree, SDK API의 호환 검증은 개별 타깃 build 결과로 판정한다.

- `nrf54l15dk/nrf54l15/cpuapp/nu54dk`의 Zephyr `hello_world`를 Windows NCS 3.4.2와 bundle
  `5f5ef0cea0`으로 빌드했다. FLASH 30,400 B, RAM 5,808 B. 링크된 ELF SHA-256은
  `c50e74b48c8fb8397e1f2ef77655ca20fd107402eced26857d3ab88781c26907`이다.
  `D:/n54v070/w02/hello.log`에 Devicetree·Kconfig·링크 결과와 두 Zephyr 버전에 정의된
  `NRF_PLATFORM_LUMOS` deprecation 경고를 보관했다.
- Core 소스 `60a1084345cc82805e669c9298468e293c625572`로 Twister 대표 타깃 9/9의 컴파일과
  링크를 마쳤다. Core, 저장소, CS, ISO CIS/BIS, PAwR, BLE timing, Mesh와 MCUboot Mesh update를 포함한다.
  `D:/v/twister.json`의 SHA-256은 `13eacc8157f9b32a23eda3d3b828827f70234b4ff199ec2b44caec0b2afda0ed`이며
  실행 상태는 모두 `not run`이다. 같은 드라이브의 `D:/n54v070/src` 작업 트리에서 빌드했고,
  첫 C:/D: 혼용 오류와 재시도 로그는 `D:/n54v070/w02/twister-initial.log`, `twister-d.log`에 보관했다.
- PAwR 응답 광고와 동기 측 응답, BLE Subrating, Mesh LPN/Friend의 Kconfig 활성화를 확인했다.
  Mesh 업데이트 타깃은 ECDSA P-256, swap-move와 watchdog feed를 설정했다. 생성된 DTS의
  bootloader `0x00000/0x0f800`, 슬롯 `0x10000/0xb2000` 및 `0xc2000/0xb2000`, storage
  `0x174000/0x09000`의 상대 주소/크기가 보드 DTS와 일치한다.
- MCUboot 기본 시험 키의 공개 키로 `imgtool verify`를 실행했다. 서명 이미지
  `de8ef1b63fa776985af4de1affa2f795daef1c0687bb3aa00da906d334595393`이 통과했고
  내용이 바뀐 복제본은 해시 검증에서 거부됐다. `D:/n54v070/w02/m32-image-verification.log`에 기록했다.
- CI 계약 47개, PAwR 및 Mesh DFU/업데이트 호스트 테스트 17개, inventory 및 문서 검사를 통과했다.

#### 2026-12-02 Arduino 개발 빌드

- 개발 checkout에서 `NUCODE_NCS_ROOT`로 3.4.2를 선택하면 어댑터가 전환 lock, 보드 checkout,
  해당 OS의 toolchain bundle을 대조한다. configure와 link 사이의 SDK 또는 lock 변경도 거부한다.
  빌드 cache와 산출물 manifest에는 선택한 SDK와 lock SHA-256이 들어간다.
- Windows에서 NCS 3.4.2와 기존 3.4.0 toolchain을 조합했을 때 어댑터가 빌드 전에 거부했다.
  Cache, SDK patch, 예제 검색, 어댑터 안전, 프로필 및 기능 선택 호스트 테스트는 139개가
  통과했다. 기존 설치본 전용 예제 검색 테스트 1개는 실행 조건에 따라 건너뛰었으며, 개발
  checkout의 예제 검색은 아래에 기록했다. CI 계약 47개와 inventory 및 문서 검사도 통과했다.
- 격리한 Arduino CLI 1.5.1이 `NU54VDK (nRF54L15, Zephyr)`, `nucode:zephyr:nu54dk`,
  Feature set 12개와 라이브러리 24개의 공개 예제 204/204를 발견했다.
  `D:/n54v070/ard/board-details.json`, `D:/n54v070/ard/development-example-discovery.json`에 기록했다.
- `Blink`의 `standard` 빌드는 Windows NCS 3.4.2, Zephyr 4.4.2, bundle `5f5ef0cea0`으로
  링크와 HEX hash 검증을 통과했다. Arduino CLI 보고 크기는 프로그램 81,868 B, 동적 메모리
  29,443 B다. HEX SHA-256은 `d1c4bba331d3ead05cfd38741dc3cac6c33c74de5918e279132a0d78a7cf693d`다.
  `D:/n54v070/ard/blink1`에 build manifest와 HEX를 보관했다. 별도 build 경로의 재실행에서도
  HEX와 메모리 주소 배치가 일치했다.
- `SecureDfuPeripheral`의 `secure_ble_dfu`는 앱과 MCUboot를 sysbuild로 빌드했다.
  앱 영역은 slot 0 `0x10000/0xb2000`이다. 시험 키의 공개 키로 `imgtool verify`가 통과한
  업데이트 BIN SHA-256은 `560e545e798367e2cb3daad8eb001d6d8a63bd045bad5786f1c237c30b410456`이다.
  `D:/n54v070/ard/profiles1/secure-image-verification.log`에 기록했다.
- `PawrScanner`의 `ble` 빌드는 링크와 HEX 검사를 통과했다. 최종 Kconfig에서
  `CONFIG_BT_PER_ADV_RSP=y` 및 `CONFIG_BT_PER_ADV_SYNC_RSP=y`를 확인했다.
- 대표 Arduino 스케치에서 Feature set 12/12의 컴파일, 링크 및 HEX hash 검사가 통과했다.
  `Adaptive`의 `Blink`는 GPIO와 Core 런타임 기능을 선택했고 최종 설정에서 Bluetooth는
  비활성이었다. 원본 `D:/n54v070/ard/profiles1/evidence.json`의 SHA-256은
  `01d06f735067fb8af11d05f5dbf0ef88e317abe3a8585fc989478907d8d15927`이며, 실제 사용한
  `e4d14e7a` 기준 어댑터 변경분은 같은 경로의 `source.diff`에 보관했다.
- 잘못된 Feature set 9/9가 `E_FEATURE_PROFILE`로 거부됐다. HEX와 빌드 manifest가 생성되지
  않았음을 확인했다. 원본 `D:/n54v070/ard/negative1/evidence.json`의 SHA-256은
  `928c3fa72fdc2ce9d235ee7f340d186a5e47fd83cd8cd1244e39394273d8938f`다.

- [x] 변경·삭제된 SDK API, Kconfig symbol/default, Devicetree binding과 link 구성을 확인하고
  기존 Core/library/Sketch 동작을 유지하는 호환 수정만 적용한다.
- [x] profile·library feature·전문가 override의 병합·금지 조합·진단을 검사한다. 존재하지 않는
  symbol이나 기능을 조용히 무시하지 않으며 최종 `.config`·DTS·link 결과를 확인한다.
- [x] 기존 loaderless 및 승인된 MCUboot profile의 partition·storage 주소·서명·rollback 계약을
  보존한다. build 성공을 위해 새 layout이나 신뢰키 정책을 임의 도입하지 않는다.
- [x] 영향받는 Host unit/contract/negative 검사와 생성 계약 검사를 통과한다. 구현 검사와
  target build·실기 결과는 분리한다.

### SDK-W03 — 기존 전체 build·자원 회귀

2026-12-03 04:06 KST에 Windows 개발 checkout에서 공개 예제 **204/204개 전수 빌드**를 완료했다.
고정 소스 `f02810ff317ca54009e97fb5e5a4fb1fd815dbda`에서 Arduino CLI 1.5.1,
NCS 3.4.2(Zephyr 4.4.2), Windows 툴체인 `5f5ef0cea0`과 각 예제의 권장 Feature set을 사용했다.
컴파일 및 산출물 검증 실패는 0건이며, 실패에 따른 수정이나 재빌드는 없었다.

- Core·주변장치 29/29개와 Bluetooth·Radio 175/175개가 통과했다. MCUboot sysbuild 예제 5개의
  최종 애플리케이션·부트로더 설정을 포함해 로그, 빌드 manifest, HEX, Kconfig, Devicetree 해시를
  204개 모두 재대조했다. [예제별 빌드 검증 원장](<04_검증 기록/evidence/sdk-w03-ncs-3.4.2-arduino-examples.json>)
- FLASH와 RAM 사용량은 204개 모두 각자의 링크 영역 안에 있었다. 가장 높은 FLASH 사용률은
  `MeshBlobClient`의 56.71%였다. RAM 사용률이 75% 경고 기준을 넘은 예제는
  `TelephonyMediaGateway`(81.67%)와 `TelephonyMediaTerminal`(78.36%)이며 두 예제도 빌드를 통과했다.
- 빌드 원본과 자원 대조 결과는 각각 `D:/n54v070/ard/all1/evidence.json`과
  `D:/n54v070/ard/all1/resource-verification.json`에 보관했다. 원본 두 파일의 SHA-256은
  예제별 빌드 검증 원장에 기록했다.

공개 v0.6.0 태그와 비교한 204개 예제의 `.ino` 변경은 각 Doxygen 보드명 주석 한 줄이었다.
M33-W05의 NCS 3.4.0 빌드 원장과 대조해 예제 식별자와 권장 Feature set 204개가 일치했다.
대조 기록은 `D:/n54v070/ard/w03-v060-example-input-diff.json`에 있다.

#### 2026-12-03 기존 시험의 추가 빌드

공개 예제와 별도로 관리하는 우선 검증 대상 **8/8개**를 Windows NCS 3.4.2에서 빌드했다.
공개 예제 전수 빌드와 같은 소스 `f02810ff`, Windows bundle `5f5ef0cea0`을 사용했다.

- M23 주변장치 inventory 1개와 M24 serial fabric, UARTE, SPI, TWI 계약 4개가 통과했다.
  M30 MCUboot 시험은 애플리케이션과 부트로더를 빌드했다. 생성 설정에서 ECDSA P-256,
  swap-move와 다운그레이드 방지를 확인했고 시험 공개 키로 서명 BIN을 검증했다.
- 채널 사운딩 `p2_cs_initiator`, `p2_cs_reflector`를 `adaptive`로 빌드했다.
  두 이미지의 Kconfig에 각 역할과 전용 컨트롤러 설정이 적용됐고 HEX 해시가 달랐다.
  첫 시도에서 `P2MemoryTelemetry.h`를 찾지 못해, 기존 검증 명령의 테스트 라이브러리 경로를 지정한 뒤 두 역할이 통과했다.
- Twister 원본은 `D:/g`, Arduino 재실행은 `D:/n54v070/ard/w03-cs2`, 첫 실패 기록은
  `D:/n54v070/ard/w03-cs1`에 있다. 실기 실행 상태는 8개 모두 `NOT_RUN`이다.
  [추가 빌드와 산출물 해시](<04_검증 기록/evidence/sdk-w03-ncs-3.4.2-follow-up-builds.json>)

- [x] 착수 기준선의 공개 예제 204개를 각각 권장 Feature set으로 Windows에서 clean build한다.
  목록·분모·source·SDK/toolchain·설정·image hash를 남긴다.
- [x] 기존 검증 절차에서 먼저 확인하기로 한 채널 사운딩 스케치 2개와 M23, M24, M30 펌웨어 6개를 빌드한다.
- [x] SDK-W01에서 고정한 v0.6.0 필수 시험을 시험 대상, 역할, 빌드 설정, 소스별로 3.4.2 기록과 대조한다.
  공개 예제 204개, 대표 Feature set 12개, 잘못된 조합 9개, Twister 대표 펌웨어 9개와 추가 빌드 8개의 기록을 사용한다.
  [SDK 영향표](<00_사전 리서치/05_NCS_3.4.2_전환과_회귀_검토.md>)
- [x] 기존 릴리스 빌드 절차의 Zephyr 6개 그룹을 3.4.2 lock과 Linux bundle `197d1ad490`으로 검증했다.
  `39cbdf97`에서 그룹별 4/4, 10/10, 19/19, 35/35, 77/77, 65/65개가 모두 빌드됐다.
  실패했던 Companion 시험 2개는 컨테이너의 Git 소유권 검사를 빌드 소스 경로로 한정해 해결했다.
  같은 재실행에서 결과·펌웨어 파일을 묶어 업로드 단계의 메모리 오류도 해결했다.
  6개 CI 산출물은 개별 SHA-256을 대조한 뒤 `D:/n54v070/w03-ci/46983476230`에 보관했다.
  [첫 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/46977144198),
  [통과한 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/46983476230),
  [그룹별 결과와 산출물 해시](<04_검증 기록/evidence/sdk-w03-ncs-3.4.2-zephyr-build-ci.json>)
- [x] 기존 조건과 같은 입력으로 FLASH/RRAM·RAM·stack/heap·SDC pool 요구량과 정렬을 대표 Feature set 및 RAM 경고 예제에서 비교한다.
  크기 증가·warning·잔여 여유를 기록하고 합격 기준을 실행 전에 확정한다.
  RAM 경고가 발생한 `TelephonyMediaGateway`와 `TelephonyMediaTerminal`은 소스 `f02810ff`와
  `ble` 설정을 고정해 3.4.0과 3.4.2를 비교했다. FLASH는 각각 852 B와 916 B, RAM은 둘 다
  55 B 증가했다. 기존 3.4.0에서도 두 예제는 75% 경고 기준을 넘었다. 3.4.2에서 RAM 여유는
  48,057 B와 56,722 B다. 비교 원장에 기록된 스택·힙·컨트롤러 버퍼 설정과 링크 메모리 영역은
  두 SDK에서 일치했다. [메모리 비교 기록](<04_검증 기록/evidence/sdk-w03-ncs-3.4.0-to-3.4.2-resources.json>)
  대표 Feature set 12개의 쌍을 같은 소스에서 비교했다. FLASH는 180~1,352 B, RAM은 4~71 B 증가했다.
  3.4.2의 최대 RAM 예약률은 `ble_audio_io`의 70.88%였고, 12개 모두 75% 경고 기준 아래였다.
  원장에 기록된 스택·힙·컨트롤러 버퍼 설정과 링크 메모리 영역도 일치했다.
  [대표 Feature set 비교 기록](<04_검증 기록/evidence/sdk-w03-ncs-3.4.0-to-3.4.2-feature-sets.json>)
- [x] 최소/기능 선택/profile/전문가 override와 서명 image 생성·layout 검사를 적용 범위대로
  확인한다. 이전 SDK cache나 생성 산출물이 새 성공에 섞이지 않게 한다.
- [x] 위 빌드 실패를 원인 수정과 재실행으로 닫았다. 보드 실행은 SDK-W04에 기록한다.

### SDK-W04 — 기존 기능 영향 HIL 회귀

보드 연결 전에는 SDK-W03에서 빌드한 210개 시험의 펌웨어와 결과를 보존했다.
보드를 확보하면 [영향 및 시험 목록](<00_사전 리서치/05_NCS_3.4.2_전환과_회귀_검토.md#변경-모듈과-먼저-대조할-nu54vdk-경로>)을
기준으로 CMSIS-DAP V2와 UART의 역할을 확인한다. 첫 업로드와 기본 GPIO/Serial을 확인한 뒤
BLE/PAwR, ISO/Audio/CS, Mesh/공존, DFU와 복구 순으로 해당 fixture를 사용한다.
Zephyr 시험별 source와 빌드 산출물 위치는 [SDK-W03 기록](<04_검증 기록/evidence/sdk-w03-ncs-3.4.2-zephyr-build-ci.json>)에
연결했다. 실기 시작 시 사용할 image와 hash를 다시 대조한다.

- [ ] W01에서 확정한 영향 matrix에 따라 기존 GPIO/Serial/Analog/Storage·BLE·ISO/Audio·CS·Mesh·
  DFU·공존의 적용 경로를 검증한다. 기존 기능의 정상·오류·취소·복구·유한 soak 기준을 유지한다.
- [ ] 관련 SDK 패치 조건을 포함한다: latency/Subrating 전환, CIS 종료 부하, BIS 재가입/손실,
  CS 종료/peer loss, Mesh LPN 해제, BLOB·signed MDFU 및 사용 중 watchdog의 boot/update 경로.
  3.4.2에서 바뀐 PAwR 응답 순서·재동기·종료, BLE peripheral의 연결 직후 데이터 교환과
  MCUboot 이미지·슬롯 경계를 추가로 확인한다.
  direct-XIP·serial recovery·Find Hub는 사용 여부를 먼저 확인한다. 비대상 칩·미사용 기능은 근거를 기록한다.
- [ ] 기존 3.4.0 기반 image에서 새 image로의 승인된 업데이트 경로, invalid image/key 거부,
  counter/rollback·설정 보존을 검증한다. 새 power-cut·layout/transport 확장은 M36의 별도 범위다.
- [ ] 실행 시 현재 CMSIS-DAP **V2**·USB/COM 역할을 다시 확인하고 exact source/image·nonce·
  모든 필수 UART 결과·STOP·cleanup을 결합한다. debugger 완료 관측은 누락된 최종 UART/STOP의
  대체 증거가 아니다. 실패·NOT RUN 원본을 보존하며 임의 mass erase/recover/unlock을 하지 않는다.
- [ ] 정밀 RF/audio/거리 보정·사용자 후속 외부 peer 등 기존 제외를 새 필수 기능으로 늘리지 않는다.
  CS loss/counter gap의 기존 비차단 정책과 새로운 assert·fault·데이터 손상은 구분한다.

### SDK-W05 — 설치·빌드·배포 도구 전환

NCS 3.4.2 소스 및 Windows, Linux, macOS toolchain 아카이브의 공식 SHA-256과 크기를
`D:/n54v070/ard/toolchain-archive-headers-v3.4.2.json`에 기록했다. 소스 아카이브와 Windows
toolchain의 로컬 파일도 이 값과 대조했다. 이 기록을 설치기 pin 갱신의 입력으로 사용한다.

비공개 `0.7.0-rc.1` 후보에 SDK 3.4.2 설치 pin과 전체 모듈 lock을 포함한다. 설치기가 사용하는
완료 상태 경로에 SDK 버전을 넣고, 빌드 어댑터가 후보 manifest의 pin 및 lock 해시와 실제 모듈 리비전을
대조한다. 검증은 이 후보를 격리한 Boards Manager에 설치한 상태에서 진행한다.

첫 후보 `5032e967`의 세 Host는 설치까지 진행했으나, 설치본에서 Git의 보드 gitlink를 읽는 단계가
실패했다. `b11d1e35`에서 설치본의 배포 manifest를 검증하도록 수정해 Windows와 Linux가 설치 후
Blink 빌드를 통과했다. macOS에서 Nordic archive의 `aarch64`와 Host 키 `arm64`를 맞추는 수정은
`d23c5ded`에 반영하고 세 Host를 다시 실행했다.
[첫 설치 후보](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/46976318095),
[설치본 검증 수정](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/46978325962),
[세 Host 재검증](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/46983882838)

`d23c5ded`에서 세 Host의 실제 설치와 Blink 빌드가 모두 통과했다. 최초 집계는 3.4.0 bundle과
대조해 중단됐다. 후보 버전에 따라 설치 pin을 선택하도록 고친 집계기로 같은 세 출력과 후보 ZIP을
다시 검사해 ARM 로드 이미지 일치를 확인했다.

집계기 수정이 포함된 후보 `48df0b25`의 전수 검증은 2026-12-03에 30/30 작업을 통과했다.
세 OS가 각각 격리된 Boards Manager에서 `0.7.0-rc.1`과 NCS 3.4.2를 설치하고, 예제 204개를
발견 및 빌드했다. 각각 잘못된 Feature set 조합 9개를 거부했다. 세 OS의 ARM 로드 이미지와
메모리 사용량이 204개 모두 일치했다. 서명 없는 199개는 정규화한 HEX도 일치했다.
서명 예제 5개는 각 서명을 검증하고 동일한 앱과 부트 이미지를 확인했다.
부트 이미지 비교에서 CI용 공개 키가 들어간 범위만 제외했다.
[설치본 전수 빌드](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/46988088514),
[설치본 전수 검증 기록](<04_검증 기록/evidence/sdk-w05-ncs-3.4.2-installed-examples-ci.json>)

Windows Arduino IDE 2.3.11의 내장 CLI는 같은 후보의 패키지명 `NUCODE NU54VDK Zephyr Boards`와
보드명 `NU54VDK (nRF54L15, Zephyr)`를 반환했다. 후보 index와 설치본의 라이브러리명
`NUCODE NU54VDK`도 확인했다. IDE가 격리 경로에서 후보를 로드했고, 메뉴 화면 확인은
Windows 입력 권한 오류로 중단됐다. 메뉴 표시명은 다음 IDE 업로드 전에 화면에서 재확인한다.

Windows의 격리 환경에서 공개 0.6.0 설치 후 `d23c5ded` 후보로 갱신했다. 사용자 스케치 byte를
보존했으며, `NU54VDK` 보드명, 기존 FQBN, 오래된 ready marker 거부, 제거 및 재설치 후 Blink
빌드를 확인했다. 첫 로컬 갱신은 SDK 압축 해제 중 시험기의 20분 한도를 넘겼다. 53개 활성 모듈을
고정 lock과 다시 대조한 SDK 복사본으로 해당 설치 경로를 복구하고 실제 설치 진입점으로 ready를 만들었다.
그 경로를 재사용한 이후 갱신 및 재설치 검증이 통과했다.
[Windows 갱신과 재설치 기록](<04_검증 기록/evidence/sdk-w05-windows-candidate-lifecycle.json>)

공개 0.6.0에서 후보로 갱신할 때는 사용자 스케치 폴더를 그대로 사용한다. 후보 설치기가
NCS 3.4.2와 OS별 툴체인을 확인하고 `prerequisites/v3.4.2/ready.json`을 생성한다.
설치가 끝나면 기존 FQBN으로 다시 빌드한다. 현재 후보와 인덱스는 격리된 검증에 사용한다.
[설치기의 고정 버전과 완료 marker](../tools/nu54-prerequisites/README.md)

- [x] NCS 3.4.2의 다운로드 URL, 해시, 모듈 SHA, 툴체인과 버전별 설치 marker를 고정했다.
  각 Host의 실제 설치 상태를 확인했고 Windows에서 이전 marker를 거부했다.
- [x] SDK, 툴체인, profile, source를 설치 cache와 빌드 manifest의 식별값에 반영했다.
  Windows 갱신, 제거, 재설치 뒤 Blink와 사용자 스케치 보존을 확인했다.
- [x] 패키지와 설치본의 `NU54VDK` 표시값을 확인했다. 기존 FQBN `nucode:zephyr:nu54dk`로
  예제 204개를 세 OS에서 발견하고 빌드했다. 패키지 재현성, allowlist, manifest, 해시와
  MIT 라이선스를 검증했다.
- [ ] Arduino IDE의 Boards Manager, 보드 및 예제 메뉴 화면에서 후보의 표시명을 재확인한다.
  장치로 대표 업로드, 실행, Serial, Debug와 기본 CMSIS-DAP을 확인한다. 외장 J-Link를 쓰면
  Nordic의 v9.82 요구 조건을 대조한다.
  v0.6.0의 다섯 환경과 후속 영향 검증 기준은 [공개 지원표](05_릴리스/v0.6.0/SUPPORT_MATRIX.md)를 따른다.
- [ ] 이전 공개 tag/Release/asset·역사 lock/evidence는 덮어쓰지 않는다. 새 패키지의 SDK 요구사항과
  migration 안내를 분리한다. 별도 승인된 HOST-W05 이후 작업의 실적을 SDK 전환 실적으로 합치거나 새 OS 지원을 자동 선언하지 않는다.

### SDK-W06 — 문서·원장·마감과 별도 공개 승인

- [ ] README·환경/설치·API/지원 경계·release/migration/known issues와 기계 원장을 같은 exact
  SDK·source·예제·시험 근거로 맞추고 문서 링크·생성 정합 검사를 통과한다.
- [ ] W01~W05의 변경·실제 PASS·FAIL·NOT RUN·비적용, 기존 제한과 잔여 위험을 검토한다.
  필요한 검증이 남으면 6/6이나 SDK 전환 완료로 표시하지 않는다.
- [ ] 완료 항목별 변경·검증·인계를 남기고 커밋·푸시 및 해당 source의 CI를 확인한다. 현재 문서
  계획 작성만으로 SDK 전환 작업의 완료 수를 올리지 않는다.
- [ ] 비공개 package/RC 준비와 공개 tag·Release·catalog 게시를 분리한다. 공개는 새 exact
  source·plan·자산에 대한 **별도 사용자 승인** 뒤 수행하고 공개 URL 설치 smoke를 기록한다.
  과거 v0.5.0/v0.6.0 승인을 v0.7.0 공개 승인으로 재사용하지 않는다.
- [ ] v0.8.0에 전환한 SDK·toolchain·board lock, 변경된 API/설정, 설치·업데이트 회귀와
  지원 제한을 인계한다. [후속 버전 착수 조건](<01_아두이노 코어 설계/02_구현_로드맵.md#후속-버전의-착수와-인계>)

## 3. 착수·인계 규칙

SDK-W01의 비교 기준선과 각 SDK 환경의 확인 상태는 위 착수 기록을 따른다.
SDK 전환 구현은 W01의 새 환경·lock·호환성 근거를 확보한 뒤 SDK-W02에서 진행한다.
중대한 보안 노출·assert·데이터 손상이 발견되면 범위/버전 계획과 별도로 보고하고 대응을 결정한다.
SDK pin 변경이나 backport를 문서 계획만 근거로 자동 수행하지 않는다.

각 작업의 기록에는 변경 source, SDK/board/toolchain, 실행 명령·분모·조건, 결과·실패 원본,
남은 문제와 다음 한 행동을 남긴다. 완료된 기능의 회귀와 새 기능 구현을 섞지 않는다.
상세 기능 배정은 [제품 로드맵](<01_아두이노 코어 설계/02_구현_로드맵.md>), 설치 pin 계약은
[prerequisite 안내](../tools/nu54-prerequisites/README.md), 실기 증거 규칙은
[HIL 안내](../tests/hil/nu54dk/README.md)를 따른다.

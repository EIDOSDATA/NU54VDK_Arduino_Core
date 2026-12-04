# v0.7.0 개발 계획 — NCS 3.4.2 전체 SDK 전환

**Dev-0.7.0의 목표는 기존 Arduino 기능을 NCS 3.4.2로 옮기고, 배포 패키지와 IDE에서 제품명을 `NU54VDK`로 표시하는 것이다.** 공개 v0.6.0은 NCS 3.4.0과 `NU54DK` 메뉴를 사용한다. 두 버전 모두 스케치의 FQBN은 `nucode:zephyr:nu54dk`다. [공개 설치 안내](05_릴리스/v0.6.0/README.md)

| 2026-12-05 기준 | 결과 |
| --- | --- |
| 완료 | **SDK-W01~W06, 6/6**. Nordic DK 실기 23/23, 공개 RC1 실물 호스트 3/3 통과 |
| 실기 장비 | Nordic nRF54L15 DK 3대. 온보드 J-Link로 이미지를 기록하고 MCU에서 읽어 대조했다. 시험별 결과는 [실기 기록](<04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>)에서 확인한다. |
| 실물 호스트 | Windows 11, Ubuntu 26.04.1, macOS 27.2.1에서 공개 RC1 설치와 Nordic DK 실기 통과. [지원표](05_릴리스/v0.7.0/SUPPORT_MATRIX.md) |
| 정식 후보 | 소스 `4c2400979576fc0d864fef2aabf47bb389c68e2a`. 공개 자산 9/9 및 macOS 공개 설치 통과. [v0.7.0 배포 체크리스트](05_릴리스/v0.7.0/RELEASE_CHECKLIST.md) |

## 1. 제품선과 범위

| 제품선 | 배정 작업 | 경계 |
| --- | --- | --- |
| v0.6.0 | M32·M33 | NCS 3.4.0에서 기존 계획을 마감 |
| v0.7.0 | SDK-W01~SDK-W06 | NCS 3.4.2 전환, 기존 기능 유지, NU54VDK 표시명과 두 보드 검증 |
| v0.8.0 | M34~M37 | Security·Storage·Update 확장 |
| v0.9.0 | M38~M41 | Radio·Network 확장 |
| v0.10.0 | M42~M45 | Matter |

포함하는 변경은 NCS·Zephyr·nrfxlib/SDC/MPSL·암호화·MCUboot 등 공식 manifest의 전체 의존성,
대응 toolchain, 필요한 Core/Kconfig/DTS 호환 수정과 설치기·Build Adapter·CI·package 계약이다.
SDK 일부 module만 임의 교체하거나 버전 문자열만 바꾸는 작업으로 완료하지 않는다.

v0.7.0은 같은 nRF54L15 CPUAPP 보드 정의로 NU54VDK와 Nordic nRF54L15 DK를 지원한다. 각 보드의 온보드 프로브는 IDE의 `Tools > Upload probe`에서 선택한다.
새 공개 API, TF-M 적용 범위 확대, 새 storage API, 복수 layout·update transport, 새 radio/network,
Matter, 그 밖의 보드와 추가 호스트 OS 지원은 **v0.7.0 범위 밖**이다. SDK가 새로 제공하는 기능도 자동 노출하지
않는다. 기존 지원 API·profile·저장 형식·layout·기능 의미를 유지하고, 보안·호환성상 변경이
불가피하면 영향과 migration 방안을 별도 결정한 뒤 반영한다. 조용한 기능 삭제·fallback은 금지한다.

기존 `UNSUPPORTED`·`NOT RUN`·사용자 제외 경계는 그대로 출발점으로 삼는다. 새 SDK에 포함됐다는
이유만으로 DF IQ RX, 외부 peer 호환성 또는 미검증 조합을 지원으로 승격하지 않는다.

## 2. 작업 묶음 — 6개

| ID | 작업 | 상태 | 완료 산출물 |
| --- | --- | --- | --- |
| SDK-W01 | 환경·manifest·toolchain·board 기준선 | 완료 | [3.4.2 lock](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/tools/ci/ncs-3.4.2.lock.json)과 [영향·회귀 목록](<00_사전 리서치/05_NCS_3.4.2_전환과_회귀_검토.md#변경-모듈과-먼저-대조할-nu54vdk-경로>) |
| SDK-W02 | 기존 코드·Kconfig 호환 수정 | 완료 | 개발 checkout의 SDK lock 연동, 대표 Feature set 12/12 빌드 및 잘못된 조합 9/9 거부 |
| SDK-W03 | 기존 전체 예제·역할 build와 자원 | 완료 | 공개 예제 204/204, 추가 8/8, Zephyr 210/210 및 대표 자원 비교 |
| SDK-W04 | 기존 기능 영향 HIL 회귀 | 완료 | Nordic DK 3대, 실기 23/23 및 Arduino CLI 업로드와 SerialEcho 복귀. [실기 원장](<04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>), [시험별 UART 및 SWD 기록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/00_Docs/04_%EA%B2%80%EC%A6%9D%20%EA%B8%B0%EB%A1%9D/evidence/sdk-w04-nrf54l15dk-evidence.zip) |
| SDK-W05 | 설치기, 빌더, CI 및 패키지 전환 | 공개 RC1 실물 호스트 3/3 완료 | Windows 11, Ubuntu 26.04.1, macOS 27.2.1 통과. [macOS 실기 기록](<04_검증 기록/evidence/sdk-w05-macos-public-rc1-runtime.json>) |
| SDK-W06 | 문서, 원장, 마감 및 공개 승인 | 정식 게시 및 공개 설치 완료 | [지원표](05_릴리스/v0.7.0/SUPPORT_MATRIX.md), [정식 후보 검증 원장](<04_검증 기록/evidence/sdk-w06-v0.7.0-release-candidate.json>) |

### SDK-W01 — 비교 가능한 전환 기준선

2026-12-01 `Dev-0.7.0`에서 착수했다. 공개 배포의 검증 소스와 개발 브랜치의 출발 SHA를 각각 기록한다.

| 항목 | SDK-W01 기준선 |
| --- | --- |
| 공개 v0.6.0 | 태그와 ZIP의 Core SHA `0a63c501ccd0d2e26298f1ad98a81a99cddc565f`. ZIP SHA-256 `574e9ca574ab28ebd3d0226af67c88694330eece55e089f708b007b4cb5ecb9a` 대조 완료. [공개 검증](05_릴리스/v0.6.0/RELEASE_CHECKLIST.md) |
| 개발 출발점 | `Dev-0.7.0`의 `aaa907130af4b14106ba0e0d91f063ce26ae3a3b`. 당시 작업 트리는 깨끗했고 [CI 9개 작업](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/46595030908)이 통과했다. |
| 예제와 구성 | 공개 ZIP의 예제 경로 204개와 개발 출발점의 예제 원장이 일치한다. Core·주변장치 29개, Bluetooth·Radio 175개. 공개 `boards.txt`의 Feature set 12개, 기존 역할과 실제 검증 근거는 [M33 원장](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/variants/nu54dk/m33-release-readiness.json)과 [v0.6.0 검증 기록](05_릴리스/v0.6.0/TESTING.md)을 따른다. |
| 전환 전 Windows SDK | `C:/ncs/v3.4.0`의 NCS `99553055607b2e9885fbc80ccd11fa9da81c2df0`, Zephyr `bf801e4e3d19e1ffa76164346480cb7734dd2800`, Windows bundle `dcbdc366a1`, board `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`을 [3.4.0 lock](../tools/ci/ncs-3.4.0.lock.json)과 대조했다. |
| 3.4.0 manifest | `D:/n54v070/w01`에 전체 resolve 72개와 활성 freeze 53개를 기록했다. 활성 저장소 53개의 실제 HEAD가 freeze와 일치한다. [3.4.0 manifest](https://github.com/nrfconnect/sdk-nrf/blob/v3.4.0/west.yml) |
| 3.4.2 Windows 후보 | `D:/n54v070/sdk/v3.4.2`에 SDK와 Windows bundle `5f5ef0cea0`을 설치했다. NCS `f0b8ad4c737745efc407b294d99fbc2279ea09a1`, Zephyr `9133dab6b066f9d43a04aa6f645473f499d97522` 및 공식 manifest 원본과 일치한다. Zephyr SDK 1.0.1과 ARM GCC 14.3.0 실행을 확인했다. [SDK 3.4.2 변경과 회귀](<00_사전 리서치/05_NCS_3.4.2_전환과_회귀_검토.md>) |
| 3.4.2 manifest와 보드 | 전체 resolve 72개, 활성 freeze 53개. 실제 HEAD 53개가 freeze와 일치한다. 3.4.0과 비교해 활성 목록은 같고 10개 모듈의 SHA가 바뀌었다. 기존 board gitlink에서 `west boards`가 양쪽 SDK의 `nrf54l15dk/nrf54l15/cpuapp/nu54dk`를 확인했다. |
| 3.4.2 Linux CI 후보 | `ghcr.io/nrfconnect/sdk-nrf-toolchain`의 `v3.4.2`, toolchain ID `197d1ad490`. 레지스트리에서 `linux/amd64` 및 `sha256:54d1b800cc92602b5206b21a447696982177ac89cdef8c8ca8ef5cab419e0046` 대조 완료. W01에서는 컨테이너 식별값을 확인했고 W03에서 같은 lock으로 210개를 빌드했다. [Nordic 패키지](https://github.com/nrfconnect/sdk-nrf/pkgs/container/sdk-nrf-toolchain/1487528867?tag=v3.4.2) |
| 3.4.2 Host 설치 후보 | Windows x64 `5f5ef0cea0`, Linux x64 `197d1ad490`, macOS ARM64 `fa36dcc52a`. 각 Nordic 인덱스에서 archive와 SHA-512를 확인했고 원본과 `ncs-3.4.2-official-archives.json`을 `D:/n54v070/w01`에 보관했다. W01에서 확인한 것은 아카이브 정보다. 이후 초기 후보 `48df0b25`의 CI에서 세 OS의 설치를 확인했다. [Windows](https://files.nordicsemi.com/artifactory/NCS/external/bundles/v3/index-windows-x86_64.json), [Linux](https://files.nordicsemi.com/artifactory/NCS/external/bundles/v3/index-linux-x86_64.json), [macOS](https://files.nordicsemi.com/artifactory/NCS/external/bundles/v3/index-macos-aarch64.json) |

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
[NCS 3.4.2 lock](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/tools/ci/ncs-3.4.2.lock.json)은 두 manifest 원본과 활성 모듈 53개의 checkout SHA를 검증한다.
비활성 19개도 공식 manifest에서 기록했다. 이 중 `nrf-802154`와 `find-my`는 권한이 필요한 원격이라 선언 태그를 유지한다.
다른 비활성 모듈은 선언 SHA 또는 공개 태그의 SHA를 기록했다.
[CI 검증 도구](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/tools/ci/verify_ci_lock.py)의 `--lock`으로 이 후보를 선택할 수 있다.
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

<a id="sdk-w04-fixture"></a>

**공통 nRF54L15 CPUAPP 기능은 Nordic nRF54L15 DK 3대로 검증했다.** Arduino에서는 후보의 `NU54VDK (nRF54L15, Zephyr)`를 선택한다. Zephyr 빌드 대상도 기존 제품 variant인 `nrf54l15dk/nrf54l15/cpuapp/nu54dk`다. LED, 버튼, UART20과 MCU 내부 RRAM, 무선 기능을 이 구성으로 시험한다. NU54VDK의 BQ25186과 VBAT_MON, Nordic DK의 외장 플래시와 확장 헤더는 보드별 회로다. 유선 시험에는 해당 DK의 커넥터에서 시험에 쓰는 GPIO 신호를 확인한다. [고정된 두 보드의 차이](https://github.com/Nucode01/NU54DK_Zephyr_DTS/blob/fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3/00_Docs/02_NRF54L15DK_DELTA.md)

| 장비 | 확인 순서 | 기록할 결과 |
| --- | --- | --- |
| 1대 | Blink, SerialEcho로 시작한 뒤 GPIO, Serial, Analog, 내부 Storage의 해당 시험 | LED 전이, UART 115200 8N1의 `test`에 대한 `NUCODE_M6_ECHO:test` 응답, 시험별 측정값과 복구 |
| 2대 | BLE 연결과 PAwR, ISO/LE Audio, Channel Sounding 등 송수신 역할 시험 | 각 보드의 역할, 송수신 데이터, 종료와 재연결 |
| 최대 3대 | 시험에 지정한 Mesh, 무선 공존, 다중 역할 및 서명 업데이트와 오류 복구 | 대상별 이미지와 UART 결과, STOP 및 정리 상태 |

2026-12-03 Windows에서 온보드 J-Link 3대와 대상 UART20(VCOM1)을 열거했다. 당시 대상 포트는 `COM6`, `COM9`, `COM10`이었다. J-Link 호스트 버전은 9.82였다. 이때 타깃 접속과 펌웨어 쓰기는 각각 0회였다. 실행 시에는 포트를 다시 열거해 프로브와 역할을 맞추고, 실제 사용할 펌웨어의 소스와 SHA-256을 기록한다. SDK-W03의 Zephyr 시험 210개는 빌드 결과이며, 실기는 아래 영향 범위와 각 시험의 결선 조건을 따른다. [USB 열거 기록](<04_검증 기록/evidence/sdk-w04-nrf54l15dk-preflight.json>), [Zephyr 빌드와 펌웨어](<04_검증 기록/evidence/sdk-w03-ncs-3.4.2-zephyr-build-ci.json>), [SDK 변경 영향과 시험 목록](<00_사전 리서치/05_NCS_3.4.2_전환과_회귀_검토.md#변경-모듈과-먼저-대조할-nu54vdk-경로>)

**기존 NU54VDK 검증의 적용 범위**

공개 v0.6.0과 초기 후보 `48df0b25`에서 생성한 `0.7.0-rc.1` ZIP의 `upload.py`, `probe_guard.py`, `board.cmake` 및 업로드 레시피를 대조했다. 해당 파일과 레시피는 같고 두 SDK의 Zephyr `pyocd.py`도 동일하다. 이후 공개 RC1을 위해 Nordic DK 온보드 J-Link 전용 IDE 메뉴와 정확한 프로브 일련번호 확인을 추가했다. 두 보드는 같은 FQBN을 사용한다. [패키지 대조와 검토 원장](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/8e7632d5b979cec3d96426d09f4256ed51c5f658/00_Docs/document-review.json)

| 항목 | 기존 결과 | v0.7.0에서의 처리 |
| --- | --- | --- |
| CMSIS-DAP 업로드 | 공개 v0.6.0 Windows 11의 IDE Blink Upload 통과. macOS 27은 C12 후보에서 업로드와 LED 동작 확인, 최종 후보의 Blink 이미지 일치. [소스별 기록](05_릴리스/v0.6.0/TESTING.md) | 기존 근거를 사용한다. SDK-W04와 W05는 Nordic DK의 J-Link로 진행하며 CMSIS-DAP 재시험을 선행 조건으로 두지 않는다. |
| 전원 관리 IC 통신 | NU54VDK에서 BQ25186의 `MASK_ID`를 TWIM20/21/22로 읽어 모두 `0x41` 확인. [M24 실기](<04_검증 기록/41_M24_M26_온보드_protocol_교정과_실기_재검증.md>) | 보드 전용 I2C 결과를 보존한다. Nordic DK에서 BQ25186 예제를 실행하는 단계는 없다. |
| DFU 도중 전원 차단 | M30에서 4개 시점에 각 3회, 차단 후 복구 12/12 통과. [M30 실기](<04_검증 기록/161_M30_W08_실제_전원_HIL과_M30_완료.md>) | 이번에는 SDK 변경의 영향을 받는 서명, 업데이트, 거부와 복구를 검증한다. 물리 차단 시험의 확대는 M36 범위다. |
| 배터리 및 전원 레일 | 충전 전류와 전압, 재충전, SYS_REG 레일의 실측은 `NOT RUN`. [M15 전기 검증 범위](<04_검증 기록/17_M15_NU54DK_Board_System_기준선.md>) | 배터리 전기 측정은 SDK-W04와 W05의 완료 조건에서 제외한다. |

- [x] W01에서 확정한 영향 matrix에 따라 기존 GPIO/Serial/Analog/Storage·BLE·ISO/Audio·CS·Mesh·
  DFU·공존의 적용 경로를 검증한다. 기존 기능의 정상·오류·취소·복구·유한 soak 기준을 유지한다.
- [x] 관련 SDK 패치 조건을 포함해 latency/Subrating 전환, CIS 종료 부하, BIS 재가입/손실,
  CS 종료/peer loss, Mesh LPN 해제, BLOB 및 signed MDFU, watchdog 사용 중의 부팅과 업데이트를 확인한다.
  3.4.2에서 바뀐 PAwR 응답 순서·재동기·종료, BLE peripheral의 연결 직후 데이터 교환과
  MCUboot 이미지·슬롯 경계를 추가로 확인한다.
  direct-XIP·serial recovery·Find Hub는 사용 여부를 먼저 확인한다. 비대상 칩·미사용 기능은 근거를 기록한다.
- [x] 기존 3.4.0 기반 image에서 새 image로의 승인된 업데이트 경로, invalid image/key 거부,
  counter/rollback·설정 보존을 검증한다. 새 power-cut·layout/transport 확장은 M36의 별도 범위다.
- [x] 지정한 J-Link와 UART의 대응, 소스, 이미지 해시, 시험 식별값(nonce), 필요한 모든 UART 결과, STOP 및 정리 상태를 기록한다. 실패와 미실행 기록은 원본 그대로 보관한다. 지정한 이미지의 섹터만 기록하며 mass erase, unlock, recover는 사용하지 않는다.
- [x] 정밀 RF/audio/거리 보정·사용자 후속 외부 peer 등 기존 제외를 새 필수 기능으로 늘리지 않는다.
  CS loss/counter gap의 기존 비차단 정책과 새로운 assert·fault·데이터 손상은 구분한다.

<!-- sdk-w04-results-begin -->
#### 실제 시험 결과

Nordic nRF54L15 DK 3대로 기본 주변장치 4개, 무선 16개, 서명 업데이트 3개를 통과했다. 아래 시도 수에는 실패 후 재실행이 포함된다. 원장의 `results`에 항목별 시간, 영수증 경로와 해시가 있다. [실기 원장](<04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>), [시험별 UART 및 SWD 기록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/00_Docs/04_%EA%B2%80%EC%A6%9D%20%EA%B8%B0%EB%A1%9D/evidence/sdk-w04-nrf54l15dk-evidence.zip)

| 구분 | 시험 | 최종 결과 | 시도 수 |
| --- | --- | --- | ---: |
| 기본 주변장치 | GPIO 출력과 LED 전이 (`Blink`) | PASS, LED 전이 10회 | 1 |
| 기본 주변장치 | UART20 송수신 (`SerialEcho`) | PASS | 1 |
| 기본 주변장치 | ADC 샘플 (`Analog`) | PASS | 1 |
| 기본 주변장치 | 내부 RRAM 저장 및 재시작 (`Storage`) | PASS | 1 |
| 무선 | BLE 타이밍 및 Subrating (`timing`) | PASS, Subrating 전환 응답 40회 | 1 |
| 무선 | PAwR 광고와 응답 (`pawr`) | PASS | 1 |
| 무선 | 연결형 ISO 스트림 (`cis`) | PASS | 1 |
| 무선 | 브로드캐스트 ISO 스트림 (`bis`) | PASS | 1 |
| 무선 | Mesh 다중 역할 (`mesh`) | PASS | 1 |
| 무선 | Channel Sounding (`cs`) | PASS, 측정 절차 100회, 재시작 20회, 재연결 20회 | 1 |
| 무선 | BLE와 Bluetooth Mesh 공존 (`ble_mesh`) | PASS, BLE 송신 4000, 수신 4000, 최대 간격 151 ms, RADIO 송신 4000, 수신 4000, 최대 간격 303 ms | 3 |
| 무선 | BLE와 IEEE 802.15.4 공존 (`ble_154`) | PASS, BLE 송신 4000, 수신 4000, 최대 간격 250 ms, RADIO 송신 4000, 수신 4000, 최대 간격 43 ms | 3 |
| 무선 | BLE와 ESB 공존 (`ble_esb`) | PASS, BLE 송신 4000, 수신 4000, 최대 간격 159 ms, RADIO 송신 4000, 수신 4000, 최대 간격 23 ms | 1 |
| 무선 | LE Audio BAP (`bap`) | PASS | 1 |
| 무선 | Mesh BLOB 전송 (`blob`) | PASS, 수신 보드 2대 각 10회, 객체 해시 및 STOP 확인 | 1 |
| 무선 | CIS 종료 부하 (`cis_risk`) | PASS | 1 |
| 무선 | CS 피어 유실 (`cs_loss`) | PASS | 3 |
| 무선 | CS 중단과 복구 (`cs_risk`) | PASS | 1 |
| 무선 | BLE NUS 데이터 교환 (`nus`) | PASS | 1 |
| 무선 | PAwR 슬롯 순서, 동기 유실과 재동기 (`pawr-order-resync`) | PASS, 세션 3회 | 1 |
| 서명 업데이트 | 서명 BLE DFU와 거부 및 복구 (`signed-ble-dfu`) | PASS, 3.4.0에서 시작, 3.4.2 정상 업데이트 10회, 부정 요청 100회 거부, 미확정 이미지 롤백 | 1 |
| 서명 업데이트 | 서명 Mesh DFU와 역할별 복구 (`signed-mesh-dfu`) | PASS, 수신 보드 2대에 각 5회 적용, 3.4.0 설정 복원 및 롤백 확인 | 1 |
| 서명 업데이트 | 작동 중인 워치독을 사용한 MCUboot 업데이트 (`signed-active-watchdog`) | PASS | 1 |

**추가 확인**

- Windows Arduino CLI의 `upload_probe=dk_jlink`로 Blink를 기록하고 읽기 대조 후 LED 전이 10회를 확인했다. 마지막 SerialEcho 복귀 영수증에는 DK 3대의 결과가 있다.
- PAwR 및 ACL 자원 재사용과 BLE/Mesh, IEEE 802.15.4, ESB 공존 및 BAP의 독립 판정을 확인했다. 각 보조 결과는 실기 원장의 `supplementary_checks`에서 원본 시도와 연결된다.
- Blink에 사용한 초기 후보 소스는 `48df0b25`이고 BLE 타이밍 펌웨어의 소스는 `39cbdf97`이다. 나머지 이미지와 전환 시험의 이전 버전, 서명 후보는 해당 영수증의 해시로 식별한다.
- MCUboot의 해시 및 이미지 교체 중 워치독 활성 상태를 확인했다. 예상 밖의 워치독 리셋은 0회였다.
- 설정 433개를 대조했다. 대상 빌드에서 활성화된 구성 0개인 항목은 `BOOT_DIRECT_XIP`, `BT_FAST_PAIR_FHN`, `MCUBOOT_SERIAL`이다.
- 15분 주기 감시는 30회 기록했다. 관측 간 최대 간격은 900.7초였다.

**공존 시험의 시도별 측정값**

- BLE/Mesh 1차, W03 원본 시험 펌웨어, FAIL. BLE 수신 4000/4000, 최대 간격 200 ms. Mesh 수신 4000/4000, 최대 간격 659 ms. 허용 최대 간격 500 ms.
- BLE/Mesh 2차, W03 원본 시험 펌웨어, PASS. BLE 수신 4000/4000, 최대 간격 201 ms. Mesh 수신 4000/4000, 최대 간격 405 ms. 허용 최대 간격 500 ms.
- BLE/Mesh 3차, 수정 시험 펌웨어(ACK 대기 180 ms), PASS. BLE 수신 4000/4000, 최대 간격 151 ms. Mesh 수신 4000/4000, 최대 간격 303 ms. 허용 최대 간격 500 ms. 최대 간격에서 도착한 패킷 3809, 패킷당 최대 재전송 1회. 직전 패킷과 해당 패킷의 재전송은 각각 1회, 0회. READY에서 시험 소스 SHA-256 확인(dut, mesh_peer).
- BLE/IEEE 802.15.4 1차, W03 원본 시험 펌웨어, FAIL. 플래시 초기화 시간 초과. UART 측정 시작 전 종료.
- BLE/IEEE 802.15.4 2차, W03 원본 시험 펌웨어, FAIL. BLE 수신 4000/4000, 최대 간격 199 ms. 802.15.4 수신 3981/4000, 최대 간격 303 ms. 무선 피어 송신 실패 19회. 첫 송신 오류는 시퀀스 177의 0x01 (CCA 채널 사용 중).
- BLE/IEEE 802.15.4 3차, 수정 시험 펌웨어(재전송 대기 17 ms), PASS. BLE 수신 4000/4000, 최대 간격 250 ms. 802.15.4 수신 4000/4000, 최대 간격 43 ms. 전송 API 제출 4002회, API 재전송 2회, 드라이버 재전송 922회, 패킷당 최대 재전송 1회. 고유 시퀀스 0-3999 수신 4000개, 중복 0개, 드라이버 수신 4000개, 버림 0개, 해시 오류 0개. 첫 재전송은 시퀀스 899, 오류 0x01. READY에서 시험 소스 SHA-256 확인(dut, radio_peer).

각 시도의 측정값, 대상별 UART와 빌드 당시 소스 및 이미지 해시는 실기 원장의 `coexistence` 항목에서 찾을 수 있다.
Mesh 시험 소스 `f95300c2`와 최종 소스 `794d69ee`를 같은 컴파일러로 비교했다. 전처리 결과에 IEEE 802.15.4 전용 상수 3개가 추가됐고, 같은 진단 ID로 빌드한 두 역할의 오브젝트는 적재 섹션과 재배치 항목이 일치했다. ZIP의 `build/coex-logic-comparison.json`에 비교 결과가 있다.
최종 소스를 기존 진단 ID로 링크한 두 역할의 HEX는 보드에 기록한 HEX와 바이트 단위로 일치했다. 실제 최종 소스 ID로 링크한 BIN에서는 역할마다 64바이트 진단 문자열 한 곳에서만 차이가 났다. ZIP의 `build/coex-logic-linked-comparison.json`에 이미지별 SHA-256과 문자열 위치가 있다.

**Channel Sounding 최초 피어 유실과 복구**

- 1차, W03 기본 이미지, FAIL. 플래시 초기화 시간 초과로 측정 시작 전 종료.
- 2차, W03 기본 이미지, FAIL. 첫 거리 측정값을 받기 전에 반사기를 리셋해 피어 유실 주입 성공. 재연결 후 기본 이미지의 첫 측정은 로컬/피어 97/97단계로, 진단 시험 기준은 256/256단계. 양쪽 세션 정리 확인.
- 3차, 최대 256단계 진단 이미지, PASS. 첫 거리 측정값을 받기 전에 반사기를 리셋해 피어 유실 주입 성공. 재연결 후 첫 측정에서 로컬/피어 256/256단계 확인. 리셋 전과 재연결 후 UART에서 채널 맵 반복 3회, 최대 256단계, 로컬/피어 버퍼 4352/2820바이트 확인. 재연결 후 256/256단계 유효 거리 측정 20회(첫 카운터 0, 마지막 19). 양쪽 세션 정리 확인.

진단 이미지의 소스 패치, 역할별 설정과 빌드 매니페스트, 실제 UART는 실기 원장의 `cs_peer_loss` 항목에서 확인할 수 있다.

**실패와 재실행**

- J-Link 장치 식별의 첫 실행은 Windows의 임시 파일 잠금(WinError 32)으로 세션 정리에 실패했다. 후속 실행에서 세 DK의 식별과 세션 종료를 확인했다. 원본은 ZIP의 `fixture/identity-first-close-fail.json`과 `fixture/identity-results.json`에 있다.
- Arduino CLI J-Link 업로드 (`arduino-cli-dk-upload`)에서 개발 체크아웃이 호스트 Python에서 pyOCD를 찾지 못해 업로드 전에 중단됨. Nordic DK의 프로브 탐색을 고정 SDK Python에서 실행하도록 수정 (1회). 이후 마지막 실행에서 PASS를 확인했다.
<!-- sdk-w04-results-end -->

### SDK-W05 — 설치·빌드·배포 도구 전환

<a id="sdk-w05-package"></a>

<!-- sdk-w04-candidate-begin -->
시험 대상은 GitHub에 게시된 `0.7.0-rc.1`과 NCS 3.4.2다. 태그의 소스는 `35877169a6cffdd77def244695b525c2281a13c3`이다. [GitHub Release](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.7.0-rc.1), [Boards Manager RC 인덱스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/download/v0.7.0-rc.1/package_nucode_nu54dk_rc_index.json)
<!-- sdk-w04-candidate-end -->

**실물 호스트 3/3 완료.** 각 호스트에 공개 패키지를 설치하고 Nordic nRF54L15 DK 한 대를 USB로 연결한다. 같은 FQBN `nucode:zephyr:nu54dk`로 빌드한다.

| 실물 호스트 | 상태 | 근거 또는 다음 작업 |
| --- | --- | --- |
| Windows 11 x64 | PASS | 기본 Arduino 프로필에서 0.6.0을 갱신. IDE 2.3.11 메뉴 확인, 내장 CLI로 Blink와 SerialEcho 업로드, LED와 UART, 하드웨어 중단점 및 재개 확인. [실기 기록](<04_검증 기록/evidence/sdk-w05-windows-public-rc1-runtime.json>) |
| Ubuntu 26.04.1 LTS x86_64 | PASS | Boards Manager로 0.6.0 갱신. IDE 메뉴, CLI의 J-Link 업로드, LED, GDB 하드웨어 중단점과 재개, UART 6/6 확인. GDB 서버와 최초 UART 시험의 오류 및 복구를 기록했다. [Linux 실기 기록](<04_검증 기록/evidence/sdk-w05-linux-public-rc1-runtime.json>) |
| macOS 27.2.1 Apple Silicon | PASS | 공개 RC1 갱신과 IDE 메뉴를 확인했다. 같은 Blink HEX로 J-Link 업로드를 재시험해 LED0 GPIO 전이, GDB 하드웨어 중단점과 재개, SerialEcho 6/6을 통과했다. 공식 SEGGER arm64 라이브러리를 표준 경로에 배치해 최초 프로브 열거 실패를 해결했다. [macOS 실기 기록](<04_검증 기록/evidence/sdk-w05-macos-public-rc1-runtime.json>) |

#### 호스트별 완료 기준

- Boards Manager의 `NUCODE NU54VDK Zephyr Boards` 버전, 패키지 소스, SDK 3.4.2와 해당 OS의 툴체인을 확인한다. 설치 완료 기록은 `prerequisites/v3.4.2/ready.json`이다.
- IDE에서 보드 `NU54VDK (nRF54L15, Zephyr)`, 예제 메뉴 `NUCODE NU54VDK`, 예제 Blink와 SerialEcho, `Nordic DK onboard J-Link (exact serial)` 옵션을 확인한다.
- 해당 DK의 J-Link로 Blink를 업로드하고 LED 전이를 확인한다. 같은 빌드의 ELF로 하드웨어 중단점 적중과 재개 후 LED를 확인한다. SerialEcho를 업로드하고 115200 8N1에서 송수신과 재연결을 확인한다. [업로드와 디버그](<02_빌드 설계/05_업로드와_디버그.md>)
- 사용한 IDE 또는 CLI 경로, 각 단계의 PASS, FAIL, NOT RUN과 최초 오류 및 복구를 OS별로 기록한다. Windows에서는 SDK 압축 해제를 중단한 뒤 같은 SHA-256의 공식 아카이브를 탐색 가능한 tar로 풀고 설치기를 다시 실행해 통과했다.

#### 패키지와 CI에서 확인한 범위

| 대상 | 결과 |
| --- | --- |
| 공개 RC1 | 공개 자산 7개와 세 OS의 초기 Python 아카이브를 익명으로 내려받아 크기와 SHA-256을 확인했다. 세 OS CI에서 설치 후 Blink를 빌드하고 ARM 이미지를 대조했다. Windows 격리 CLI의 `--skip-post-install` 검사와 기본 프로필 실기는 개별 기록에 있다. [공개 자산과 CLI 기록](<04_검증 기록/evidence/sdk-w05-public-rc1.json>), [RC1 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/47162275088) |
| 초기 후보 `48df0b25` | 세 OS 각각 예제 204/204 빌드, 잘못된 Feature set 9/9 거부. ARM 이미지와 메모리 사용량이 일치했다. 비서명 199개는 정규화 HEX, 서명 5개는 서명과 앱 및 부트 이미지를 비교했다. 부트 이미지에서는 CI 공개 키 영역을 제외했다. [전수 빌드 기록](<04_검증 기록/evidence/sdk-w05-ncs-3.4.2-installed-examples-ci.json>), [CI 30/30](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/46988088514) |
| 초기 Windows 갱신 시험 | `d23c5ded`에서 스케치 보존, 이전 ready 파일 거부, 제거 및 재설치 후 Blink를 확인했다. 첫 압축 해제는 20분 한도를 넘겼고, 활성 모듈 53개를 대조한 SDK로 복구했다. 당시 IDE 화면 확인은 입력 권한으로 중단됐다. 공개 RC1의 메뉴 확인 결과는 위 Windows 실기에 있다. [갱신과 재설치 기록](<04_검증 기록/evidence/sdk-w05-windows-candidate-lifecycle.json>) |

설치기는 SDK 및 OS별 툴체인 해시와 전체 모듈 리비전을 대조한다. 설치 캐시와 빌드 manifest에는 SDK, 툴체인, profile과 소스가 반영된다. 초기 시험에서 설치본의 Git gitlink 의존성, macOS의 `aarch64`와 `arm64` 대응, 집계기의 버전별 pin 선택을 수정했다. [첫 후보](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/46976318095), [설치본 수정](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/46978325962), [세 OS 재검증](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/46983882838), [설치 입력](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/8e7632d5b979cec3d96426d09f4256ed51c5f658/tools/nu54-prerequisites/README.md)

공개 RC1의 예제 안내는 MixedGattCocLinks와 MixedRoleLinks의 세 역할을 반영한 376개 역할을 담는다. M33 당시 검증한 안내는 372개 역할이다. 정식 v0.7.0의 지원표와 마이그레이션은 W06 공개 기록에 있다.

### SDK-W06 — 문서·원장·마감과 별도 공개 승인

[릴리스 문서](05_릴리스/v0.7.0/README.md)와 [정식 후보 검증 원장](<04_검증 기록/evidence/sdk-w06-v0.7.0-release-candidate.json>)에서 시험의 exact 소스와 실제 범위를 확인한다. 정식으로 게시한 대상은 후보 소스 `4c2400979576fc0d864fef2aabf47bb389c68e2a`와 원장에 해시로 연결한 자산이다.

- [x] README·환경/설치·API/지원 경계·release/migration/known issues와 기계 원장을 같은 exact
  SDK·source·예제·시험 근거로 맞추고 문서 링크·생성 정합 검사를 통과한다.
- [x] W01~W05의 변경·실제 PASS·FAIL·NOT RUN·비적용, 기존 제한과 잔여 위험을 검토한다.
  필요한 검증이 남으면 6/6이나 SDK 전환 완료로 표시하지 않는다.
- [x] 변경과 검증 근거를 기록하고 정확한 후보 소스를 `Dev-0.7.0`에 반영했다. 같은 소스에서 세 OS의 설치와 Blink 빌드를 확인했다. [정식 후보 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/47363042339)
- [x] 재배포 검토와 별도 승인을 확인하고 태그·자산·stable 인덱스를 게시했다. [공개 설치 원장](<04_검증 기록/evidence/sdk-w06-v0.7.0-publication.json>)
- [x] v0.8.0에 전환한 SDK·toolchain·board lock, 변경된 API/설정, 설치·업데이트 회귀와
  지원 제한을 인계한다. [후속 버전 착수 조건](<01_아두이노 코어 설계/02_구현_로드맵.md#후속-버전의-착수와-인계>)

## 3. 착수·인계 규칙

SDK 및 툴체인의 비교 기준은 W01, 코드 호환 수정과 재검증 결과는 W02에서 확인한다.
중대한 보안 노출·assert·데이터 손상이 발견되면 범위/버전 계획과 별도로 보고하고 대응을 결정한다.
SDK pin 변경이나 backport를 문서 계획만 근거로 자동 수행하지 않는다.

각 작업의 기록에는 변경 source, SDK/board/toolchain, 실행 명령·분모·조건, 결과·실패 원본,
남은 문제와 다음 한 행동을 남긴다. 완료된 기능의 회귀와 새 기능 구현을 섞지 않는다.
상세 기능 배정은 [제품 로드맵](<01_아두이노 코어 설계/02_구현_로드맵.md>), 설치 pin 계약은
[prerequisite 안내](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/8e7632d5b979cec3d96426d09f4256ed51c5f658/tools/nu54-prerequisites/README.md), 실기 증거 규칙은
[HIL 안내](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/tests/hil/nu54dk/README.md)를 따른다.

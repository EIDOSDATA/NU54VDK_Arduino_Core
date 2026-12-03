# 개발 인계

**v0.6.0을 공개했습니다.** GitHub 릴리스, 공개 인덱스와 설치 검증은 [340번 기록](<04_검증 기록/340_v0.6.0_정식_게시와_공개_설치_검증.md>)에 있습니다. C11 실기와 C12의 Arduino IDE Upload 결과는 [소스별 검증 근거](<05_릴리스/v0.6.0/TESTING.md>)에서 확인할 수 있습니다.

W06은 실제 PASS 46개와 사용자 승인 3개(#29·40·44)를 구분하여 수락 마감했다.
원형 strict 기술 완료는 미충족이며 #29 원인 분석은 유예했다.
[310번 수락 마감](<04_검증 기록/310_M33_W06_사용자_수락_마감_완료.md>), [311번 명시 수락 정정](<04_검증 기록/311_M33_W06_명시_수락_정정과_HOST_W04_착수.md>)과
[공개 hash 참조](<04_검증 기록/evidence/m33-w06-b46ce570/closure-reference.json>)가 최종 결과다. 현행 범위는
[M33 TODO의 W06 절](TODO_M33.md#m33-w06--자원회귀상호운용)이 소유한다.
실제 작업본·source·진행 항목·종료 증거와 과거 자료의 위치는 [M33 인계](M33_HANDOFF.md)에서 찾는다.

2026-12-01 공개 후 유지보수에서 저장소 이름을 NU54VDK Arduino Core로 반영했습니다. Boards Manager 주소와 다운로드 링크는 새 저장소를 가리킵니다. 공개 v0.6.0의 카탈로그와 IDE 메뉴는 NU54DK로 표시합니다. 소스의 NU54VDK 표시명은 차기 공개 패키지에 적용합니다. [설치 안내](05_릴리스/v0.6.0/README.md), [문서 감사 원장](document-review.json)

공개 후 사용자 문서에는 [Arduino IDE의 Feature set 선택](05_릴리스/v0.6.0/FEATURE_SETS.md)과 [첫 예제 실행 안내](05_릴리스/v0.6.0/EXAMPLE_WALKTHROUGH.md)가 있습니다.

v0.6.0 공개 후 Linux의 CMSIS-DAP USB 접근 권한과 업로드 잠금 디렉터리 복구 절차를 정리했습니다. Ubuntu 26.04.1에서 udev 적용 후 프로브 인식과 권한 조정 후 잠금 획득을 확인했습니다. 후속 IDE 업로드 완료와 보드 동작은 미확인입니다. [Linux 문제 해결](05_릴리스/v0.6.0/TROUBLESHOOTING.md#linux에서-업로드-오류가-날-때), [343번 진단 기록](<04_검증 기록/343_v0.6.0_Ubuntu_USB와_업로드_잠금_권한.md>)

## 현재 상태

| 범위 | 상태·정본 |
| --- | --- |
| 현재 제품 | [stable v0.6.0](<05_릴리스/v0.6.0/README.md>) |
| SDK 전환 | [v0.7.0](TODO_v0.7.0.md) NCS 3.4.0에서 3.4.2로 직접 전환. `Dev-0.7.0`에서 SDK-W01~W03 완료, SDK-W05 세 OS의 후보 설치와 예제 전수 시험 통과, 3/6 완료 |
| v0.6.0 개발 | M32 12/12, M33 W07 최종 후보와 W08 공개 설치 완료. W06 수락 예외 보존 — [계획](TODO_v0.6.0.md) |
| Host | **8/8**, 지원 목표 검증 **5/5**. HOST-W08 최종 패키지와 공개 설치 확인 완료 |
| HOST-W06 마감 검증 | H12 `6364a1d9955f79fef0ac1f3219883a9d77e24f32`: 세 OS 각204예제·거부9개, 204개 실제 image 비교 PASS. native30/30·software9/9·prerequisite3/3·build-only6/6 — [322번](<04_검증 기록/322_HOST_W06_H12_native_전체_검증_마감과_W07_준비.md>). 실제 OS USB gate는 NOT_RUN |
| HOST-W07 배정 검증 | 다섯 목표 행 완료. [v0.6.0 지원표](<05_릴리스/v0.6.0/SUPPORT_MATRIX.md>), [소스별 실행 근거](<05_릴리스/v0.6.0/TESTING.md>) |
| 저장소·브랜치 | Windows 보존본 `D:/w06/a/user/hardware/nucode/zephyr`; v0.6.0 배포 기록 브랜치는 `Release-0.6.0` |
| 실제 작업본·source | Windows는 `D:/w06/control/continuation.json`의 `active_workflow`; Mac은 최신 writer 해제 기록과 현재 checkout 대조 후 새 control 원장 |
| 현재 이력 | 사용자 요청으로 M33의 main 이후 87 commit을 하나로 정리; [원본 bundle·복구](M33_HANDOFF.md#m33-원본-이력-보관--2026-10-07-squash) |
| 개발 검증 방식 | [W06 재설계](<02_빌드 설계/11_M33_W06_검증_파이프라인_재설계.md>) — 실패별 수정과 최종 동일 source gate를 분리 |
| 다음 개발 작업 | [v0.7.0 재개 순서](#v070-재개-순서) |
| 검증 결과·종료 증거 | 해당 Host control 원장과 전달 manifest에서 source·attempt 원본 확인. 과거 PASS를 현재 source 실적으로 합성하지 않음 |
| 실제 재개 절차·보존 자료 | [M33 인계](M33_HANDOFF.md) |

## v0.7.0 재개 순서

Windows NCS 3.4.2의 활성 모듈 53개와 OS별 툴체인을 [전환 lock](../tools/ci/ncs-3.4.2.lock.json)에
기록했다. 기존 NU54VDK 타깃에서 Zephyr `hello_world`와 제품 대표 시나리오 9개를 빌드했다.
[기준선과 영향 검토](TODO_v0.7.0.md#sdk-w01--비교-가능한-전환-기준선),
[호환 빌드](TODO_v0.7.0.md#sdk-w02--기존-코드구성-호환)

1. 개발 checkout에서 `NUCODE_NCS_ROOT=D:/n54v070/sdk/v3.4.2`와
   `NUCODE_TOOLCHAIN_ROOT=D:/n54v070/sdk/toolchains/5f5ef0cea0`로 Arduino CLI를 실행한다.
   대표 Feature set 12개 빌드와 잘못된 조합 9개 거부를 확인했다. 증거는 `D:/n54v070/ard`에 있다.
2. SDK-W03을 마쳤다. Windows 개발 소스 `f02810ff`의 권장 설정 예제 204/204와 우선 검증
   대상 8/8개가 통과했다. 같은 소스에서 RAM 경고 예제 2개와 대표 Feature set 12개의 3.4.0 및 3.4.2
   자원 사용량을 비교했다. 3.4.2 lock을 사용한 Linux CI에서 Zephyr 210개도 통과했다.
   [기존 시험 결과](TODO_v0.7.0.md#sdk-w03--기존-전체-build자원-회귀), [Zephyr CI 기록](<04_검증 기록/evidence/sdk-w03-ncs-3.4.2-zephyr-build-ci.json>)
3. SDK-W05의 `0.7.0-rc.1` 후보 `48df0b25`가 Windows, Linux, macOS에서 각각 예제 204개 빌드와
   잘못된 Feature set 9개 거부를 통과했다. 펌웨어 204개의 세 OS 비교도 통과했다.
   후보와 원본 CI 산출물은 `D:/n54v070/w05-ci/46988088514`에 보관했다.
   후보 패키지와 CLI에서 `NU54VDK` 표시명과 기존 FQBN을 확인했다.
   [설치본 전수 검증 기록](<04_검증 기록/evidence/sdk-w05-ncs-3.4.2-installed-examples-ci.json>)
4. 보드를 확보하면 CMSIS-DAP V2와 UART 역할부터 확인한다. 첫 IDE 업로드 전에 후보의
   Boards Manager, 보드와 예제 메뉴 화면을 재확인한다. 이어서 SDK-W05 업로드, 실행, Serial,
   Debug와 SDK-W04 기존 기능, 오류 복구 및 펌웨어 업데이트를 확인한다.
   첫 확인에 사용할 Windows 후보의 Blink와 SerialEcho 펌웨어, 해시와 빌드 manifest는
   `D:/n54v070/w05-ci/46988088514/first-board-smoke`에 보관했다.
   [SDK-W04](TODO_v0.7.0.md#sdk-w04--기존-기능-영향-hil-회귀)
5. SDK-W06에서 문서, 검증 결과, CI와 배포 후보를 마감한다. 해당 후보의 공개 승인을 받은 뒤
   태그, 릴리스, Boards Manager 인덱스를 게시하고 공개 URL에서 직접 설치를 확인한다.

2026-12-03 보드 연결 전 빌드와 설치 후보 검증을 마쳤다. 보드 업로드와 런타임 검증은 대기 중이다.

## 후속 계획과 공개 후 확인

- v0.7.0의 NCS 3.4.2 전환으로 기존 기능과 설치를 검증한다. 다음 순서는 v0.8.0 보안·저장·업데이트,
  v0.9.0 무선·네트워크, v0.10.0 Matter다.
- 공개 v0.6.0의 Ubuntu 26.04.1 native IDE 업로드와 보드 동작은 후속 확인 항목이다. v0.7.0의
  Host 검증은 공개 지원표의 Windows 11, Ubuntu 26.04 WSL2, macOS 27을 중심으로 변경 영향을 확인한다.
  Ubuntu 24.04와 macOS 26은 해당 계열의 기존 근거로 참조한다.
  [지원표](05_릴리스/v0.6.0/SUPPORT_MATRIX.md)
- M33-W06의 #29 원인 분석은 유예다. 외부 Apple/Google 서비스와 외장 장치의 실사용은 사용자 후속
  `NOT_RUN`이다. 독립 ARF 개선은 v0.7.0 이후의 별도 버전 검토 항목이다.
  [ARF 우선순위](<01_아두이노 코어 설계/18_문서_전면검토와_개선_마일스톤.md#우선순위와-릴리스-배치>)

## 먼저 읽기

1. [AGENTS](../AGENTS.md)와 [M33 인계](M33_HANDOFF.md).
2. [v0.7.0 SDK 전환 계획](TODO_v0.7.0.md)과 [NCS 3.4.2 회귀 검토](<00_사전 리서치/05_NCS_3.4.2_전환과_회귀_검토.md>). v0.6.0 Host 재현이 필요하면 [M33 TODO](TODO_M33.md)의 W07·W08과 [RC1 실기 절차](<02_빌드 설계/15_Host_RC1_실기_도구와_증거_절차.md>)를 참조한다.
3. HOST-W07의 OS별 소스, 빌드, 장치 검증과 C12의 IDE Upload 결과는 [검증 근거](<05_릴리스/v0.6.0/TESTING.md>)에서 확인한다.
4. 과거 실패 원인이 필요할 때 [302번](<04_검증 기록/302_M33_W06_빌드_통과와_runtime_중단_인계.md>)·
   [303번](<04_검증 기록/303_M33_W06_재실행_최소화와_checkpoint_개선_계획.md>)의 해당 절만 참조.
5. 과거 개발49 완료와 판단 정정은 [306번](<04_검증 기록/306_M33_W06_개발_49개_완료와_최종_빌드_중단_인계.md>)·[307번](<04_검증 기록/307_M33_W06_연속검증_판단_정정과_마감_계획.md>)의 역사 기록이다. W06 증거 해석이 필요할 때만 [W06 절](TODO_M33.md#m33-w06--자원회귀상호운용)과 [재설계](<02_빌드 설계/11_M33_W06_검증_파이프라인_재설계.md>)를 참조하며 #29 분석은 유예한다.

완료 TODO 6개와 과거 실기·릴리스 기록은 현행 지시가 아니다. [읽기·보존 범위](README.md#todo-읽기갱신-범위)를 따른다.
이전 인계의 긴 source별 일지는 Git 이력과 번호별 검증 기록에 보존하며 이 진입점에 반복하지 않는다.

## 실행 경계

- 실기 writer와 로컬 무거운 build/HIL은 하나. 이번에 허용된 병렬 문서/파일 검토는 같은 범위만 다룬다.
- 실패를 다시 확인할 때는 원본을 보존하고 실제 변경의 영향 범위만 검증한다.
- Windows 새 작업·cache·임시는 D 아래이며 C의 NCS/toolchain은 입력으로만 사용한다. Mac은 새 로컬 work root와 고정 `/opt/nordic/ncs`를 사용한다.
- NCS 3.4.0과 board/toolchain pin 유지. 3.4.2 전체 전환은 [v0.7.0](TODO_v0.7.0.md)이다.
- 현재 장치·symlink·firmware·STOP은 재개 시 실제 확인한다. 삭제된 파일이나 옛 hash로 PASS를 합성하지 않는다.
- Host 단위 검사, 빌드와 실제 장치 결과는 각 소스에 연결한다. Apple/Google 서비스 및 외부 장치는 사용자 후속 `NOT_RUN`이다.
- v0.6.0 공개와 설치 검증은 [릴리스 체크리스트](<05_릴리스/v0.6.0/RELEASE_CHECKLIST.md>)에 기록했다. 후속 SDK 전환은 [v0.7.0 계획](TODO_v0.7.0.md)의 범위에서 시작한다.

## 과거 결과 찾기

| 필요한 근거 | 문서 |
| --- | --- |
| v0.5.0 공개·지원 경계 | [274번](<04_검증 기록/274_v0.5.0_정식_릴리스_승인과_공개.md>) · [v0.5.0 Testing](<05_릴리스/v0.5.0/TESTING.md>) |
| M29-W01~W08 8/8 완료와 M30 인계 | [ATT/GATT·L2CAP 계약](<01_아두이노 코어 설계/16_M29_ATT_GATT_L2CAP_착수_계약.md>) · [고정 readiness 원장](../variants/nu54dk/m29-ble-readiness.json) |
| M30-W01~W08 완료와 M30-POWER-01 원본 근거 | [Security·Profile·DFU 계약](<01_아두이노 코어 설계/17_M30_BLE_Security_Profile_DFU_착수_계약.md>) · [고정 readiness 원장](../variants/nu54dk/m30-ble-readiness.json) |
| M32 완료 | [M32 완료 TODO](TODO_M32.md) · [287번](<04_검증 기록/287_M32_W12_정합성_감사와_후속_인계.md>) |
| M33 W01-W05 완료 | [M33 TODO](TODO_M33.md)와 연결된 296·298-301번 기록 |
| M32 통합·이력 보관 | [295번](<04_검증 기록/295_M32_문서_전수_정비와_main_Squash_통합.md>) · [이력 보관](M33_HANDOFF.md#m32-원본-이력-보관) |
| 전체 문서 감사 | [문서 안내](README.md) · [감사 원장](document-review.json) |

공개 tag·Release·asset, 최초 FAIL/HOLD/NOT_RUN 원본은 보존한다. 2026-10-11 문서 정리·push와
이후 사용자가 승인한 실패별 수정·로컬 실기는 구분한다. main 통합·추가 squash·공개 게시 권한은
추정하지 않으며 현행 실행 순서는 [RC1 실기 절차](<02_빌드 설계/15_Host_RC1_실기_도구와_증거_절차.md>)와 [M33 TODO](TODO_M33.md)를 따른다.

HOST-W04 완료 source·설치3OS 원문과 HOST-W05 착수 범위는 [313번](<04_검증 기록/313_HOST_W04_설치_마감과_HOST_W05_경로_cache_lock_착수.md>)을 따른다.

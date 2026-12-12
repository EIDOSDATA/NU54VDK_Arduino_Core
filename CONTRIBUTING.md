# 개발에 기여하기

## 소스와 환경 준비

| 목적 | 브랜치 또는 태그 |
| --- | --- |
| 지원 버전 설치 | `main`의 Boards Manager 인덱스는 공개된 지원 버전을 제공합니다. [설치와 첫 업로드](README.md#빠른-시작) |
| 배포 소스 재현 | `v0.9.0` 태그의 `47a0b54e`입니다. [고정 소스와 재생성 명령](00_Docs/05_릴리스/v0.9.0/README.md#같은-자산-재생성) |
| 정식판 유지보수 | `main`에서 최신 안내와 공개 인덱스를 확인합니다. `Release-0.9.0`은 공개 후 정리한 기준 브랜치입니다. |
| Matter 개발 | 최신 `Dev-0.10.0`에서 시작합니다. [0.10.0 실행 계획](00_Docs/TODO_v0.10.0.md) · [사전 조사](<00_Docs/00_사전 리서치/06_Matter_지원_사전조사.md>) |
| 후속 기능 제안 | [버전별 개발 방향](00_Docs/ROADMAP_TO_1.0.md)을 확인하고 기존 호출과의 호환성, RAM·플래시 변화, 시험 장비와 보류 조건을 적습니다. |
| 그 밖의 변경 준비 | 최신 `main`에서 작업 브랜치를 만듭니다. [개발 인계](00_Docs/HANDOFF.md#다음-개발-작업) · [0.9.0 검증 및 배포 기록](00_Docs/TODO_v0.9.0.md) |
| 지원 종료 버전 재현 | 해당 태그와 고정 검증 기록을 사용합니다. [버전별 보관 자료](00_Docs/05_릴리스/README.md) |

다음 명령으로 `main`과 해당 보드 서브모듈을 받습니다. Matter 개발을 이어갈 때는 첫 줄의 `--branch main`을 `--branch Dev-0.10.0`으로 바꿉니다.

```powershell
git clone --branch main --recurse-submodules https://github.com/EIDOSDATA/NU54VDK_Arduino_Core.git
Set-Location NU54VDK_Arduino_Core
git status --short --branch
git submodule status --recursive
```

| 작업 | SDK와 보드 |
| --- | --- |
| 0.9.0 유지보수 및 Dev-0.10.0 개발 | NCS 3.4.2와 OS별 툴체인. [SDK 리비전](tools/ci/ncs-3.4.2.lock.json) · [호스트별 설치 입력](tools/nu54-prerequisites/platform-pins-3.4.2.json) |
| 지원 종료 v0.7.0 재현 | NCS 3.4.2 및 OS별 대응 툴체인. 빌더가 실제 SDK와 보드 리비전을 확인합니다. [3.4.2 lock](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/tools/ci/ncs-3.4.2.lock.json), [설치기 입력](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/tools/nu54-prerequisites/platform-pins-3.4.2.json) |
| 지원 종료 v0.6.0 재현 | NCS 3.4.0과 당시 툴체인. [3.4.0 lock](tools/ci/ncs-3.4.0.lock.json), [공개 설치 안내](<00_Docs/05_릴리스/v0.6.0/README.md>) |

개발 브랜치의 새 빌드와 패키지는 코어 버전과 관계없이 NCS 3.4.2만 허용합니다. `python tools/ci/verify_ci_lock.py --workspace <NCS_3.4.2_경로>`로 SDK와 보드 커밋, 패키지 고정값을 대조합니다. 구버전 재현은 해당 태그의 도구를 사용합니다.

보드 정의는 `board_package/NU54DK_Zephyr_DTS` 서브모듈을 사용합니다. 설치한 패키지와 실물 장치의 검증 범위는 버전별 지원표를 확인하세요. [v0.9.0 기능과 검증](00_Docs/05_릴리스/v0.9.0/SUPPORT_MATRIX.md) · [구버전 재현용 0.7.0 실기](00_Docs/05_릴리스/v0.7.0/SUPPORT_MATRIX.md)

실기 writer와 무거운 로컬 빌드는 하나씩 실행하고 병렬 검토는 읽기 전용으로 진행합니다. 변경할 때는 담당 계약, 예제와 관련 검사를 함께 확인합니다.

## 변경에 맞는 검사

아래 `python`은 개발환경에 준비한 Python을 뜻합니다. 다른 Python에 시험 의존성이 없다면
고정 toolchain의 Python 절대 경로를 사용합니다.
단, M33 HIL driver는 필요한 의존성이 설치된 현재 Python(`py -3`)을 사용합니다. Bundled Python을
driver로 직접 사용했을 때 `ctypes` 문제가 관측됐으며 내부 west만 고정 NCS/toolchain 환경을 사용합니다.

```powershell
python -B tools/ci/run_m12_gate.py docs
python -B tools/examples/sync_example_guidance.py --check
python tools/peripheral/verify_generated.py
python tools/coverage/m17_coverage.py render --check
git diff --check
```

| 변경 | 추가 검사 |
| --- | --- |
| 문서·링크 | 영향받은 계약/예제와 내용 대조, [감사 원장](00_Docs/document-review.json)의 `follow_up_reviews`에 변경 문서의 UTF-8·LF 해시와 실행한 검사 기록 |
| builder·공개 API·자원 | 관련 Host suite, 영향받은 profile/예제 target build |
| Bluetooth 원장·예제 | 해당 M31/M32 contract `--check`, 관련 Host·공개 예제 검사 |
| package·release | version별 계약·재현성·격리 설치·수명주기 검사 |
| hardware 동작 | 지정 fixture의 안전 확인과 필요한 범위의 HIL |

전체 Host 회귀가 필요한 경우 `python tools/ci/run_m12_gate.py host`를 사용합니다. GitHub Actions의
실행 범위는 [CI 안내](<00_Docs/02_빌드 설계/08_M12_CI_CD와_재현_빌드.md>)를 따릅니다.
Host·compile·실물 검증 결과를 각각 기록하고 실행하지 않은 항목은 `NOT RUN`으로 남깁니다.

## 코드와 문서 작성

- C/C++은 한국어 Doxygen, BSD/Allman, 4칸 들여쓰기를 사용합니다. 한 줄 제어문도 중괄호를 둡니다.
- 공개 Arduino 예제는 `.ino`에서 `NUCODE_*` API 사용 흐름을 보여 줍니다. backend와 시험 전용
  protocol 경계는 [저장소 작업 안내](AGENTS.md)의 공개 예제 규칙을 따릅니다.
- 현행 상태는 해당 현행 TODO/HANDOFF, 사용자 지원은 version별 릴리스 문서, 실행 당시 결과는 번호별 검증
  기록이 소유합니다. 같은 수치를 여러 진입점에 복사하기보다 원본에 링크합니다.
- 완료 TODO는 명시적인 정정·재개 지시가 없으면 내용·체크박스·진행률을 동결합니다. 다른 마일스톤의
  진행률·Host 일정·새 채팅 상태를 동기화하지 않습니다. 전체 문서 점검도 완료 TODO를 다시 쓰는 지시가 아닙니다.
- 완료 문서의 링크·hash·생성 계약 검사는 유지하되 기본 필독·갱신 대상과 구분합니다. 과거 증거를
  확인했다는 이유로 문서를 고치거나 완료 시험을 다시 예약하지 않습니다.
- 생성 문서는 원본 JSON·생성기를 수정하고 재생성합니다. 경로를 바꾸면 들어오는 링크도 고칩니다.
- 과거 실패·판정과 공개 자산을 보존하고 후속 교정은 새 기록에 남깁니다.

## 이력 정리 뒤 기존 checkout

M32·M33 이전 체크아웃을 복구할 때는 당시 소스와 보관한 Git bundle의 SHA를 먼저 대조합니다. [이력 보관과 복구 방법](00_Docs/M33_HANDOFF.md#m33-원본-이력-보관--2026-10-07-squash)

공개판을 확인하려는 경우에만 다음 절차를 사용합니다. 기존 `main` checkout은 작업 트리가 깨끗한 상태에서 다음 명령으로 갱신할 수 있습니다.

```powershell
git fetch origin
git switch main
git pull --ff-only origin main
git submodule update --init --recursive
```

로컬 `main`이 원격과 갈라졌거나 이전 이력 정리 전 checkout이라면 강제 reset하지 않습니다.
개인 변경을 먼저 commit 또는 별도 복사로 보관한 뒤, 사용하지 않는 새 branch 이름으로
최신 원격을 확인합니다.

```powershell
git fetch origin
git switch --create main-after-squash --track origin/main
git submodule update --init --recursive
```

기존 M32·M33 개발 브랜치의 중간 이력은 당시 검증 기록의 원본 SHA로 재현합니다. [M32 통합 기록](<00_Docs/04_검증 기록/295_M32_문서_전수_정비와_main_Squash_통합.md>)

## 이전 이력·공개 근거

v0.7.0 개발 완료 뒤 `main`에 병합한 배포 기록은 커밋 `31b0c6c1`에서 재현할 수 있습니다. [0.7.0 통합 커밋](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/31b0c6c177e2ee4782019958af4fa90b4d326190)

버전별 태그와 공개 설치 근거는 릴리스 목차에서, 검증 당시의 결과는 검증 기록 목차에서 찾을 수 있습니다. [릴리스 목차](00_Docs/05_릴리스/README.md), [검증 기록 목차](<00_Docs/04_검증 기록/README.md>), [문서 감사 원장](00_Docs/document-review.json)

# Nordic prerequisite 설치 계약

## 정식 0.9.0

Boards Manager 설치본은 [NCS 3.4.2 설치 입력](platform-pins-3.4.2.json)을 사용합니다. 설치 폴더의 `release-manifest.json`에서 `ncs_version`과 `toolchain_bundle_ids`를 확인하세요. Windows x64는 `5f5ef0cea0`, Linux x64는 `197d1ad490`, macOS arm64는 `fa36dcc52a`입니다. 개발 브랜치의 모든 프로필과 새 패키지도 같은 SDK를 사용합니다.

이전 v0.7.0 재현은 [NCS 3.4.2 설치 안내](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/f61d6a718a64b0635ec3d8aa8436d91280408f10/00_Docs/05_릴리스/v0.7.0/MIGRATION.md)를 따릅니다. macOS의 SDK는 `/opt/nordic/ncs/v3.4.2`, arm64 툴체인은 `/opt/nordic/ncs/toolchains/fa36dcc52a`에 설치됩니다. 다른 OS의 번들 ID와 설치 경로는 고정 환경 표를 확인하세요. [고정 설치 안내](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/5be29b8ad8d5d42e1f56321786c10fc4ff478557/00_Docs/02_빌드%20설계/12_Host별_고정_Nordic_환경_설치.md), [설치 입력](platform-pins-3.4.2.json)

새 공통 설치기는 SDK archive를 안전하게 추출하고 원형 VERSION을 바꾸지 않은 채 명시 version으로 등록한다.
읽기 전용 `host-doctor.py`는 시스템 의존 패키지와 비식별 serial·선택적 CMSIS-DAP 열거 결과를 기록한다.
처음 실패·원인·교정 검증은 [312번](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/f61d6a718a64b0635ec3d8aa8436d91280408f10/00_Docs/04_검증%20기록/312_HOST_W04_최초_CI_실패와_교정_검증.md)을 따른다.

새 Windows PC에서 Git, Python, MinGW-w64, Arduino CLI와 실물 보드까지 준비하는 전체 절차는
[Windows 개발환경 설정](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/f61d6a718a64b0635ec3d8aa8436d91280408f10/00_Docs/02_빌드%20설계/09_Windows_개발환경_설정.md)을 따른다.
이 문서는 그중 Nordic prerequisite 설치기의 exact-pin 계약만 설명한다.

## Windows 공개 v0.6.0 설치본

Boards Manager가 설치한 `post_install.bat`은 동봉된 `nu54-python`으로 `nordic.py install`을 실행합니다. 기본 SDK 경로는 `%USERPROFILE%\ncs`입니다. 설치기가 SDK와 도구 검증을 끝내면 현재 계정의 `%LOCALAPPDATA%\NUCODE\NU54DK_Arduino_Core\prerequisites\ready.json`에 결과를 기록합니다. 파일이 없을 때 실행할 PowerShell 명령은 [Windows SDK 설치 복구](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/main/00_Docs/05_릴리스/v0.6.0/TROUBLESHOOTING.md#windows-sdk-설치-복구)에 있습니다.

## 정식 v0.7.0 및 공개 RC1 설치본

Boards Manager에서 `0.7.0` 또는 `0.7.0-rc.1`을 설치하면 설치기가 NCS 3.4.2와 OS별 툴체인을 확인하고 `prerequisites/v3.4.2/ready.json`을 만든다. Windows 11에서는 고정 SDK 아카이브를 다시 풀고 설치기를 재실행해 완료했다. [3.4.2 설치 입력](platform-pins-3.4.2.json), [전체 SDK lock](../ci/ncs-3.4.2.lock.json), [Windows 실기 기록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/f61d6a718a64b0635ec3d8aa8436d91280408f10/00_Docs/04_검증%20기록/evidence/sdk-w05-windows-public-rc1-runtime.json), [Linux 설치 확인](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/f61d6a718a64b0635ec3d8aa8436d91280408f10/00_Docs/02_빌드%20설계/16_SDK-W05_Linux_실기_검증.md)

## 소스 checkout의 Windows PowerShell 설치기 (3.4.2)

저장소 루트의 `post_install.bat`은 `install-nordic.ps1`을 호출합니다. 다음 경로는 새 소스 설치 기준입니다. 기존 `NU54DK_Arduino_Core` 폴더만 있으면 설치기와 빌더가 해당 폴더를 재사용합니다.

- `%USERPROFILE%\ncs\v3.4.2`
- `%USERPROFILE%\ncs\toolchains\5f5ef0cea0`
- `%LOCALAPPDATA%\NUCODE\NU54VDK_Arduino_Core\tools\nrfutil.exe`
- `%LOCALAPPDATA%\NUCODE\NU54VDK_Arduino_Core\nrfutil` command 상태
- `%LOCALAPPDATA%\NUCODE\NU54VDK_Arduino_Core\prerequisites\v3.4.2\powershell\ready.json`
- `%LOCALAPPDATA%\NUCODE\NU54VDK_Arduino_Core\logs`

설치 도중 종료되면 `incomplete.json`과 단계별 log를 남긴다. 같은 설치기를 다시
실행하면 Nordic `sdk-manager`의 멱등 명령으로 설치를 재개한다. `pins.json`과 완료
marker, NCS/Zephyr revision 또는 Toolchain bundle이 다르면 Build Adapter는 package
build를 시작하지 않는다.

공식 nRF Util 실행 파일은 버전과 빌드 식별자가 포함된 URL로 고정한다.
후속 Host 구현에서는 `platform-pins-3.4.2.json`의 공식 core8.2.1 archive도 SHA-256 검증 후
bootstrap 입력으로 지정한다. launcher와 core의 별도 고정을 Windows 설치 경로에도 적용한다.
현재 executable `1.4.1-f15ff58`의 byte와 SHA-256은 기존 pin을 유지하며,
별도로 version을 판정하는 core `8.2.1`과 sdk-manager `1.16.1`도 유지한다.
[Nordic의 특정 버전 설치 안내](https://docs.nordicsemi.com/r/bundle/nrfutil/page/guides/installing.html/installing-a-specific-version-of-nrf-util)에 따라
최신 파일을 가리키는 unversioned URL을 설치 입력으로 사용하지 않는다.
내려받은 byte가 `pins.json`의 SHA-256과 다르면 자동으로 신뢰하지 않고 중단한다.
실제 도구 version이나 byte를 바꾸는 경우에는 별도 검토·검증과 명시적인 pin·package version 갱신이 필요하다.

Native 0.6.0 시험 package의 초기 Python·notice와 실제 Boards Manager CI는
[native package 설계](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/f61d6a718a64b0635ec3d8aa8436d91280408f10/00_Docs/02_빌드%20설계/14_native_Boards_Manager_package와_CI.md)를 따른다.
시스템 Python/Git fallback을 허용하지 않으며 공개 allowlist는 변경하지 않는다.

## Windows PowerShell 설치기의 출력과 실패 판정

- 기존 `ready.json` 재사용 검증이 실패하면 **복구 안내는 stdout**에 표시하고 고정 환경의
  설치·복구를 계속한다. 이 사전 검증의 stderr는 console로 흘리지 않으며, 단계(phase),
  종료 code와 검증기 출력 원문은 설치 log에 남긴다. 복구 안내 자체는 최종 설치 실패가 아니다.
- 설치 byte·revision의 최종 검증이나 완료 marker 재검증이 실패하면 **stderr와 실패 종료
  code 1**을 유지하고 `incomplete.json`에 실패 단계와 log 위치를 남긴다. 오류를 숨기거나
  검증하지 않은 환경을 `ready`로 승인하지 않는다.
- 아래 수동 `verify-nordic.ps1` 검증은 실패 시 기존대로 stderr와 실패 종료 code를 반환한다.

이 출력 구분은 `v0.4.1`에서 처음 반영했으며 v0.5.0에도 적용했다. 현재 설치 절차는 [릴리스 안내](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/5be29b8ad8d5d42e1f56321786c10fc4ff478557/00_Docs/05_릴리스/README.md)에서 확인한다. 지원 종료된 이전 package와
사용자 설치본을 교체하지 않으며, 이전 설치에 변경이 자동 적용됐다고 보지 않는다.

## Windows 소스 설치 수동 검증

수동 검증은 다음처럼 실행한다.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\tools\nu54-prerequisites\verify-nordic.ps1 `
  -PlatformRoot . `
  -Json
```

`host-check.py`는 installed build manifest와 SHA identity에 결합한 Serial·ELF debug·Blink GPIO·NUS pair 검증 진입점입니다. 장치 조작 없는 `inventory`와 실기를 구분하며 [RC1 절차](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/f61d6a718a64b0635ec3d8aa8436d91280408f10/00_Docs/02_빌드%20설계/15_Host_RC1_실기_도구와_증거_절차.md)를 따릅니다.

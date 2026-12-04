# v0.7.0 변경 사항

- 고정 Nordic SDK를 NCS 3.4.0에서 **3.4.2**로 전환했습니다. Zephyr **4.4.2**, Zephyr SDK **1.0.1** 및 Windows·Linux·macOS별 툴체인과 보드 리비전을 같은 계약으로 확인합니다. [SDK lock](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/tools/ci/ncs-3.4.2.lock.json)
- 패키지, 보드와 IDE 예제 그룹에 **NU54VDK**를 표시합니다. Nordic nRF54L15 DK는 같은 FQBN에서 온보드 J-Link를 선택할 수 있습니다. 지원 API와 기존 예제의 Feature set 계약을 유지합니다. [전환 안내](MIGRATION.md)
- SDK 회귀에서 Arduino 예제 204개와 추가 빌드 8개, Zephyr 빌드 210개, Nordic DK 실기 23개를 통과했습니다. 공개 RC1은 실제 Windows, Ubuntu와 macOS에서 설치·IDE·J-Link·UART·GDB를 확인했습니다. [검증 근거](TESTING.md)
- 정식 패키지의 버전과 `NU54DK.coreVersion()`에 사용하는 소스 버전 문자열은 `0.7.0`입니다. 정확한 패키지 소스는 설치본의 `release-manifest.json`에서 `core_revision`으로 확인합니다. [공개 버전과 자산 해시](RELEASE_CHECKLIST.md)

추가 Host·외장 장치·제품 상호운용의 검증 범위와 복구 절차는 지원표와 알려진 문제를 따릅니다. [지원표](SUPPORT_MATRIX.md), [알려진 문제](KNOWN_ISSUES.md)

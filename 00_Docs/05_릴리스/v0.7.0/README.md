# NU54VDK Arduino Core v0.7.0

0.7.0은 지원이 종료됐습니다. 아래는 공개 당시의 기록입니다. [현재 지원 버전과 설치 상태](../README.md)

2026년 12월 5일 공개한 정식 버전입니다. NCS 3.4.2와 Zephyr 4.4.2로 NU54VDK 및 Nordic nRF54L15 DK의 CPUAPP용 스케치를 빌드합니다. [GitHub Release](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.7.0)

| 사용 단계 | 안내 |
| --- | --- |
| 처음 설치하고 LED 켜기 | [인덱스 주소, 보드 선택, Blink와 SerialEcho](../../../README.md#빠른-시작) |
| v0.6.0 또는 RC1 환경 갱신 | [버전 전환과 SDK 설치 경로](MIGRATION.md) |
| 내 보드와 OS 확인 | [보드별 프로브, 실물 검증 범위](SUPPORT_MATRIX.md) |
| J-Link 또는 SerialEcho 문제 해결 | [알려진 문제와 재시험 방법](KNOWN_ISSUES.md) |
| 소스와 자산 확인 | [변경 사항](RELEASE_NOTES.md) · [검증 근거](TESTING.md) · [공개 해시 및 설치 기록](RELEASE_CHECKLIST.md) |

CLI의 기본 보드 식별자는 `nucode:zephyr:nu54dk`입니다. Nordic DK의 표준 주변장치와 온보드 J-Link 조합은 `nucode:zephyr:nu54dk:feature_set=standard,upload_probe=dk_jlink`입니다. [업로드와 수동 디버그](<../../02_빌드 설계/05_업로드와_디버그.md>)

# NU54VDK Arduino Core v0.7.0

0.7.0의 지원은 종료됐습니다. 이 문서는 2026년 12월 5일 공개한 0.7.0의 당시 사용법과 실기 기록을 보존합니다. 기존 설치에서 0.8.1로 갱신한 결과는 [0.8.1 안내](../v0.8.1/README.md#sdk와-검증-범위)에서 확인하세요.

0.7.0은 NCS 3.4.2와 Zephyr 4.4.2를 사용했습니다. [GitHub Release](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.7.0)

| 사용 단계 | 안내 |
| --- | --- |
| 당시 설치본 재현 | [0.7.0 게시 당시 고정한 인덱스](https://raw.githubusercontent.com/EIDOSDATA/NU54VDK_Arduino_Core/6f49c0ff302631635b57b0df318a317cb4bc2b67/package_nucode_nu54dk_index.json) · [정식판 설치 검증](TESTING.md) |
| v0.6.0 또는 RC1 환경 갱신 | [버전 전환과 SDK 설치 경로](MIGRATION.md) |
| 내 보드와 OS 확인 | [보드별 프로브, 실물 검증 범위](SUPPORT_MATRIX.md) |
| J-Link 또는 SerialEcho 문제 해결 | [알려진 문제와 재시험 방법](KNOWN_ISSUES.md) |
| 소스와 자산 확인 | [변경 사항](RELEASE_NOTES.md) · [검증 근거](TESTING.md) · [공개 해시 및 설치 기록](RELEASE_CHECKLIST.md) |

CLI의 기본 보드 식별자는 `nucode:zephyr:nu54dk`입니다. Nordic DK의 표준 주변장치와 온보드 J-Link 조합은 `nucode:zephyr:nu54dk:feature_set=standard,upload_probe=dk_jlink`입니다. [업로드와 수동 디버그](<../../02_빌드 설계/05_업로드와_디버그.md>)

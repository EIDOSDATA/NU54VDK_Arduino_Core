# v0.7.0 정식 배포 기록

2026년 12월 5일 재배포 검토와 공개 승인을 받아 게시했습니다. [GitHub Release](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.7.0)

| 단계 | 결과 |
| --- | --- |
| SDK 전환 및 실물 호스트 | SDK-W04 23/23, 공개 RC1 실물 호스트 3/3. [지원표](SUPPORT_MATRIX.md) |
| 정식 후보 소스와 배포 자산 | 소스 `4c2400979576fc0d864fef2aabf47bb389c68e2a`. ZIP, 부속 파일, 초기 Python 참조와 게시한 stable 인덱스을 해시로 고정했습니다. [정식 후보 검증 원장](<../../04_검증 기록/evidence/sdk-w06-v0.7.0-release-candidate.json>) |
| 정식 후보 설치와 빌드 | 세 OS에서 설치·Blink 빌드 3/3, OS별 예제 발견 204개. ZIP·인덱스·Blink ARM 이미지 해시가 일치합니다. [정식 후보 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/47363042339) |
| 공개 승인 | 프로젝트 소유자가 재배포 검토를 확인하고 해당 소스 및 자산의 정식 공개를 승인했습니다. [승인 대상 자산](publication-plan.json) |
| 공개 게시 및 검증 | 태그와 Core 자산 6개를 게시하고 초기 Python 3개를 포함한 공개 다운로드 9/9를 대조했습니다. 이어 stable 인덱스를 게시하고 macOS의 Boards Manager 설치를 확인했습니다. [인덱스 커밋](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/6f49c0ff302631635b57b0df318a317cb4bc2b67), [공개 원장](<../../04_검증 기록/evidence/sdk-w06-v0.7.0-publication.json>) |

| 승인 대상 | 식별값 |
| --- | --- |
| Core ZIP | `nucode-nu54dk-zephyr-0.7.0.zip`, 13,062,054바이트, SHA-256 `d48846ff9540fac0438306594b0e4eae24b32fff04eb6251cf821ce232305cb7` |
| 게시한 stable 인덱스 | SHA-256 `bd68de1ac3fd4f47641fb2691061c27c2d5aa5166ba14557d0eabf1d362d1e2b` |
| 승인받은 계획 원본 | SHA-256 `69a02b17856c81831fdb551c1043aca1e4a3c9492c6880a318a055cc899dad95` |

초기 Python은 이미 공개한 동일 해시의 세 OS 자산을 참조합니다. 패키지의 SPDX, 라이선스 목록과 원문 고지를 대조했으며, 라이선스 목록의 재배포 검토 상태는 `required-before-final-public-release`입니다. 이 표기는 후보 생성 당시 값이며, 소유자의 최종 확인은 위 공개 승인 행에 기록했습니다. [기존 초기 Python 자산](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/tools-nu54-python-3.12.16-20261026.nu54.1)

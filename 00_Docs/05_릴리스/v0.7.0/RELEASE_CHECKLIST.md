# v0.7.0 배포 체크리스트

| 단계 | 결과 |
| --- | --- |
| SDK 전환 및 실물 호스트 | SDK-W04 23/23, 공개 RC1 실물 호스트 3/3. [지원표](SUPPORT_MATRIX.md) |
| 정식 후보 소스와 배포 자산 | 소스 `4c2400979576fc0d864fef2aabf47bb389c68e2a`. ZIP, 부속 파일, 초기 Python 참조와 stable 인덱스 초안을 해시로 고정합니다. [정식 후보 검증 원장](<../../04_검증 기록/evidence/sdk-w06-v0.7.0-release-candidate.json>) |
| 정식 후보 설치와 빌드 | 세 OS에서 설치·Blink 빌드 3/3, OS별 예제 발견 204개. ZIP·인덱스·Blink ARM 이미지 해시가 일치합니다. [정식 후보 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/47363042339) |
| 공개 승인 | 후보의 exact 소스와 자산 목록을 보고한 뒤 별도 승인 대기 |
| 공개 게시 및 검증 | 승인 후 정식 태그, GitHub Release와 Core 자산을 게시하고 공개 다운로드 해시를 대조합니다. 그런 다음 stable 인덱스를 갱신하고 공개 인덱스로 설치를 확인합니다. |

| 승인 대상 | 식별값 |
| --- | --- |
| Core ZIP | `nucode-nu54dk-zephyr-0.7.0.zip`, 13,062,054바이트, SHA-256 `d48846ff9540fac0438306594b0e4eae24b32fff04eb6251cf821ce232305cb7` |
| stable 인덱스 초안 | SHA-256 `bd68de1ac3fd4f47641fb2691061c27c2d5aa5166ba14557d0eabf1d362d1e2b` |
| 자산별 공개 계획 초안 | SHA-256 `69a02b17856c81831fdb551c1043aca1e4a3c9492c6880a318a055cc899dad95` |

초기 Python은 이미 공개한 동일 해시의 세 OS 자산을 참조합니다. 패키지의 SPDX, 라이선스 목록과 원문 고지를 대조했으며, 라이선스 목록의 재배포 검토 상태는 `required-before-final-public-release`입니다. 정식 게시 전에 배포 승인과 함께 확인합니다. [기존 초기 Python 자산](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/tools-nu54-python-3.12.16-20261026.nu54.1)

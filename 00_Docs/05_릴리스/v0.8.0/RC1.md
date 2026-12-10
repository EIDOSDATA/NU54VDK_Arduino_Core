# v0.8.0 RC1 후보 검증

비공개 검증용 후보는 `0.8.0-rc.1`이다. 소스 `6b86f242e8bf54d7641d8fdaee75775c1732502f`, 보드 서브모듈 `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`, NCS v3.4.2와 플랫폼별 고정 툴체인으로 재현했다. 이 원장을 기준으로 정식 후보와 공개 승인 범위를 확정한다. [RC1 패키지·실기 원장](<../../04_검증 기록/evidence/m37-v0.8.0-rc1-package-and-runtime.json>)

| 자산 | 확인값 |
| --- | --- |
| Core ZIP | `nucode-nu54dk-zephyr-0.8.0-rc.1.zip`, 13,231,042바이트 |
| Core ZIP SHA-256 | `1ee57f929bffeeb933781637d7f2164978e0c992fc69a8b7f8013e4e875d58e7` |
| 후보 인덱스 SHA-256 | `4d00eae29e3988448e1ff4c552677f657cbac0d658eb97f493d30524f60840c8` |
| 부속 자산 | release manifest, 체크섬, SPDX SBOM, 라이선스 목록, 원문 고지 |

Core ZIP과 부속 자산, 세 초기 Python 도구 아카이브를 각각 두 번 독립 생성해 해시를 대조했다. 설치는 동일한 자산을 제공하는 로컬 HTTP 인덱스로 검증했다. 기존 업데이트 기준선은 정식 v0.7.0 ZIP과 소스다. [공개 v0.7.0](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.7.0)

## 설치와 빌드

| 호스트 | GitHub Actions | 실물 |
| --- | --- | --- |
| macOS arm64 | 신규 설치·갱신, Blink·SerialEcho·TF-M BLE 빌드 통과 | 실물 Mac의 신규 설치·갱신·IDE 및 Nordic DK |
| Windows x64 | 신규 설치·갱신, Blink·SerialEcho·TF-M BLE 빌드 통과 | 별도 실물 시험 대기 |
| Ubuntu x64 | 신규 설치·갱신, Blink·SerialEcho·TF-M BLE 빌드 통과 | 별도 실물 시험 대기 |

실물 macOS의 두 Arduino 데이터 디렉터리는 각각 빈 상태에서 시작했다. 설치되어 있던 고정 SDK와 툴체인은 검증 후 재사용했다. 갱신에서는 v0.7.0 설치 바이트, 사용자의 스케치북 유지, RC1 설치 바이트를 확인했다. IDE 2.3.11에서 RC1과 공통 보드의 Standard 기본값·TF-M 항목·CMSIS-DAP 및 Nordic DK J-Link 선택을 확인했다. CLI가 발견한 공개 예제는 205개다. [후보 설치 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/48618985247)

## Nordic DK 실기

같은 RC1 설치본에서 온보드 J-Link로 Blink와 SerialEcho를 올렸다. Blink는 P2.09 GPIO 출력 전환을 SWD로 계측했고, UART는 닫았다 다시 연 시험을 포함해 6/6이 일치했다. SettingsStorage의 독립 시험 키는 기록·리셋 후 읽기·삭제 후 미검출을 통과했다. VolatileHmac은 PSA 난수·임시 HMAC 키 사용·삭제까지 통과했다.

RC1의 `tfm_dfu_ble`에서 승인된 시험 키 B와 카운터 2를 사용했다. 기존 BLE L4 본딩으로 서명 시험판을 전송해 시험 부팅과 미확정 롤백을 확인했다. 기본 슬롯 일부를 비운 상태에서 MCUboot가 부팅을 거부한 뒤 승인 이미지로 유선 복구했고, EEPROM과 기존 본딩을 다시 확인했다. DK는 RC1의 B·카운터 2 확정판을 실행 중이다. [출시 서명과 유선 복구](SIGNING_RECOVERY.md)

## 후보 수정과 판정

검증 도구의 이전 예제 수 204개를 RC1의 205개로 갱신했다. 첫 RC1 설치본의 TF-M 빌드는 초기 Python의 서명 라이브러리 누락으로 실패했다. TF-M 빌드와 업로드 검증을 고정 SDK Python으로 실행하도록 수정했다. 위 결과는 수정 후 재생성한 동일 SHA-256의 후보로 확인했다. 실기 중 여러 프로파일을 연달아 빌드하면서 첫 TF-M 빌드 캐시가 정리됐다. 같은 설치본에서 서명 이미지를 다시 빌드한 직후 업로드해 검증했다.

같은 소스의 정식 배포 파일과 별도 설치 시험은 정식 후보 문서에서 확인할 수 있다. [정식 패키지 검증](RELEASE_CANDIDATE.md) · [공개 지원표](SUPPORT_MATRIX.md)

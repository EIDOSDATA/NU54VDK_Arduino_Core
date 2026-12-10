# v0.8.0 RC1 후보 검증

비공개 검증용 후보는 `0.8.0-rc.1`이다. 소스 `6b86f242e8bf54d7641d8fdaee75775c1732502f`, 보드 서브모듈 `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`, NCS v3.4.2와 플랫폼별 고정 툴체인으로 재현했다. 아래 표와 장치 실기는 이 소스로 다시 생성한 RC1의 결과다. [RC1 패키지·실기 원장](<../../04_검증 기록/evidence/m37-v0.8.0-rc1-package-and-runtime.json>)

| 자산 | 확인값 |
| --- | --- |
| Core ZIP | `nucode-nu54dk-zephyr-0.8.0-rc.1.zip`, 13,231,042바이트 |
| Core ZIP SHA-256 | `1ee57f929bffeeb933781637d7f2164978e0c992fc69a8b7f8013e4e875d58e7` |
| 후보 인덱스 SHA-256 | `4d00eae29e3988448e1ff4c552677f657cbac0d658eb97f493d30524f60840c8` |
| 부속 자산 | release manifest, 체크섬, SPDX SBOM, 라이선스 목록, 원문 고지 |

Core ZIP과 부속 자산, 세 초기 Python 도구 아카이브를 각각 두 번 독립 생성해 해시를 대조했다. 설치는 동일한 자산을 제공하는 로컬 HTTP 인덱스로 검증했다. 기존 업데이트 기준선은 정식 v0.7.0 ZIP과 소스다. [공개 v0.7.0](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.7.0)

## 설치와 빌드

Windows Server 2025 x64, Ubuntu 24.04 x64, macOS 26 arm64 러너에서 신규 설치와 공개 v0.7.0 갱신이 모두 통과했다. 각 경로에서 예제 205개를 열거하고 Standard의 Blink·SerialEcho, `tfm_dfu_ble`의 Blink를 빌드했다. Windows·Linux의 실물 USB 시험은 `NOT_RUN`이다. [RC1 설치 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/48618985247)

실물 Mac에서는 빈 Arduino 데이터 디렉터리 두 곳에서 CLI 1.5.1로 신규 설치와 갱신을 각각 시험했다. 기존 SDK와 툴체인을 검증해 재사용했고, 갱신 후 RC1 설치 파일과 사용자 스케치북 보존을 확인했다. Arduino IDE 2.3.11(내장 CLI 1.6.0)에서 CLI로 설치한 RC1을 열어 Boards Manager의 설치 버전, Standard 기본값과 TF-M 네 항목, CMSIS-DAP·Nordic DK J-Link 선택, Blink·SerialEcho 예제 메뉴를 확인했다.

## Nordic DK 실기

같은 RC1 설치본에서 온보드 J-Link로 Blink와 SerialEcho를 올렸다. SWD로 측정한 LED0 핀 P2.09의 전환 간격 중앙값은 249.5 ms였다. SerialEcho는 포트를 닫고 다시 연 경우까지 여섯 입력 모두에서 응답 줄 전체가 일치했다. SettingsStorage의 독립 시험 키는 기록·리셋 후 읽기·삭제 후 미검출을 통과했다. VolatileHmac은 PSA 난수·임시 HMAC 키 사용·삭제까지 통과했다.

RC1의 `tfm_dfu_ble`에서 승인된 시험 키 B와 카운터 2를 사용했다. 기존 BLE L4 본딩으로 서명 시험판을 전송해 시험 부팅과 미확정 롤백을 확인했다. 기본 슬롯 일부를 비운 상태에서 MCUboot가 부팅을 거부한 뒤 승인 이미지로 유선 복구했고, EEPROM과 기존 본딩을 다시 확인했다. 시험 종료 시 DK에는 키 B·카운터 2의 확정판이 남았다. [출시 서명과 유선 복구](SIGNING_RECOVERY.md)

## 후보 수정과 판정

검증 도구의 이전 예제 수 204개를 RC1의 205개로 갱신했다. 첫 RC1 설치본의 TF-M 빌드는 초기 Python의 서명 라이브러리 누락으로 실패했다. TF-M 빌드와 업로드 검증을 고정 SDK Python으로 실행하도록 수정했다. 수정 소스 `6b86f242`로 후보를 다시 만들고 위 표의 ZIP으로 설치·실기를 재검증했다. 실기 중 여러 프로파일을 연달아 빌드하면서 첫 TF-M 빌드 캐시가 정리됐다. 같은 설치본에서 서명 이미지를 다시 빌드한 직후 업로드해 검증했다.

같은 소스의 정식 배포 파일과 별도 설치 시험은 정식 후보 문서에서 확인할 수 있다. [정식 패키지 검증](RELEASE_CANDIDATE.md) · [공개 지원표](SUPPORT_MATRIX.md)

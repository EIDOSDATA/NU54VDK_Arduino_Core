# TF-M 출시 서명과 유선 복구

이 절차는 NCS 3.4.2 기반 Nordic DK의 개발용 TF-M 업데이트 프로파일에 적용한다. `tfm_dfu_ble`, `tfm_dfu_uart`, `tfm_dfu_spi_nor`는 MCUboot 서명 구성과 Secure·Non-secure 결합 이미지 형식을 공유한다. 아래 키 교체와 유선 복구는 `tfm_dfu_ble`과 온보드 J-Link로 시험했다. [공개 지원표](SUPPORT_MATRIX.md)

Nordic DK에서 기존 시험 키 A(카운터 1)를 새 시험 키 B(카운터 2)로 교체하고 확정 부팅을 확인했다. 교체 후에는 이전 키 A, 미승인 키 C, 키 B로 서명했지만 카운터가 1인 이미지를 각각 거부했다. 키 B·카운터 2의 정상 이미지는 시험 부팅 및 미확정 롤백에 성공했다. 기본 슬롯 손상 뒤 같은 키·카운터의 이미지로 복구했고 EEPROM과 기존 BLE L4 본딩을 확인했다. [M37 서명·복구 실기 원장](<../../04_검증 기록/evidence/m37-nrf54l15dk-signing-rotation-recovery-runtime.json>)

## 출시 이미지에 기록할 값

| 항목 | 기록 기준 |
| --- | --- |
| 대상 | 보드와 Feature set, 소스 SHA, NCS·툴체인·보드 패키지 버전, 메모리 레이아웃 |
| 검증 키 | MCUboot에 내장된 ECDSA P-256 공개키의 SHA-256 지문, 지문을 계산한 인코딩과 승인 상태. 실기 원장의 지문은 `imgtool getpub`의 raw 출력 기준 |
| 이미지 | 설치 HEX, MCUboot HEX, 결합 서명 업데이트 BIN의 파일 SHA-256과 정확한 크기 |
| 보안 카운터 | 서명된 protected TLV `0x50`의 값과 해당 값을 승인한 출시 결정 |

1. 저장소 밖에 보관한 ECDSA P-256 개인 키 PEM의 경로를 `NUCODE_DFU_SIGNING_KEY`로 지정한다.
2. `NUCODE_DFU_SECURITY_COUNTER`에 승인된 카운터(십진수 0~4294967295)를 명시한다. 빌더의 기본값은 `1`이다.
3. 빌드 매니페스트의 `cache.input_manifest.configuration.profile.security_counter`와 서명 이미지의 protected TLV `0x50` 값을 대조한다. 승인된 공개키로 서명을 검증하고 펌웨어 이미지 해시와 복구 이미지 목록을 기록한다. [MCUboot imgtool 문서](https://docs.mcuboot.com/imgtool.html)

이 구성에서 MCUboot는 보조 슬롯의 보안 카운터를 현재 기본 슬롯의 값과 비교한다. 같은 카운터의 이미지도 서명이 유효하면 허용된다. 구버전 복귀를 막는 출시에는 더 큰 값을 배정하며 확정 전에 그 값 이상의 복구 이미지를 확보한다. SWD 복구 시에는 장치의 출시·서비스 원장에서 카운터 하한과 서명을 확인한다. [NCS 3.4.2의 MCUboot 비교 구현](https://github.com/nrfconnect/sdk-mcuboot/blob/5d8736c1fd98959f9a607f59fe1a2d82c7e37bde/boot/bootutil/src/loader.c#L2418-L2445)

## 키 교체와 복구 이미지 선택

현재 빌더는 선택한 서명 키의 공개키 하나를 MCUboot에 내장한다. A에서 B로 교체할 때는 B 검증 키를 내장한 MCUboot와 B로 서명한 확정 기본 슬롯을 같은 설치 HEX로 배치한다. 교체 전에 B의 공개키 지문과 설치 이미지 SHA-256을 승인 원장과 대조한다. 새 신뢰 구성을 부팅하고 활성 이미지·확정 표식을 확인한 뒤 B를 활성 키로 기록하고 A를 복구 후보에서 제외한다.

| 장치 상태 | 사용할 이미지 |
| --- | --- |
| MCUboot 정상, 보조 슬롯 전송 가능 | 검증 중인 장치의 보드·Feature set·레이아웃에 맞고 활성 키로 서명된 `update.bin`을 사용한다. 카운터는 활성 이미지 이상이어야 한다. 전송별 시험 부팅과 확정 절차를 따른다. |
| MCUboot 정상, 기본 슬롯 손상 | 같은 활성 키와 레이아웃의 승인된 결합 이미지에서 필요한 기본 슬롯 섹터만 복원한다. 장치의 이전 승인 카운터를 작업 원장과 대조한다. |
| MCUboot 손상 또는 키 교체 승인 | 승인된 키가 내장된 MCUboot와 같은 키로 서명된 확정 기본 슬롯을 한 설치 HEX에서 가져온다. 승인 원장의 카운터 하한을 적용하고 현재 저장소 레이아웃과 호환되는지 확인한다. |
| 활성 키의 개인 키 상실 | 활성 키로 이미 서명한 승인 복구 이미지가 있고 카운터가 하한 이상이면 사용할 수 있다. 그 조건을 충족하는 이미지가 없으면 유선 키 교체 승인을 받아 새 MCUboot·서명 이미지 쌍으로 작업한다. |
| 신뢰 키·카운터 하한·레이아웃을 확인할 수 없음 | 이미지 쓰기를 중단하고 장치의 출시·서비스 원장과 배포된 해시를 대조해 승인 조합을 확인한다. |

Nordic DK에서 정확한 온보드 J-Link를 지정하고 승인된 이미지에 포함된 섹터만 기록한다. Settings/ZMS·LittleFS와 보드별 예약 영역의 주소를 먼저 대조한다. 리셋 뒤 부트로더의 검증과 체인로드, 슬롯의 서명 구간과 확정 상태, 저장 데이터와 기존 본딩을 확인한다. UART 복구는 가동 중인 UART용 MCUboot의 보조 슬롯으로 제한된다. J-Link 작업의 범위는 기본 슬롯 또는 승인된 부트로더 교체까지 포함한다. [메모리 레이아웃과 업데이트 경로](<../../01_아두이노 코어 설계/25_M36_Nordic_DK_메모리_레이아웃과_롤백.md>) · [UART 보조 슬롯 제한](<../../04_검증 기록/evidence/m37-nrf54l15dk-release-boundaries-runtime.json>)

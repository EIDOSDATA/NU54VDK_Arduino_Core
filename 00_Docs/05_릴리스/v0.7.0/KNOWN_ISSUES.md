# v0.7.0 알려진 문제와 검증 범위

| 환경과 증상 | 조치와 확인 결과 |
| --- | --- |
| Linux에서 pyOCD `gdbserver` CLI가 프로브 보호 코드에 거부됨 | SDK `GDBServer` API에 exact J-Link 세션과 설치본의 `nu54_pyocd_guard.py`를 전달합니다. `auto_unlock=false`로 연결한 이 경로의 중단점 및 재개를 Linux와 macOS의 공개 RC1에서 확인했습니다. [재현 절차](<../../02_빌드 설계/16_SDK-W05_Linux_실기_검증.md>) |
| macOS에서 SDK의 pyOCD가 J-Link를 찾지 못함 | 공식 Apple Silicon SEGGER 라이브러리가 pylink의 검색 경로에 있는지 확인합니다. macOS 실기에서는 서명된 9.98 arm64 라이브러리를 `/Applications/SEGGER/JLink_V998`에 배치해 같은 RC1과 Blink HEX로 업로드에 성공했습니다. [실패와 복구](<../../04_검증 기록/evidence/sdk-w05-macos-public-rc1-runtime.json>) |
| Ubuntu에서 SerialEcho 첫 응답에 여분 바이트가 있음 | 첫 수신 원문을 보존하고 동일 HEX로 재시험합니다. 포트를 열 때 LF로 줄을 동기화하고 준비 응답을 제외한 여섯 줄을 확인했습니다. [Ubuntu 원장](<../../04_검증 기록/evidence/sdk-w05-linux-public-rc1-runtime.json>) |
| Windows에서 SDK 압축 해제가 중단됨 | 고정 공식 SDK archive의 해시를 대조하고 정상적으로 압축을 푼 뒤 설치기를 다시 실행합니다. 실제 복구의 경로와 재시도 조건은 Windows 원장에 있습니다. [Windows 원장](<../../04_검증 기록/evidence/sdk-w05-windows-public-rc1-runtime.json>) |

## 기존 제한

- 제품 SDC의 Bluetooth Direction Finding IQ 수신과 AoD는 미지원입니다. [지원 경계](<../../04_검증 기록/259_M31_P2_DF_고정_SDK_지원_경계.md>)
- Apple/Google 서비스, 외부 제품 및 외장 장치와의 실제 상호운용, 정밀 RF·음질·거리/각도 보정과 배터리 전기 측정은 이 전환에서 `NOT RUN`입니다. [보드별 시험 범위](../../TODO_v0.7.0.md#sdk-w04-fixture)
- v0.6.0 M33-W06 당시 사용자 수락 #29·#40·#44와 #29의 원인 분석 유예는 해당 버전의 기록을 따릅니다. [v0.6.0 검증 기록](../v0.6.0/TESTING.md)

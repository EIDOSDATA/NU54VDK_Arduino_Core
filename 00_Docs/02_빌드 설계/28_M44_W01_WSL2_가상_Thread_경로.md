# M44-W01 · WSL2 가상 Thread 경로와 Matter 운영 세션

[검증 원장](<../04_검증 기록/evidence/m44-wsl2-thread-path-windows11.json>) · [WSL2 준비](26_M44_WSL2_단일_PC_검증.md) · [두 DK의 보존 조건](27_M44_W01_기기별_보존_조건.md) · [실기 기준](../TODO_v0.10.0.md)

2026-12-15 · Windows 11 Pro x64 · WSL2 `NU54-M44-2404` · NCS 3.4.2 · 도구 모음 `5f5ef0cea0`

Windows 한 대에서 두 가상 노드 사이의 Thread 통신과 Linux 조명의 Matter 등록·제어를 함께 실행했다. **Thread에 먼저 가입한 다음 IP로 등록하는 모의 시험**이다. 실제 W01은 BLE로 기기를 등록하면서 Thread 설정을 전달해야 한다. DK의 등록 횟수는 여전히 0/3이다.

## 어떤 경로를 확인했는가

| 모드 | 통신 경로 | 확인 기준 |
| --- | --- | --- |
| `spinel` | 가상 직렬 포트 → RCP 1 → OTBR | 1,000,000 bps와 RTS/CTS 설정, Spinel 버전, 망 형성과 종료 |
| `thread` | OTBR의 `wpan0` ↔ OpenThread 가상 자식 2 | 같은 파티션, 서로 다른 OMR 주소, 양방향 ICMPv6 각 2회, UDP 5540 난수 왕복, SRP 등록과 DNS-SD 대조 |
| `matter` | 같은 격리망 안의 컨트롤러와 Linux 조명 | 잘못된 설정 코드와 정상 코드의 차이, 두 관리자, 조명 제어와 구독, 프로세스 재시작 |
| `routed` | 컨트롤러 → OTBR·RCP 1 ↔ RCP 2·POSIX OpenThread → 별도 공간의 Linux 조명 | 주소를 지정하지 않고 IP로 자동 발견, 등록·CASE 읽기, 조명 제어와 재접속. 조명 쪽은 `lo`와 `wpan1`만 허용 |

### Thread와 이름 조회

- RCP 1과 가상 자식이 격리된 가상 무선망을 사용한다. 회차마다 새로 생성한 Thread 데이터셋을 자식의 표준 입력 파이프로만 전달한다. 실제 기기나 기존 망의 설정을 가져오지 않는다.
- `thread`에서는 동일한 Thread 파티션의 두 노드가 같은 OMR(Off-Mesh Routable) 접두사에서 서로 다른 주소를 받아야 한다. 경로 수만 세면 링크 로컬 경로만 남아도 통과할 수 있다. 실제 자식 주소로의 경로와 ICMPv6 응답 주소·순번·개수, UDP 발신자와 응답 내용을 대조한다.
- 가상 자식의 시험 서비스 `m44sim._matter._tcp`를 SRP로 등록한다. Thread에서 DNS-SD로 검색한 뒤 별도 가상 백본 `peer0`에서 IPv6 mDNS로 다시 조회한다. `eth0`의 지정한 링크 로컬 주소, 포트 5353, 홉 제한 255를 확인하고 PTR의 인스턴스, SRV의 호스트·포트, AAAA의 자식 주소를 대조한다. 이 이름은 경로 시험용이다.
- `routed`에서는 위 시험 서비스를 만들지 않는다. 두 번째 RCP의 가상 직렬 포트를 별도 네트워크 공간의 POSIX OpenThread에 연결한다. Linux 조명 프로세스가 이 공간의 `wpan1`에서 통신한다. 컨트롤러의 운영 세션 목적지를 조명 인터페이스 주소 및 5540 포트와 대조하고 양방향 패킷 증가를 확인한다. 관리자 A·B와 오류 시험 컨트롤러는 서로 다른 임시 저장소를 사용한다.

### Matter 등록·제어

1. 같은 조명에 형식상 유효한 다른 코드로 등록을 시도한다. 컨트롤러의 상대 MAC 검증 실패와 오류 `0x03`, 조명 서버의 PASE 오류 2를 모두 요구한다. 후속 Toggle은 3초 내 연결되지 않았다. 이때 패브릭 추가나 조명 변경 로그가 없었고 정상 등록 후에는 두 로그가 있었다. 시간 초과는 실제 접근 거부 응답으로 집계하지 않는다.
2. 정상 등록 시작 직전의 단조 시계부터 endpoint 1 OnOff의 첫 읽기 완료까지 측정한다. [고정 SDK의 컨트롤러](https://github.com/nrfconnect/sdk-connectedhomeip/blob/1206d45da3271670e676f2371670a30154d4429e/src/controller/python/matter/ChipDeviceCtrl.py#L1447-L1508)에서 `allowPASE=False`로 활성 운영 세션을 선택하고 그 프록시로 속성을 읽는다. 일반 읽기 API가 세션을 다시 선택하는 경로를 피했다.
3. 관리자 A로 명령 후 읽기·변경 통지 각 20회와 밝기 1·127·254를 대조한다. 제한 계정의 쓰기는 `UnsupportedAccess`여야 한다. B를 추가해 제어하고 제거한 뒤 A로 다시 접속한다. 실제 패브릭 수는 1→2→1이다.
4. 조명 프로세스를 재시작하고 A로 다시 등록하지 않고 상태 읽기와 새 구독 통지를 두 번씩 확인한다. 전원 재인가나 물리 버튼 시험은 별도다.

## 최종 결합 시험 3회

| 회차 | 관리자 A 첫 읽기 | 관리자 B 첫 읽기 | 조명 수신·송신 패킷 증가 | 전체 소요 |
| --- | ---: | ---: | ---: | ---: |
| 1 | 472 ms | 540 ms | 363·256 | 40초 |
| 2 | 515 ms | 575 ms | 361·255 | 41초 |
| 3 | 501 ms | 533 ms | 361·254 | 40초 |

첫 읽기 시간에는 가상 Thread 망 구성과 가입이 포함되지 않는다. B는 A가 등록 창을 다시 연 뒤 추가한다. 매회 A의 조명 읽기와 통지 각 20/20, 제한 계정 거부, B 제거 뒤 A 제어, 재시작 후 읽기·통지 각 2/2까지 확인했다. 패킷 수는 `wpan1`의 전체 증분이다. 별도의 `thread`·`matter`·`spinel` 시험도 차례로 통과했다. 종료 후 기본망의 IPv6 전달은 0, 시험 인터페이스와 관련 프로세스는 남지 않았다.

## 실패와 재시험

| 첫 관측 | 원인과 수정 | 재시험 기준 |
| --- | --- | --- |
| 가상 노드 컴파일 실패 | SRP 클라이언트의 ECDSA 의존성이 빠졌다. `OT_ECDSA=ON`을 추가했다. | 고정 OpenThread 소스로 두 실행 파일 빌드 성공 |
| ping은 종료 코드 0이었지만 초기 응답은 2개 중 1개 | 망 형성 직후에 확인한 결과로 첫 패킷 손실의 직접 원인은 미확인이다. SRP 준비 후 주소·순번·개수를 모두 검사한다. | 누락·중복·다른 주소를 거부하고, 2개 모두 수신한 회차만 인정 |
| POSIX 노드 종료 코드 2, 이후 `ifconfig` 시간 초과 | OTBR 전용 옵션을 제거했다. POSIX CLI의 프롬프트와 완료 문구를 분리했다. | 자식 가입 후 직접 주소 지정으로 등록과 명령·통지 2회 확인. 다음 단계부터 자동 발견 사용 |
| 결합 모드를 요청했으나 경로 시험 결과가 반환됨 | 직렬 포트의 설정이 모드 변수를 덮어썼다. 변수를 분리하고 네 모드의 필수 결과를 교차 검사한다. | 수정 전후가 섞인 실행은 전부 제외했다. 수정된 파일로 전체 순서를 다시 실행했다. |

압축 이름이 있는 mDNS 8건, 격리 절차를 거치지 않은 진입 거부 5건, Windows [경로·세션](../../tests/host/test_m44_wsl_lab.py)과 [관측 자료](../../tests/host/test_m44_matter_observations.py) 집중 시험 25건 및 전체 호스트 시험 393건을 통과했다. 후보 4의 빌드 보고서에 별도 모의 관측을 대조해 정상 1건을 처리하고 잘못된 입력·옵션 8건을 거부했다. 기존 후보 4의 펌웨어와 SDK 원본을 수정하지 않았다.

## 재현 환경

[기존 WSL2 구성](26_M44_WSL2_단일_PC_검증.md)을 갖춘 일반 사용자로 작업한다. OpenThread는 NCS 3.4.2의 `0fe68ff23527e8bb9a9821ca96a255fccfbb44a7`, Matter는 `1206d45da3271670e676f2371670a30154d4429e`다. 기존 RCP 빌드와 분리해 두 실행 파일을 추가한다.

```bash
cd ~/m44
cmake -S ot -B otpeer -G Ninja -DCMAKE_BUILD_TYPE=Release -DOT_PLATFORM=simulation \
    -DOT_FTD=ON -DOT_MTD=OFF -DOT_RCP=OFF -DOT_APP_CLI=ON -DOT_APP_NCP=OFF -DOT_APP_RCP=OFF \
    -DOT_SRP_CLIENT=ON -DOT_DNS_CLIENT=ON -DOT_PING_SENDER=ON -DOT_COMPILE_WARNING_AS_ERROR=OFF -DOT_ECDSA=ON
cmake --build otpeer --parallel 5 --target ot-cli-ftd
cmake -S ot -B otapp -G Ninja -DCMAKE_BUILD_TYPE=Release -DOT_PLATFORM=posix \
    -DOT_FTD=ON -DOT_MTD=OFF -DOT_RCP=OFF -DOT_APP_CLI=ON -DOT_APP_NCP=OFF -DOT_APP_RCP=OFF \
    -DOT_SRP_CLIENT=ON -DOT_DNS_CLIENT=ON -DOT_PING_SENDER=ON -DOT_COMPILE_WARNING_AS_ERROR=OFF -DOT_ECDSA=ON \
    -DOT_PLATFORM_NETIF=ON -DOT_PLATFORM_UDP=ON -DOT_DAEMON=OFF -DOT_READLINE=OFF
cmake --build otapp --parallel 5 --target ot-cli
```

`thread`의 mDNS 압축 이름 처리는 Ubuntu 24.04의 `python3-dnspython` 2.6.1-1ubuntu1.1을 사용했다. Ubuntu 패키지 색인의 SHA-256과 대조해 `~/m44/mdns` 아래에만 풀었다. 전역 설치나 Windows 네트워크 변경은 필요 없다.

```bash
mkdir -p mdns
(
    cd mdns
    apt-get download python3-dnspython=2.6.1-1ubuntu1.1
    file=python3-dnspython_2.6.1-1ubuntu1.1_all.deb
    echo "3d45080895ef383bf22c5f2a844c553ba01f52e67628bd595567bc2035540e30  $file" | sha256sum -c - &&
        dpkg-deb -x "$file" .
)
```

[시험 진입점](../../tests/hil/nu54dk/m44/wsl_lab.py)과 [Thread 검사 모듈](../../tests/hil/nu54dk/m44/wsl_thread.py)을 같은 폴더에 둔다. `checks`는 WSL에서 보이는 저장소의 `tests/hil/nu54dk/m44` 절대 경로다.

```bash
python3 -I -B "$checks/wsl_lab.py" spinel
python3 -I -B "$checks/wsl_lab.py" thread
controller/bin/python -I -B "$checks/wsl_lab.py" matter
controller/bin/python -I -B "$checks/wsl_lab.py" routed
```

외부 네트워크가 없는 새 사용자·PID·마운트·네트워크 공간으로 진입한 후에만 동작한다. 시뮬레이터의 상대 설정 경로 `tmp`도 임시 파일 시스템 안에 있도록 작업 디렉터리를 `/tmp`로 고정했다. 네트워크 설정값, 코드, 실제 관측 주소와 원문 로그는 결과에 싣지 않는다.

## 실물 W01 관측 자료

[기존 관측 검사기](../../tools/ci/m44_matter_observations.py)는 이전 자료도 계속 읽는다. 새 시험에서는 다음과 같이 추가 근거를 요구한다. `$report`는 조명 설치본의 빌드 검사 JSON, `$observed`는 별도로 수집한 비식별 관측 JSON이다. 원시 BLE 로그나 암호 자료는 받지 않는다.

```powershell
python -I -B tools/ci/m44_matter_observations.py --candidate rc4 --build-check $report `
    --observations $observed --require-w01-evidence
```

[기존 필드](23_M44_Matter_컨트롤러와_실기_준비.md#m44-w01w02-관측-자료-대조)에 `registration.evidence`를 추가한다. 이 필드를 제공하면 옵션을 생략하더라도 검사한다. 검사 결과는 `OFFLINE_MATCH_ONLY`다. 이 도구는 자료의 출처나 실물 합격을 인증하지 않는다.

| 경로 | 요구하는 관측값 |
| --- | --- |
| `evidence.trials` | 기존 정상 3회의 순번과 일치하는 `n` 1~3. 시작 전 미등록 상태 `initially_uncommissioned`, 이벤트 누락이 없다는 `events_complete`가 모두 참 |
| `evidence.trials[]`의 시간 | 창 요청 직전부터 한 단조 시계로 측정한 양의 정수 밀리초. `ble_started_ms`는 광고 종료와 Thread 가입 시각 이하, `case_ms`는 운영 주소 재발견 이후 등록에 사용한 초기 CASE 시각. `discovered_ms ≤ case_ms ≤ commissioned_ms ≤ secure_read_ms` 순서로 첫 보안 읽기까지 180초 이내 |
| `evidence.trials[]`의 연결 | 운영 DNS-SD 조회 `operational_dns_sd`, 같은 노드의 Thread 경로 일치 `thread_route_matched`가 모두 참. `endpoint`는 정수 1, `read_on`은 실제 OnOff 읽기 결과인 논리값 |
| `evidence.bad_code` | 같은 시험 기기 `same_target`, 형식상 유효한 다른 코드 `valid_format`, PASE 키 확인 실패 `pase_key_mismatch`, 패브릭 미생성 `no_new_fabric`, Thread 미가입 `thread_not_joined`, 출력 불변 `output_unchanged`이 모두 참 |
| `evidence.bad_code.control_result` | 인증 세션 미성립을 확인한 `NO_AUTHENTICATED_SESSION` 또는 명시적 접근 거부 `ACCESS_DENIED`. 시간 초과·미발견은 거부 근거에서 제외 |

### 실제 장비에서 남은 제약

- 후보 4의 [조명 스케치](../../libraries/NUCODE_Matter/examples/MatterLightBulb/MatterLightBulb.ino)는 `thread`와 `fabric`을 출력한다. 기존 [상태 API](../../libraries/NUCODE_Matter/src/NUCODE_Matter.h)에 광고·가입·이벤트 누락 값이 있어도 해당 두 출력만으로 광고 종료나 누락 여부는 알 수 없다. 스캔 중단과 BLE 연결 해제도 광고 종료의 증거가 아니다. [전용 계측 스케치와 수집기](29_M44_W01_BLE_광고_종료_계측.md)의 결과는 해당 이미지와 회차에만 적용한다. `commissioned_ms`는 컨트롤러가 확인한 등록 완료 시각이다. 기기의 `complete` 통지 수신 시각과 구분한다.
- 모의 시험에서의 Thread 가입은 등록보다 앞서며, 오코드 Toggle의 결과는 시간 초과다. 따라서 이 결과로 위 실물 입력을 만들 수 없다. 기기 증명, 실제 BLE 광고, Thread 재발견, 저장소와 키 보존 조건은 기기별로 검증한다.
- B는 M37에서 TF-M 시험 이미지 확정과 이전 완료 이력이 있다. [M39](<../04_검증 기록/evidence/m39-ncs342-radio-two-dk.json>)의 두 기기 복원 범위는 각각 384 KiB, [M40](<../04_검증 기록/evidence/m40-ncs342-thread-two-dk.json>)은 각각 704 KiB다. 동일 프로브라도 길이가 다른 두 지문은 비교할 수 없다. [과거의 확정](<../04_검증 기록/evidence/m37-nrf54l15dk-signing-rotation-recovery-runtime.json>)을 현 상태에 적용하지 않는다. 추가 기기 접근·초기화·기록·키 준비는 실행하지 않았다.

# M44 · Windows 한 대에서 WSL2로 진행하는 방법

[등록 전 조건](25_M44_W01_등록_사전점검.md) · [실기 기준](../TODO_v0.10.0.md) · [시험 원장](<../04_검증 기록/evidence/m44-wsl2-windows11.json>)

2026-12-15 기준 **Windows 11 PC 한 대로 실기 준비를 계속한다.** 내장 Bluetooth를 WSL에 전달해 BLE 중앙 역할을 확인했다. 가상 RCP로 Thread 망도 만들었다. 최초에 두 시험을 따로 실행했다. 이후 [가상 Thread 경로와 운영 세션](28_M44_W01_WSL2_가상_Thread_경로.md)에서 Linux 조명을 두 번째 Thread 노드에 연결해 IP 자동 발견·등록·제어를 확인했다. 내장 BLE는 이 시험에서 사용하지 않았다. 두 DK로 확인해야 하는 M44의 다섯 행은 모두 `NOT_RUN`이다.

## 역할과 전환 조건

| 대상 | Windows 11 | 같은 PC의 WSL2 |
| --- | --- | --- |
| DK A · 조명 | Arduino 빌드와 향후 승인된 기록, 직렬 관찰 | BLE와 Thread를 통한 제어 대상. USB 전달 불필요 |
| DK B · RCP | 현재 연결 유지. 추후 역할·인터페이스·배치 확인 | 기록과 전달을 별도 승인한 뒤에만 USB 장치 전체를 넘겨 UART20에 대응하는 VCOM1 확인 |
| 내장 Bluetooth | 평소 Windows가 소유. 전달 중 유선 입력 사용 | 등록·재개·공존 시험 때만 임시 모듈과 USB 전달 사용 |
| 컨트롤러와 OTBR | 호스트를 넘는 mDNS 중계 불필요 | 같은 시험망에서 BlueZ, 컨트롤러, `otbr-agent`, `ot-ctl` 사용. 승인된 단계에서만 OTA 공급자 사용 |

[Microsoft USB 전달 안내](https://learn.microsoft.com/en-us/windows/wsl/connect-usb)에 따라 전달 중에는 Windows가 그 USB 장치를 사용할 수 없고 다른 WSL2 배포판도 장치를 볼 수 있다. DK B를 넘기면 Windows에서는 B의 디버거와 다른 직렬 포트도 사용할 수 없다. 두 DK의 USB 제품 ID가 같으므로 제품 ID만으로 선택하지 않는다. 실제 시험 직전 양쪽 역할을 대조하고 버스·인터페이스를 다시 확인한다. COM 번호와 `ttyACM` 순서를 고정하지 않는다.

별도 Ubuntu PC가 필요한 시점은 **WSL에서 실물 B의 Spinel 통신, BLE와 USB 동시 사용, Thread 경유 IPv6·DNS-SD 중 하나가 재현 가능하게 막힐 때**다. 이때 [읽기 전용 환경 확인](25_M44_W01_등록_사전점검.md)부터 수행한다. DK A의 저장소·증명 조건과 OTA 안전 조건은 호스트를 바꿔도 그대로 적용한다.

## WSL 환경

기존 Ubuntu 24.04의 가상 디스크 경로 오류와 26.04의 경로 확인 이력은 [이전 원장](<../04_검증 기록/evidence/m44-onboarding-windows11.json>)에 남겼다. [Ubuntu 배포 파일](https://releases.ubuntu.com/24.04/)의 SHA-256을 대조하고 [별도 배포판 가져오기](https://learn.microsoft.com/en-us/windows/wsl/use-custom-distro)로 C 드라이브에 `NU54-M44-2404`를 만들었다. 이 배포판에만 빌드 의존성과 BlueZ를 설치했다. 기본 배포판, 전역 `.wslconfig`, 기존 Ubuntu와 Windows SDK 작업 사본은 변경하지 않았다.

```powershell
wsl.exe -d NU54-M44-2404 -u m44 --cd /home/m44/m44
```

일반 사용자 `m44`의 위 작업 경로에 Linux 도구와 소스가 있다. 주요 산출물과 지문은 시험 원장을 따른다. 배포판을 지정하지 않은 `wsl`은 기존 기본 배포판의 오류를 다시 만날 수 있다.

### Bluetooth 초기화와 원상 복구

1. WSL 3.0.5.0, Linux `6.18.58.1-microsoft-standard-WSL2`의 기본 설정은 `BT_HCIBTUSB=m`이지만 `BT_HCIBTUSB_MTK`가 꺼져 있다. 첫 전달에서 USB와 `hci0`가 나타났으나 HCI 초기화 명령 `0x0c03`이 `-110`으로 끝났다. 환경 검사도 관리자 실행을 거부했다. 두 실패를 구분한다.
2. [동일 버전 Microsoft 소스](https://github.com/microsoft/WSL2-Linux-Kernel/blob/a989171929bed4ea681be8d77333845ce1c1732a/drivers/bluetooth/btusb.c#L4246-L4260)에 실행 중인 커널 설정을 적용했다. `scripts/config`로 MediaTek 지원을 켜고 `olddefconfig`, `LOCALVERSION= vmlinux modules`로 빌드했다. `BT_MTK=m`도 선택됐다. GCC와 binutils 버전에 따른 자동 감지 차이가 있다. 커널을 설치하거나 교체하지 않았다.
3. 다른 배포판이 모두 정지되고 HCI가 없으며 기존 모듈 참조 수가 0인 상태에서만 시험했다. `vermagic`, 공통 심벌 CRC와 지문을 대조했다. Ubuntu 배포 패키지의 MT7922용 RAM 파일을 풀어 소유자 전용 tmpfs에 두었다. 커널이 [초기 마운트 공간에서 읽는 경로](https://github.com/microsoft/WSL2-Linux-Kernel/blob/a989171929bed4ea681be8d77333845ce1c1732a/drivers/base/firmware_loader/main.c#L546-L550)를 임시로 지정했다. 기본 `btusb`를 내리고 새 `btmtk`와 `btusb` 두 모듈만 강제 옵션 없이 올렸다. 같은 소스의 `srcversion`은 같아서 빌드 ID와 모듈 의존성으로 구별했다.
4. 승인된 내장 MediaTek `0e8d:223c` 한 대만 usbipd 5.3.0으로 공유·전달했다. BlueZ 5.72의 동일 어댑터에서 일반 사용자로 `POWERED_CENTRAL`, 역할 `central`·`peripheral`, 검색 꺼짐을 확인했다. 동기 연결 명령 하나를 지원하지 않는다는 커널 경고가 있었다. 검색·페어링·실제 GATT 등록은 하지 않았다.
5. 분리와 공유 해제 후 Windows 어댑터 `OK / CM_PROB_NONE`, Bluetooth 서비스 실행을 확인했다. 임시 모듈을 내리고 기본 모듈 빌드 ID, 커널 파일 검색 경로, 임시 파일 삭제를 확인했다. **현재는 기본 드라이버 상태**다. 다음 실기 때도 커널 버전과 지문을 재확인하고, 사용자와 전환 시점을 정한 뒤 임시 절차를 다시 수행한다.

### 가상망과 직렬 통신

WSL은 NAT 모드다. 원래 망의 IPv6 전달은 시험 전후 모두 꺼져 있었다. [격리망 검사](../../tests/hil/nu54dk/m44/wsl_network.py)는 두 가상 링크 사이의 IPv6 mDNS 질의와 PTR 응답, TUN의 UDP 5540 데이터, IPv6 필터 조회를 확인한다. WSL과 Windows 사이의 멀티캐스트나 실물 기기 경로는 시험하지 않는다.

[고정한 OTBR 이미지](25_M44_W01_등록_사전점검.md#dk-b와-otbr)의 amd64 레이어에서 검사한 실행 파일과 라이브러리만 꺼냈다. Docker 데몬은 기동하지 않았다. Ubuntu 24.04에서 누락된 라이브러리 4종을 같은 이미지에서 가져와 해당 프로세스에만 적용했다. 최초 D-Bus 소켓 실패와 제어 시간 초과 후 임시 버스를 사용했다. mDNS 소켓 경로 충돌을 없애고 전용 ipset을 만든 뒤 가상 RCP로 망 형성에 성공했다.

[OpenThread 고정 소스](https://github.com/nrfconnect/sdk-openthread/commit/0fe68ff23527e8bb9a9821ca96a255fccfbb44a7)의 `OT_PLATFORM=simulation`으로 만든 `ot-rcp`를 사용했다. PTY의 양방향 속도 1,000,000 bps와 RTS/CTS 플래그, Spinel 버전, `disabled → leader → disabled`와 `wpan0` IPv6 경로 생성(관측 2~3개)을 확인했다. 가상 포트의 플래그는 물리 핸드셰이크를 보증하지 않는다. 배포판에 `cdc_acm` 모듈은 있으나 실제 DK USB 전달과 동시 사용은 남아 있다.

### Matter 호스트 도구

고정한 [Matter 커밋](https://github.com/nrfconnect/sdk-connectedhomeip/tree/1206d45da3271670e676f2371670a30154d4429e)의 Linux 하위 모듈 13개를 확인했다. Windows 작업 사본을 복제할 때 소유자 검사가 거부해 Linux 파일시스템에 같은 커밋을 새로 받았다. CIPD 병렬 설치 중 TLS 시간 초과가 반복돼 SDK가 지정한 GN, Ninja, ZAP을 순차 설치했다. `scripts/setup/requirements.build.txt`를 별도 가상환경에 설치했다.

| 대상 | GN 루트와 대상 | 결과물 위치 |
| --- | --- | --- |
| CLI | `examples/chip-tool` · `chip-tool` | `matter/out/linux-x64-chip-tool/chip-tool` |
| Python | Matter 루트 · `src/controller/python:matter-core`와 `matter-clusters` | `matter/out/linux-x64-python/controller/python/*.whl` → `controller` 가상환경 |
| Linux 조명 | `examples/lighting-app/linux` · `chip-lighting-app` | `matter/out/linux-x64-light/chip-lighting-app` |
| OTA 공급자 | `examples/ota-provider-app/linux` · `chip-ota-provider-app` | `matter/out/linux-x64-ota-provider/chip-ota-provider-app` |

- Python 첫 빌드에서 `pw_build`와 `setuptools`를 찾지 못했다. Pigweed의 `pw_build/py`와 프로젝트 루트를 설정하고 도구 환경에 `setuptools 76.0.0`, `wheel 0.45.1`을 설치했다. 두 패키지를 다시 빌드하고 별도 환경에서 `pip check`, 컨트롤러 초기화와 `CommissionBleThread` API를 확인했다.
- 조명과 OTA 공급자 첫 빌드 모두 `AppMain.cpp:690`의 `BLEMgrImpl` 호출에서 실패했다. 호스트 앱 두 개는 `chip_enable_ble=false`에 `chip_config_network_layer_ble=false`도 지정해 다시 빌드했다. 컨트롤러에서는 BLE를 활성화했다. SDK 소스 수정은 없었다.
- `chip-tool`에서 BLE Thread 등록·신뢰 디렉터리·저장소 옵션을 확인했다. 실제 등록값은 명령행에 넣지 않는다. Python 컨트롤러를 통해 비공개 입력으로 전달한다. OTA 공급자는 격리망에서 `--help`만 실행했다. 이미지나 공급 세션은 열지 않았다.

## 호스트 재시험

WSL의 위 디렉터리에서 실행한다. `repo`에는 Windows 작업 사본의 WSL 경로를 지정한다. 기존 결과물의 지문을 원장과 대조한다. [가상 시험기](../../tests/hil/nu54dk/m44/wsl_lab.py)는 실제 USB, 포트 이름, 데이터셋, PIN을 인자로 받지 않는다. Linux 쪽에서 관리자 권한이 필요 없다.

```bash
cd /home/m44/m44
repo=/mnt/c/Users/사용자명/GitHub/NU54VDK_Arduino_Core
checks="$repo/tests/hil/nu54dk/m44"
unshare --user --map-root-user python3 -I -B "$checks/wsl_network.py"
python3 -I -B "$checks/wsl_lab.py" spinel
controller/bin/python -I -B "$checks/wsl_lab.py" matter
```

- `spinel`은 `otbuild/examples/apps/ncp/ot-rcp`와 `otbr/` 아래의 `otbr-agent`, `ot-ctl`, `mdnsd`, `lib/`를 사용한다. 이 환경에서는 임시 mDNS 데몬이 nobody로 권한을 전환할 수 없어 외부의 일반 사용자 한 명에 매핑된 상태로만 사용했다. 전용 PTY에서 직접 확인한 속성과 Spinel 버전이 일치해야 가상 망을 만든다. Linux에서 자동으로 정해지는 IPv6 경로 개수는 관측값이다.
- [추가 모드](28_M44_W01_WSL2_가상_Thread_경로.md)인 `thread`는 별도 자식과 SRP·DNS-SD를, `routed`는 두 번째 가상 RCP와 Linux 조명의 등록·제어를 검증한다.
- `matter`는 RCP와 분리한 IP 시험이다. BLE가 꺼진 Linux 조명 샘플과 Python 컨트롤러를 사용한다. 개발용 PAA 공개 DER 하나의 SHA-256을 확인하고, 관리자를 별도 프로세스와 저장소로 분리한다. 시험용 코드 원문은 인자·출력·영구 파일로 넘기지 않는다. 두 번째 관리자에게는 전용 파이프로 전달한다.
- `wsl_lab.py`는 권한과 PID, 네트워크, 마운트 공간을 분리한다. `/tmp`, `/run`, `/var/lib`의 시험 자료는 해당 공간의 tmpfs에만 존재한다. 호스트 망의 포워딩과 방화벽은 유지한다. 시험 중단 시에도 분리된 자식 프로세스를 종료한다.
- Windows 호스트 357/357 통과. WSL이 유휴 종료 후 다시 기동한 상태에서도 세 검사를 재현했다. 네트워크 검사기는 이후 실제 root 직접 실행도 차단하도록 보완하고 일반 사용자 매핑으로 다시 검증했다. 모드 오류, 격리 단계 직접 호출, 관리자 단계 직접 호출, 일반 사용자와 root의 매핑 없는 네트워크 검사까지 5건을 거부했다. 시험 종료 후 WSL 기본망에 `m44tun`과 `wpan0`가 없고 IPv6 전달 설정도 원래대로임을 확인했다.

## 실기와 구별할 결과

| 항목 | 이번 호스트 확인 | DK에 남은 확인 |
| --- | --- | --- |
| W01 | 실물 내장 어댑터 인식, 가상 RCP 망 형성, Linux 조명의 PASE 오류·정상 IP 등록과 보안 읽기 | BLE 광고 개폐, PASE와 기기 증명, 실제 Thread 재발견과 CASE 읽기 3회 각 180초 이내, 잘못된 코드 거부 |
| W02 | 명령 후 상태 읽기 20/20, 구독 변경 20/20(회당 6초 대기), 밝기 1·127·254 일치 | 실제 LED, 밝기와 꺼짐 상태, 물리 버튼 역방향 통지 10회 |
| W03 | 권한 없는 컨트롤러의 쓰기 `UnsupportedAccess`, 관리자 B 추가 후 패브릭 2개, B 제거 후 1개, A 재접속·제어 | 실제 권한 정책, 제거된 B의 재접근 거부, 마지막 패브릭 제거와 공장 초기화의 차이 |
| W04 | Linux 조명 프로세스 1회 재시작 후 A가 재등록 없이 읽기·새 구독 통지 각 2/2 | 전원 차단·망 장애·등록 창 재개 각 3회, 재구독·복구 시간, 초기화와 보호 영역·증명 보존 |
| W05 | OTA 공급자 빌드·도움말 | 정상·변조본, 다운로드·설치 중단, 미확정 복귀·압축 복구, 키 이전 실패, BLE와 Thread의 동시 동작 |

[후속 기기별 보존 검사](27_M44_W01_기기별_보존_조건.md)에서 두 DK의 시작 코드를 제한적으로 읽었다. 분리된 Linux 조명에서 틀린 설정 코드에 대한 PASE 실패와 정상 등록을 3회 대조했다. 두 DK의 전체 배치·갱신·이전 상태와 복원 근거는 미확인이다. 앱 부팅 자체가 상태를 바꿀 수 있어 확인용으로 부팅하지 않는다. 기기 작업과 USB 전달은 별도 범위에서 진행한다. 기기 쓰기, 초기화, HUK 자동 생성, DAC 재주입, OTA 수신과 자동 이미지 확정은 계속 차단한다. [행별 기준](../TODO_v0.10.0.md)과 [조명 후보 4의 부팅 전 주의 사항](25_M44_W01_등록_사전점검.md#첫-시동-전-주의-사항)을 따른다.

// SPDX-License-Identifier: MIT
// M34 실기에서 암호화 읽기를 요청하는 macOS Core Bluetooth central입니다.

import CoreBluetooth
import CryptoKit
import Foundation

final class StorageCentral: NSObject, CBCentralManagerDelegate, CBPeripheralDelegate {
    private let serviceID = CBUUID(string: "E0AA5A9B-F412-41A5-8E71-6B34A4497201")
    private let markerID = CBUUID(string: "E0AA5A9B-F412-41A5-8E71-6B34A4497202")
    private let expectedPeer: String?
    private let holdForSecondRead: Bool
    private var manager: CBCentralManager!
    private var target: CBPeripheral?
    private var peerHash = ""
    private var holdStarted = false
    private var readComplete = false
    private var readRetries = 0

    init(expectedPeer: String?, holdForSecondRead: Bool) {
        self.expectedPeer = expectedPeer
        self.holdForSecondRead = holdForSecondRead
    }

    func start() {
        manager = CBCentralManager(delegate: self, queue: nil)
        DispatchQueue.main.asyncAfter(deadline: .now() + 50) {
            self.fail("timeout")
        }
    }

    private func fail(_ reason: String) -> Never {
        print("BLE FAIL \(reason)")
        exit(1)
    }

    func centralManagerDidUpdateState(_ central: CBCentralManager) {
        switch central.state {
        case .poweredOn:
            central.scanForPeripherals(withServices: [serviceID], options: nil)
        case .unknown, .resetting:
            break
        default:
            fail("central_state=\(central.state.rawValue) authorization=\(CBManager.authorization.rawValue)")
        }
    }

    func centralManager(_ central: CBCentralManager, didDiscover peripheral: CBPeripheral,
                        advertisementData: [String: Any], rssi RSSI: NSNumber) {
        guard target == nil else { return }
        let identifier = Data(peripheral.identifier.uuidString.lowercased().utf8)
        let digest = SHA256.hash(data: identifier).map { String(format: "%02x", $0) }.joined()
        guard expectedPeer == nil || digest == expectedPeer else { return }
        peerHash = digest
        target = peripheral
        peripheral.delegate = self
        central.stopScan()
        central.connect(peripheral)
    }

    func centralManager(_ central: CBCentralManager, didConnect peripheral: CBPeripheral) {
        peripheral.discoverServices([serviceID])
    }

    func centralManager(_ central: CBCentralManager, didFailToConnect peripheral: CBPeripheral,
                        error: Error?) {
        fail("connection_error=\((error as NSError?)?.code ?? 0)")
    }

    func centralManager(_ central: CBCentralManager, didDisconnectPeripheral peripheral: CBPeripheral,
                        error: Error?) {
        guard readComplete, error == nil else {
            fail("disconnect_error=\((error as NSError?)?.code ?? 0)")
        }
        print("BLE PASS DISCONNECTED")
        exit(0)
    }

    func peripheral(_ peripheral: CBPeripheral, didDiscoverServices error: Error?) {
        guard error == nil, let service = peripheral.services?.first(where: { $0.uuid == serviceID }) else {
            fail("discover_service_error=\((error as NSError?)?.code ?? 0)")
        }
        peripheral.discoverCharacteristics([markerID], for: service)
    }

    func peripheral(_ peripheral: CBPeripheral, didDiscoverCharacteristicsFor service: CBService,
                    error: Error?) {
        guard error == nil,
              let marker = service.characteristics?.first(where: { $0.uuid == markerID }),
              marker.properties.contains(.read) else {
            fail("discover_characteristic_error=\((error as NSError?)?.code ?? 0)")
        }
        peripheral.readValue(for: marker)
    }

    func peripheral(_ peripheral: CBPeripheral, didUpdateValueFor characteristic: CBCharacteristic,
                    error: Error?) {
        guard characteristic.uuid == markerID else { return }
        if let failure = error as NSError? {
            // 호스트가 암호화 연결을 협상하는 동안 ATT 오류가 먼저 도착할 수 있습니다.
            let waitingForEncryption = failure.domain == CBATTErrorDomain &&
                [CBATTError.insufficientAuthentication.rawValue,
                 CBATTError.insufficientEncryption.rawValue].contains(failure.code)
            guard waitingForEncryption, readRetries < 6 else {
                fail("read_error_domain=\(failure.domain) code=\(failure.code)")
            }
            readRetries += 1
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
                peripheral.readValue(for: characteristic)
            }
            return
        }
        guard characteristic.value == Data("m34-link-ok".utf8) else {
            fail("marker_mismatch")
        }
        print("BLE PASS ENCRYPTED_READ peer_sha256=\(peerHash) att_retries=\(readRetries)")
        fflush(stdout)
        if holdForSecondRead && !holdStarted {
            holdStarted = true
            DispatchQueue.global().async {
                let command = readLine()
                DispatchQueue.main.async {
                    guard command == "READ" else { self.fail("expected_read_command") }
                    self.readRetries = 0
                    peripheral.readValue(for: characteristic)
                }
            }
            return
        }
        readComplete = true
        manager.cancelPeripheralConnection(peripheral)
    }
}

let arguments = Array(CommandLine.arguments.dropFirst())
let expectedPeer = arguments.first
if let expectedPeer, expectedPeer.range(of: "^[0-9a-f]{64}$", options: .regularExpression) == nil {
    print("BLE FAIL invalid_expected_peer")
    exit(2)
}
if arguments.count > 2 || (arguments.count == 2 && arguments[1] != "--hold") {
    print("BLE FAIL invalid_arguments")
    exit(2)
}
let central = StorageCentral(expectedPeer: expectedPeer, holdForSecondRead: arguments.count == 2)
central.start()
RunLoop.main.run()

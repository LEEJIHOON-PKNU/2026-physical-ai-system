import SwiftUI
import ESPProvision

// "허브 연결" — 사용자는 Wi-Fi 를 고르고 비밀번호만 넣는다.  (주소·코드 입력 없음)
//   1. 앱이 블루투스로 허브(PROV_GroundingSense)를 찾는다            (firmware hub_prov.cpp)
//   2. 허브가 보는 Wi-Fi 목록을 받아 보여 준다
//   3. 선택한 Wi-Fi + 비밀번호를 허브에 넣는다 → 허브가 공유기에 붙고 서버를 스스로 찾는다
// Espressif 프로비저닝 프로토콜(BLE, Security1, PoP "grounding").  같은 SDK 로 Android 도 가능.
@MainActor
final class ProvisioningModel: NSObject, ObservableObject, ESPDeviceConnectionDelegate {
    enum Step { case idle, searching, connecting, scanning, pickNetwork, provisioning, done, failed(String) }
    @Published var step: Step = .idle
    @Published var networks: [ESPWifiNetwork] = []
    @Published var chosen: String = ""
    @Published var password: String = ""
    @Published var deviceName: String = ""
    private var device: ESPDevice?
    static let prefix = "PROV_"            // firmware advertises PROV_GroundingSense
    static let pop = "grounding"

    func start() {
        step = .searching
        ESPProvisionManager.shared.searchESPDevices(devicePrefix: Self.prefix, transport: .ble, security: .secure) { [weak self] list, error in
            Task { @MainActor in
                guard let self else { return }
                guard let d = list?.first else { self.step = .failed("허브를 찾지 못했어요. 허브 전원이 켜져 있고 1분쯤 지났는지, 폰 블루투스가 켜져 있는지 확인해 주세요." + (error.map { " (\($0.localizedDescription))" } ?? "")); return }
                self.device = d; self.deviceName = d.name; self.step = .connecting
                d.connect(delegate: self) { status in
                    Task { @MainActor in
                        switch status {
                        case .connected: self.scan()
                        case .failedToConnect(let e): self.step = .failed("허브에 연결하지 못했어요: \(e.localizedDescription)")
                        case .disconnected: self.step = .failed("허브와 연결이 끊겼어요. 다시 시도해 주세요.")
                        }
                    }
                }
            }
        }
    }

    private func scan() {
        step = .scanning
        device?.scanWifiList { [weak self] list, error in
            Task { @MainActor in
                guard let self else { return }
                let nets = (list ?? []).sorted { $0.rssi > $1.rssi }
                var seen = Set<String>()
                self.networks = nets.filter { n in let s = Self.ssid(n); return !s.isEmpty && seen.insert(s).inserted }
                if self.networks.isEmpty { self.step = .failed("허브 주변에서 2.4 GHz Wi-Fi 를 찾지 못했어요. 공유기 가까이에서 다시 해 주세요." + (error.map { " (\($0.localizedDescription))" } ?? "")) }
                else { self.chosen = Self.ssid(self.networks[0]); self.step = .pickNetwork }
            }
        }
    }

    func provision() {
        guard let d = device, !chosen.isEmpty else { return }
        step = .provisioning
        d.provision(ssid: chosen, passPhrase: password) { [weak self] status in
            Task { @MainActor in
                guard let self else { return }
                switch status {
                case .success: self.step = .done
                case .configApplied: break                      // hub is now trying the network; .success / .failure follows
                case .failure(let e): self.step = .failed("Wi-Fi 에 붙지 못했어요 (비밀번호가 틀렸거나 5 GHz 전용 망). 다시 골라 주세요. \(e.localizedDescription)")
                }
            }
        }
    }

    func reset() { device?.disconnect(); device = nil; networks = []; password = ""; step = .idle }

    static func ssid(_ n: ESPWifiNetwork) -> String { String(data: n.ssid, encoding: .utf8) ?? "" }
    static func isOpen(_ n: ESPWifiNetwork) -> Bool { n.auth == .open }

    // MARK: ESPDeviceConnectionDelegate — the app answers for the user (no code to type)
    nonisolated func getProofOfPossesion(forDevice: ESPDevice, completionHandler: @escaping (String) -> Void) { completionHandler(ProvisioningModel.pop) }
    nonisolated func getUsername(forDevice: ESPDevice, completionHandler: @escaping (String?) -> Void) { completionHandler(nil) }
}

struct ProvisioningView: View {
    @EnvironmentObject var hub: HubClient
    @StateObject private var m = ProvisioningModel()
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        VStack(spacing: 20) {
            switch m.step {
            case .idle:
                Image(systemName: "antenna.radiowaves.left.and.right").font(.system(size: 56)).foregroundStyle(.tint)
                Text("허브를 집 Wi-Fi 에 연결할게요").font(.title2.bold())
                Text("허브 전원을 꽂고 1분쯤 기다린 뒤 아래 버튼을 누르세요.\n앱이 허브를 찾아 Wi-Fi 목록을 보여 줍니다. 비밀번호만 넣으면 끝이에요.")
                    .multilineTextAlignment(.center).foregroundStyle(.secondary)
                Button { m.start() } label: { Text("허브 찾기").frame(maxWidth: .infinity) }.buttonStyle(.borderedProminent).controlSize(.large)
            case .searching, .connecting, .scanning:
                ProgressView().controlSize(.large)
                Text(stepText).font(.headline)
                Text("폰 블루투스가 켜져 있어야 해요.").font(.caption).foregroundStyle(.secondary)
            case .pickNetwork:
                Text("집 Wi-Fi 를 고르세요").font(.title3.bold())
                List(m.networks, id: \.ssid) { n in
                    HStack {
                        Image(systemName: n.rssi > -60 ? "wifi" : (n.rssi > -75 ? "wifi.exclamationmark" : "wifi.slash")).foregroundStyle(.secondary)
                        Text(ProvisioningModel.ssid(n))
                        Spacer()
                        if ProvisioningModel.ssid(n) == m.chosen { Image(systemName: "checkmark").foregroundStyle(.tint) }
                    }
                    .contentShape(Rectangle()).onTapGesture { m.chosen = ProvisioningModel.ssid(n) }
                }
                .frame(maxHeight: 260)
                if let n = m.networks.first(where: { ProvisioningModel.ssid($0) == m.chosen }), !ProvisioningModel.isOpen(n) {
                    SecureField("'\(m.chosen)' 비밀번호", text: $m.password).textFieldStyle(.roundedBorder).padding(.horizontal)
                }
                Button { m.provision() } label: { Text("연결").frame(maxWidth: .infinity) }.buttonStyle(.borderedProminent).controlSize(.large).padding(.horizontal)
                    .disabled(m.chosen.isEmpty)
            case .provisioning:
                ProgressView().controlSize(.large)
                Text("허브가 '\(m.chosen)' 에 붙는 중… (30초 안에)").font(.headline)
            case .done:
                Image(systemName: "checkmark.circle.fill").font(.system(size: 64)).foregroundStyle(.green)
                Text("연결됐어요!").font(.title2.bold())
                Text("허브가 집 Wi-Fi 에 붙었고, 서버도 스스로 찾습니다. 이제 홈 화면에서 상태를 볼 수 있어요.").multilineTextAlignment(.center).foregroundStyle(.secondary)
                Button { hub.baseURL = "http://groundingsense.local"; dismiss() } label: { Text("홈으로").frame(maxWidth: .infinity) }.buttonStyle(.borderedProminent).controlSize(.large)
            case .failed(let why):
                Image(systemName: "exclamationmark.triangle.fill").font(.system(size: 56)).foregroundStyle(.orange)
                Text(why).multilineTextAlignment(.center)
                Button("다시 시도") { m.reset(); m.start() }.buttonStyle(.borderedProminent)
            }
        }
        .padding()
        .navigationTitle("허브 연결")
        .onDisappear { m.reset() }
    }

    private var stepText: String {
        switch m.step {
        case .searching: return "허브를 찾는 중…"
        case .connecting: return "허브 \(m.deviceName) 에 연결 중…"
        case .scanning: return "주변 Wi-Fi 를 살펴보는 중…"
        default: return ""
        }
    }
}

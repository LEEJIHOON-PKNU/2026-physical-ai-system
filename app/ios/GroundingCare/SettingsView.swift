import SwiftUI

struct SettingsView: View {
    @EnvironmentObject var hub: HubClient
    @EnvironmentObject var care: CareClient
    @State private var url = ""
    @State private var careURL = ""
    @State private var sessionName = "iphone"
    @State private var liveActivity = false
    @State private var newSsid = ""
    @State private var newPass = ""
    @State private var wifiList: [String] = []
    @State private var wifiMsg = ""

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    NavigationLink { ProvisioningView() } label: {
                        Label("새 허브 연결 (Wi-Fi 넣기)", systemImage: "plus.circle.fill")
                    }
                    Text("허브를 처음 켰거나 집 Wi-Fi 가 바뀌었을 때. 앱이 허브를 찾아 Wi-Fi 목록을 보여 주고, 비밀번호만 넣으면 됩니다.").font(.caption).foregroundStyle(.secondary)
                }
                Section("Wi-Fi 바꾸기 (학교·새 집으로 가져가기 전)") {
                    if !wifiList.isEmpty {
                        Picker("주변 Wi-Fi", selection: $newSsid) { Text("직접 입력").tag(""); ForEach(wifiList, id: \.self) { Text($0).tag($0) } }
                    }
                    TextField("Wi-Fi 이름 (대소문자 정확히)", text: $newSsid).autocorrectionDisabled().noAutoCapitalization()
                    SecureField("비밀번호", text: $newPass)
                    HStack {
                        Button("목록 불러오기") { Task { wifiList = await hub.hubWifiList() } }
                        Spacer()
                        Button("허브에 저장·이동") { Task { let ok = await hub.setWifi(ssid: newSsid, pass: newPass); wifiMsg = ok ? "저장됐어요. 허브가 '\(newSsid)'로 옮겨 갑니다. 그 Wi-Fi에서 다시 연결하세요." : "실패: 허브에 닿지 않음" } }
                            .disabled(newSsid.isEmpty)
                    }
                    Text(wifiMsg.isEmpty ? "허브에 연결돼 있을 때 쓰는 방법. 연결이 없으면 '새 허브 연결'(블루투스)로." : wifiMsg).font(.caption).foregroundStyle(.secondary)
                }
                // 케어 사이트가 어디에 떠 있는지. 노트북에서 띄우면 주소가 그때그때 달라져서
                // 앱 안에서 바꿀 수 있어야 한다. 기본값은 배포본이다.
                Section("케어 사이트") {
                    TextField("https://groundingsense.vercel.app", text: $careURL)
                        .autocorrectionDisabled()
                        .noAutoCapitalization()
                        .keyboardType(.URL)
                    Button("이 주소로 바꾸기") {
                        let v = careURL.trimmingCharacters(in: .whitespaces)
                        care.baseURL = v.hasSuffix("/") ? String(v.dropLast()) : v
                    }
                    .disabled(careURL.trimmingCharacters(in: .whitespaces).isEmpty)
                    LabeledContent("지금", value: care.baseURL)
                    Text("홈과 기록 화면이 부르는 곳입니다. 노트북에서 띄운 주소를 그대로 넣으면 됩니다.")
                        .font(.caption).foregroundStyle(.secondary)
                }
                Section("허브") {
                    TextField("http://groundingsense.local", text: $url)
                        .autocorrectionDisabled()
                        .noAutoCapitalization()
                    Button("연결") { hub.baseURL = url }
                    LabeledContent("상태", value: hub.connected ? "연결됨" : "끊김")
                    Text("허브: http://groundingsense.local (자동) · 서버(노트북): http://<IP>:8000").font(.caption).foregroundStyle(.secondary)
                    if let e = hub.lastError { Text(e).font(.caption).foregroundStyle(.secondary) }
                }
                Section("잠금화면 Live Activity") {
                    Toggle("실시간 상태 표시", isOn: $liveActivity)
                        .onChange(of: liveActivity) { _, on in on ? LiveActivityManager.shared.start() : LiveActivityManager.shared.stop() }
                }
                Section("데이터 수집 (라벨 버튼)") {
                    TextField("세션 이름", text: $sessionName)
                    HStack {
                        Button("녹화 시작") { Task { await hub.startRecording(name: sessionName) } }
                        Spacer()
                        Button("중지", role: .destructive) { Task { await hub.stopRecording() } }
                    }
                    LazyVGrid(columns: [GridItem(.adaptive(minimum: 90))]) {
                        ForEach(["empty", "standing", "sitting", "walking", "lying_bed", "lying_floor", "fall"], id: \.self) { l in
                            Button(l) { Task { await hub.label(l) } }.buttonStyle(.bordered)
                        }
                    }
                    Text(hub.state.recording == true ? "REC \(hub.state.session_id ?? "")" : "녹화 중 아님").font(.caption).foregroundStyle(.secondary)
                }
                Section("정보") {
                    LabeledContent("앱", value: "GroundingCare 0.3")
                    LabeledContent("팀", value: "PKNU Grounding")
                }
            }
            .navigationTitle("설정")
            .onAppear { url = hub.baseURL; careURL = care.baseURL }
        }
    }
}


private extension View {
    @ViewBuilder func noAutoCapitalization() -> some View {
        #if os(iOS)
        self.textInputAutocapitalization(.never)
        #else
        self
        #endif
    }
}

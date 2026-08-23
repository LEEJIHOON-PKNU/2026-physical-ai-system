import SwiftUI

struct SettingsView: View {
    @EnvironmentObject var hub: HubClient
    @State private var url = ""
    @State private var sessionName = "iphone"
    @State private var liveActivity = false

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    NavigationLink { ProvisioningView() } label: {
                        Label("새 허브 연결 (Wi-Fi 넣기)", systemImage: "plus.circle.fill")
                    }
                    Text("허브를 처음 켰거나 집 Wi-Fi 가 바뀌었을 때. 앱이 허브를 찾아 Wi-Fi 목록을 보여 주고, 비밀번호만 넣으면 됩니다.").font(.caption).foregroundStyle(.secondary)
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
            .onAppear { url = hub.baseURL }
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

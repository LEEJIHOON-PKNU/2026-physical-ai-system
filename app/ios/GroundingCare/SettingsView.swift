import SwiftUI

struct SettingsView: View {
    @EnvironmentObject var hub: HubClient
    @State private var url = ""
    @State private var sessionName = "iphone"
    @State private var liveActivity = false

    var body: some View {
        NavigationStack {
            Form {
                Section("허브") {
                    TextField("http://groundingsense.local", text: $url)
                        .autocorrectionDisabled()
                        .noAutoCapitalization()
                    Button("연결") { hub.baseURL = url }
                    LabeledContent("상태", value: hub.connected ? "연결됨" : "끊김")
                    Text("ESP 허브(자동 선출): http://groundingsense.local · 랩 스테이션(노트북): http://<IP>:8000").font(.caption).foregroundStyle(.secondary)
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

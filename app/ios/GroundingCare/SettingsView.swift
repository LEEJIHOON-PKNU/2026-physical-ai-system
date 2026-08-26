import SwiftUI

/// 설정. 위쪽은 붙이는 것, 아래 관리자 묶음은 팀이 쓰는 것.
struct SettingsView: View {
    @EnvironmentObject var hub: HubClient

    @State private var url = ""
    @State private var showAdmin = false
    @State private var sessionName = "iphone"
    @State private var newSsid = ""
    @State private var newPass = ""
    @State private var wifiList: [String] = []
    @State private var wifiMsg = ""
    @State private var liveActivity = false
    @StateObject private var finder = Discovery()

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    HStack {
                        LiveDot(on: hub.connected)
                        Text(hub.connected ? "허브에 붙어 있습니다" : "허브에 닿지 않습니다")
                            .font(.system(size: 16, weight: .semibold))
                        Spacer()
                    }
                    TextField("http://groundingsense.local", text: $url)
                        .autocorrectionDisabled().textInputAutocapitalization(.never).keyboardType(.URL)
                    Button("이 주소로 연결") { hub.baseURL = normalize(url) }
                        .disabled(url.trimmingCharacters(in: .whitespaces).isEmpty)

                    Button {
                        Task { await finder.scan() }
                    } label: {
                        HStack {
                            Label(finder.scanning ? "찾는 중…" : "이 Wi-Fi 에서 허브 찾기",
                                  systemImage: "dot.radiowaves.left.and.right")
                            Spacer()
                            if finder.scanning { ProgressView(value: finder.progress).frame(width: 60) }
                        }
                    }
                    .disabled(finder.scanning)

                    ForEach(finder.found) { f in
                        Button {
                            url = f.url
                            hub.baseURL = f.url
                        } label: {
                            HStack {
                                VStack(alignment: .leading, spacing: 2) {
                                    Text(f.url.replacingOccurrences(of: "http://", with: ""))
                                        .foregroundStyle(GS.ink)
                                    Text(f.label).font(.caption).foregroundStyle(GS.sub)
                                }
                                Spacer()
                                if hub.baseURL == f.url {
                                    Image(systemName: "checkmark.circle.fill").foregroundStyle(GS.live)
                                }
                            }
                        }
                    }
                    if !finder.scanning && finder.found.isEmpty && finder.progress > 0 {
                        Text("이 Wi-Fi 에서 허브를 찾지 못했습니다. 노트북이 같은 Wi-Fi 에 있는지 확인해 주세요.")
                            .font(.caption).foregroundStyle(GS.sub)
                    }
                    if let e = hub.lastError { Text(e).font(.caption).foregroundStyle(GS.sub) }
                } header: {
                    Text("허브 주소")
                } footer: {
                    Text("데이터를 모을 때와 같은 곳입니다. 노트북에서 랩 스테이션을 띄웠다면 http://<노트북 IP>:8000 입니다.")
                }

                Section("잠금화면") {
                    Toggle("실시간 상태 표시 (Live Activity)", isOn: $liveActivity)
                        .onChange(of: liveActivity) { _, on in
                            on ? LiveActivityManager.shared.start() : LiveActivityManager.shared.stop()
                        }
                }

                Section {
                    Toggle("관리자 기능 보기", isOn: $showAdmin.animation())
                } footer: {
                    Text("허브 Wi-Fi 넣기와 데이터 수집처럼 팀이 쓰는 것들입니다.")
                }

                if showAdmin {
                    Section {
                        NavigationLink { ProvisioningView() } label: {
                            Label("새 허브 연결 (Wi-Fi 넣기)", systemImage: "plus.circle.fill")
                        }
                    } header: { Text("관리자 · 허브 처음 켤 때") } footer: {
                        Text("블루투스로 허브를 찾아 Wi-Fi 목록을 보여 주고, 비밀번호만 넣으면 됩니다.")
                    }

                    Section("관리자 · Wi-Fi 바꾸기") {
                        if !wifiList.isEmpty {
                            Picker("주변 Wi-Fi", selection: $newSsid) {
                                Text("직접 입력").tag("")
                                ForEach(wifiList, id: \.self) { Text($0).tag($0) }
                            }
                        }
                        TextField("Wi-Fi 이름 (대소문자 정확히)", text: $newSsid)
                            .autocorrectionDisabled().textInputAutocapitalization(.never)
                        SecureField("비밀번호", text: $newPass)
                        HStack {
                            Button("목록 불러오기") { Task { wifiList = await hub.hubWifiList() } }
                            Spacer()
                            Button("허브에 저장·이동") {
                                Task {
                                    let ok = await hub.setWifi(ssid: newSsid, pass: newPass)
                                    wifiMsg = ok ? "저장됐어요. 허브가 '\(newSsid)' 로 옮겨 갑니다."
                                                 : "실패: 허브에 닿지 않음"
                                }
                            }
                            .disabled(newSsid.isEmpty)
                        }
                        if !wifiMsg.isEmpty { Text(wifiMsg).font(.caption).foregroundStyle(GS.sub) }
                    }

                    Section("관리자 · 데이터 수집") {
                        TextField("세션 이름", text: $sessionName)
                        HStack {
                            Button("녹화 시작") { Task { await hub.startRecording(name: sessionName) } }
                            Spacer()
                            Button("중지", role: .destructive) { Task { await hub.stopRecording() } }
                        }
                        LazyVGrid(columns: [GridItem(.adaptive(minimum: 92))], spacing: 8) {
                            ForEach(["empty", "still", "walk", "run", "sit", "lie", "fall"], id: \.self) { l in
                                Button(l) { Task { await hub.label(l) } }.buttonStyle(.bordered)
                            }
                        }
                        Text(hub.state.recording == true ? "녹화 중 \(hub.state.session_id ?? "")" : "녹화 중 아님")
                            .font(.caption).foregroundStyle(GS.sub)
                    }
                }

                Section("정보") {
                    LabeledContent("앱", value: "GroundingSense 1.0")
                    LabeledContent("팀", value: "PKNU Grounding")
                    Text("카메라도 마이크도 쓰지 않습니다. Wi-Fi 신호의 흔들림과 레이더만 봅니다.")
                        .font(.caption).foregroundStyle(GS.sub)
                }
            }
            .navigationTitle("설정")
            .onAppear { url = hub.baseURL }
        }
    }

    private func normalize(_ s: String) -> String {
        var v = s.trimmingCharacters(in: .whitespaces)
        if !v.hasPrefix("http://") && !v.hasPrefix("https://") { v = "http://" + v }
        while v.hasSuffix("/") { v.removeLast() }
        return v
    }
}

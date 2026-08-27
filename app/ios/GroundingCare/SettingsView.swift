import SwiftUI

/// 설정. 위쪽은 붙이는 것, 아래 관리자 묶음은 팀이 쓰는 것.
struct SettingsView: View {
    @EnvironmentObject var feed: Feed
    @EnvironmentObject var hub: HubClient

    @State private var url = ""
    @State private var showAdmin = Dev.showAdmin
    @State private var openDevice = false
    @State private var openLive = false
    @State private var sessionName = "iphone"
    @State private var newSsid = ""
    @State private var newPass = ""
    @State private var wifiList: [String] = []
    @State private var wifiMsg = ""
    @State private var liveActivity = LiveActivityManager.shared.running
    @AppStorage("hideConnectSheet") private var hideConnect = false
    @AppStorage("alarmSound") private var alarmSound = true
    @ObservedObject private var siren = Siren.shared
    @State private var showConnect = false

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    HStack {
                        LiveDot(on: feed.connected)
                        Text(feed.connected ? "연결되어 있어요" : "연결되지 않았어요")
                            .font(.system(size: 16, weight: .semibold))
                        Spacer()
                    }
                    if !feed.source.isEmpty {
                        Text(feed.isService ? "집 밖에서도 보입니다" : "같은 인터넷에 있을 때만 보입니다")
                            .font(.caption).foregroundStyle(feed.isService ? GS.live : .orange)
                    }
                                    } header: {
                    Text("연결")
                } footer: {
                    Text("연결 링크를 넣으면 집 밖에 계셔도 보입니다. 집 안에서 센서를 직접 찾은 경우에는 같은 인터넷에 있을 때만 보입니다.")
                }

                Section {
                    Button {
                        showConnect = true
                    } label: {
                        Label("센서 연결 화면 열기", systemImage: "sparkles")
                    }
                } footer: {
                    Text("처음 열 때 나오던 화면입니다. 센서를 바꿨거나 인터넷이 달라졌을 때 다시 여세요.")
                }

                Section {
                    Toggle("낙상 때 경보음 울리기", isOn: $alarmSound)
                        .onChange(of: alarmSound) { _, on in if !on { Siren.shared.stop() } }
                    Button {
                        if siren.ringing { Siren.shared.stop() }
                        else { Siren.shared.start(seconds: 4, force: true) }
                    } label: {
                        Label(siren.ringing ? "그만 듣기" : "경보음 들어 보기", systemImage: "speaker.wave.3.fill")
                    }
                } header: {
                    Text("비상 알림")
                } footer: {
                    Text("낙상일 때는 폰이 무음이어도 경보음과 진동으로 알립니다. 끄면 화면과 알림만 조용히 뜹니다.")
                }

                Section {
                    Toggle("잠금화면에 상태 띄우기", isOn: $liveActivity)
                        .onChange(of: liveActivity) { _, on in
                            if on { LiveActivityManager.shared.apply(kind: feed.room.kind.rawValue, home: feed.room.home) }
                            else { LiveActivityManager.shared.stop() }
                        }
                    NavigationLink(isActive: $openLive) { LivePreviewView() } label: {
                        Label("잠금화면에 어떻게 보이는지", systemImage: "lock.iphone")
                    }
                } header: {
                    Text("잠금화면")
                } footer: {
                    Text("폰을 켜지 않아도 잠금화면에서 바로 보입니다.")
                }

                Section {
                    Toggle("설치·점검 화면 보기", isOn: $showAdmin.animation())
                } footer: {
                    Text("센서를 처음 설치하거나 점검할 때만 켜세요. 평소에는 꺼 두면 됩니다.")
                }

                if showAdmin {
                    Section {
                        NavigationLink { ProvisioningView() } label: {
                            Label("새 허브 연결 (Wi-Fi 넣기)", systemImage: "plus.circle.fill")
                        }
                    } header: { Text("설치 · 센서 처음 켤 때") } footer: {
                        Text("블루투스로 허브를 찾아 Wi-Fi 목록을 보여 주고, 비밀번호만 넣으면 됩니다.")
                    }

                    Section("설치 · 센서 화면") {
                        NavigationLink(isActive: $openDevice) { DeviceView() } label: {
                            Label("센서 자세히 보기", systemImage: "antenna.radiowaves.left.and.right")
                        }
                        TextField("http://192.168.0.5:8000", text: $url)
                            .autocorrectionDisabled().textInputAutocapitalization(.never).keyboardType(.URL)
                        Button("이 주소로 연결") { hub.baseURL = normalize(url) }
                            .disabled(url.trimmingCharacters(in: .whitespaces).isEmpty)
                    }

                    Section("설치 · Wi-Fi 바꾸기") {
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

                    Section("설치 · 데이터 수집") {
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
            .sheet(isPresented: $showConnect) { ConnectSheet() }
            .onAppear { url = hub.baseURL }
            .task {
                if Dev.screen == "device" { showAdmin = true; openDevice = true }
                if Dev.screen == "live" { openLive = true }
            }
        }
    }

    private func normalize(_ s: String) -> String {
        var v = s.trimmingCharacters(in: .whitespaces)
        if !v.hasPrefix("http://") && !v.hasPrefix("https://") { v = "http://" + v }
        while v.hasSuffix("/") { v.removeLast() }
        return v
    }
}

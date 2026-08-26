import SwiftUI

/// 앱의 첫 화면. 상태 세 가지와 긴급 신고 버튼만 크게 둔다.
struct CareHomeView: View {
    @EnvironmentObject var care: CareClient
    @State private var showEmergency = false
    @State private var note = ""
    @State private var report: CareReport?

    var body: some View {
        NavigationStack {
            Group {
                if care.signedIn {
                    content
                } else {
                    CareLoginView()
                }
            }
            .navigationTitle(care.signedIn ? (care.profile?.member.home_name ?? "우리 집") : "GroundingSense")
            .navigationDestination(item: $report) { CareReportView(report: $0) }
        }
    }

    private var status: CareStatus { care.status?.status ?? .unknown }

    private var content: some View {
        ScrollView {
            VStack(spacing: 16) {
                if let a = care.status?.alert, status == .fall_risk {
                    FallBanner(alert: a)
                }

                CareStatusCard(status: status, payload: care.status)

                Button {
                    showEmergency = true
                } label: {
                    VStack(spacing: 4) {
                        Text("긴급 신고").font(.system(size: 26, weight: .black))
                        Text("주소와 연락처가 함께 전달됩니다").font(.footnote).opacity(0.9)
                    }
                    .frame(maxWidth: .infinity).padding(.vertical, 22)
                    .background(Color.red).foregroundStyle(.white)
                    .clipShape(RoundedRectangle(cornerRadius: 22))
                }
                .buttonStyle(.plain)

                LockScreenNotice()

                if let p = care.profile {
                    InfoCard(profile: p)
                }
            }
            .padding()
        }
        .refreshable { await care.refresh() }
        .sheet(isPresented: $showEmergency) { emergencySheet }
    }

    private var emergencySheet: some View {
        NavigationStack {
            Form {
                Section("이 내용으로 신고서를 만듭니다") {
                    LabeledContent("이름", value: care.profile?.member.name ?? "-")
                    LabeledContent("연락처", value: care.profile?.member.phone ?? "-")
                    LabeledContent("주소", value: care.profile?.member.fullAddress ?? "-")
                    LabeledContent("보호자", value: "\(care.profile?.guardians.count ?? 0)명에게 알림")
                }
                Section("지금 상황 (선택)") {
                    TextField("예: 화장실에서 넘어졌습니다", text: $note)
                }
                Section {
                    Button {
                        Task {
                            if let r = await care.emergency(note: note) {
                                showEmergency = false; note = ""; report = r
                            }
                        }
                    } label: {
                        Text(care.busy ? "만드는 중…" : "신고서 만들기")
                            .frame(maxWidth: .infinity).font(.headline)
                    }
                    .disabled(care.busy)
                    .foregroundStyle(.red)
                }
            }
            .navigationTitle("긴급 신고")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .cancellationAction) { Button("취소") { showEmergency = false } } }
        }
    }
}

private struct CareStatusCard: View {
    let status: CareStatus
    let payload: CareStatusPayload?

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            HStack {
                Label(payload?.online == true ? "센서 연결됨" : "센서 끊김",
                      systemImage: payload?.online == true ? "dot.radiowaves.left.and.right" : "wifi.slash")
                    .font(.footnote.bold())
                Spacer()
            }
            .opacity(0.9)

            HStack(spacing: 14) {
                Image(systemName: status.symbol).font(.system(size: 50, weight: .semibold))
                VStack(alignment: .leading, spacing: 4) {
                    Text(status.label).font(.system(size: 40, weight: .black))
                    Text(status.hint).font(.callout).opacity(0.95)
                }
            }

            if let p = payload, p.since > 0 {
                Text("\(clock(p.since)) 부터 · 마지막 확인 \(clock(p.updated))")
                    .font(.footnote).opacity(0.85)
            }

            Text("보이는 것은 이 세 가지뿐입니다. 무엇을 하고 있었는지는 저장하지 않습니다.")
                .font(.caption).opacity(0.8)
        }
        .padding(20).frame(maxWidth: .infinity, alignment: .leading)
        .background(colour).foregroundStyle(.white)
        .clipShape(RoundedRectangle(cornerRadius: 24))
    }

    private var colour: Color {
        switch status {
        case .active: return Color(red: 0.05, green: 0.55, blue: 0.36)
        case .away: return Color(white: 0.35)
        case .fall_risk: return Color(red: 0.79, green: 0.15, blue: 0.13)
        case .unknown: return Color(red: 0.70, green: 0.47, blue: 0.05)
        }
    }

    private func clock(_ t: Double) -> String {
        guard t > 0 else { return "—" }
        let f = DateFormatter(); f.dateFormat = "HH:mm"
        return f.string(from: Date(timeIntervalSince1970: t))
    }
}

private struct FallBanner: View {
    @EnvironmentObject var care: CareClient
    let alert: CareAlertRef

    var body: some View {
        VStack(spacing: 12) {
            Text("낙상 위험").font(.system(size: 30, weight: .black))
            Text(alert.message).font(.callout).multilineTextAlignment(.center)
            if alert.status == "pending" {
                Text("\(alert.remain_s)초 뒤 자동으로 신고서를 만듭니다")
                    .font(.headline).monospacedDigit()
            } else {
                Text("신고서가 만들어졌습니다").font(.headline)
            }
            Link(destination: URL(string: "tel://119")!) {
                Text("119 전화 걸기").font(.title3.bold())
                    .frame(maxWidth: .infinity).padding(.vertical, 14)
                    .background(.white).foregroundStyle(.red)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
            }
            Button("괜찮습니다 (신고 취소)") { Task { await care.ack(alert.id) } }
                .font(.headline).frame(maxWidth: .infinity).padding(.vertical, 12)
                .background(.black.opacity(0.25)).foregroundStyle(.white)
                .clipShape(RoundedRectangle(cornerRadius: 14))
        }
        .padding(20).frame(maxWidth: .infinity)
        .background(Color.red).foregroundStyle(.white)
        .clipShape(RoundedRectangle(cornerRadius: 24))
    }
}

private struct LockScreenNotice: View {
    @EnvironmentObject var care: CareClient
    @State private var hidden = UserDefaults.standard.bool(forKey: "hidePwaNotice")

    var body: some View {
        if hidden { EmptyView() } else {
            VStack(alignment: .leading, spacing: 8) {
                Label("화면이 꺼져 있을 때도 경보를 받으려면", systemImage: "bell.badge")
                    .font(.headline)
                Text("사파리로 \(care.baseURL) 을 열고 공유 버튼 → 홈 화면에 추가를 누르세요. 그렇게 설치한 앱은 앱을 닫아도 잠금화면에 경보가 뜹니다.")
                    .font(.callout).foregroundStyle(.secondary)
                HStack {
                    Link("사파리로 열기", destination: URL(string: care.baseURL)!)
                    Spacer()
                    Button("다시 보지 않기") {
                        hidden = true; UserDefaults.standard.set(true, forKey: "hidePwaNotice")
                    }
                    .foregroundStyle(.secondary)
                }
                .font(.callout)
            }
            .padding().frame(maxWidth: .infinity, alignment: .leading)
            .background(Color(.secondarySystemBackground))
            .clipShape(RoundedRectangle(cornerRadius: 16))
        }
    }
}

private struct InfoCard: View {
    let profile: CareProfile

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("등록된 정보").font(.headline)
            LabeledContent("이름", value: profile.member.name)
            LabeledContent("주소", value: profile.member.fullAddress.isEmpty ? "없음" : profile.member.fullAddress)
            LabeledContent("보호자", value: profile.guardians.isEmpty ? "없음" : profile.guardians.map(\.name).joined(separator: ", "))
            LabeledContent("자동 신고", value: "\(profile.settings.auto_report_s)초 뒤")
            ForEach(profile.hubs, id: \.key) { h in
                LabeledContent(h.name, value: h.last_seen > 0 ? "노드 \(h.nodes)대" : "연결 전")
            }
            Text("고치려면 사이트의 내 정보 화면에서 바꾸세요.").font(.caption).foregroundStyle(.secondary)
        }
        .font(.callout)
        .padding().frame(maxWidth: .infinity, alignment: .leading)
        .background(Color(.secondarySystemBackground))
        .clipShape(RoundedRectangle(cornerRadius: 16))
    }
}

struct CareLoginView: View {
    @EnvironmentObject var care: CareClient
    @State private var phone = ""
    @State private var password = ""

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                Text("카메라 없이\n집을 지킵니다")
                    .font(.system(size: 32, weight: .black))
                Text("가입할 때 넣은 휴대폰 번호로 들어옵니다. 아직 가입하지 않았다면 사파리에서 먼저 가입해 주세요.")
                    .font(.callout).foregroundStyle(.secondary)

                TextField("휴대폰 번호", text: $phone)
                    .keyboardType(.numberPad).textContentType(.username)
                    .padding().background(Color(.secondarySystemBackground)).clipShape(RoundedRectangle(cornerRadius: 12))
                SecureField("비밀번호", text: $password)
                    .textContentType(.password)
                    .padding().background(Color(.secondarySystemBackground)).clipShape(RoundedRectangle(cornerRadius: 12))

                if let e = care.lastError {
                    Text(e).font(.callout).foregroundStyle(.red)
                }

                Button {
                    Task { _ = await care.login(phone: phone, password: password) }
                } label: {
                    Text(care.busy ? "들어가는 중…" : "로그인")
                        .font(.headline).frame(maxWidth: .infinity).padding(.vertical, 14)
                        .background(Color.accentColor).foregroundStyle(.white)
                        .clipShape(RoundedRectangle(cornerRadius: 14))
                }
                .disabled(care.busy)

                Link("사파리에서 가입하기", destination: URL(string: care.baseURL + "/signup")!)
                    .font(.callout)
            }
            .padding()
        }
    }
}

struct CareReportView: View {
    let report: CareReport

    var body: some View {
        ScrollView {
            VStack(spacing: 16) {
                Link(destination: URL(string: "tel://119")!) {
                    Text("119 전화 걸기").font(.system(size: 24, weight: .black))
                        .frame(maxWidth: .infinity).padding(.vertical, 20)
                        .background(Color.red).foregroundStyle(.white)
                        .clipShape(RoundedRectangle(cornerRadius: 20))
                }
                Text(report.body ?? "")
                    .font(.system(size: 17)).lineSpacing(7)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding().background(Color(.secondarySystemBackground))
                    .clipShape(RoundedRectangle(cornerRadius: 16))
                    .textSelection(.enabled)
                Text("119 접수는 사람이 눌러야 합니다. 필요한 내용은 위에 다 채워 두었으니 그대로 읽어 주시면 됩니다.")
                    .font(.caption).foregroundStyle(.secondary)
            }
            .padding()
        }
        .navigationTitle(report.mode == "auto" ? "자동 신고서" : "긴급 신고서")
        .navigationBarTitleDisplayMode(.inline)
    }
}

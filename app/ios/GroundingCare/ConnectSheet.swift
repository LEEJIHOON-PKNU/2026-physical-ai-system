import SwiftUI
import UIKit

/// 앱을 열면 뜨는 연결 화면.
///
/// 주소는 앱에 박혀 있다. 사용자가 칠 것도 붙여 넣을 것도 없다.
/// 열리자마자 스스로 붙고, 어디까지 갔는지 세 단계로 보여 준다.
/// 잘 안 될 때만 아래에서 주소를 고칠 수 있다.
struct ConnectSheet: View {
    @EnvironmentObject var feed: Feed
    @Environment(\.dismiss) private var dismiss
    @StateObject private var finder = Discovery()
    @AppStorage("hideConnectSheet") private var hideForever = false
    @AppStorage("alwaysShowConnect") private var alwaysShow = true
    @AppStorage("serviceBase") private var serviceBase = ""

    @State private var step = 0            // 0 아직, 1 찾는 중, 2 연결 중, 3 확인, 9 실패
    @State private var typed = ""
    @State private var showManual = false

    private var done: Bool { step == 3 }
    private var failed: Bool { step == 9 }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 24) {
                    Badge(done: done, failed: failed)
                        .padding(.top, 10)

                    VStack(spacing: 10) {
                        Text(title)
                            .font(.system(size: 30, weight: .black)).foregroundStyle(GS.ink)
                            .multilineTextAlignment(.center)
                            .animation(.none, value: step)
                        Text(subtitle)
                            .font(.system(size: 18)).foregroundStyle(GS.sub)
                            .multilineTextAlignment(.center)
                            .fixedSize(horizontal: false, vertical: true)
                    }

                    VStack(spacing: 0) {
                        Step(n: 1, text: "연결할 곳 찾기", state: state(of: 1))
                        Line()
                        Step(n: 2, text: "연결하는 중", state: state(of: 2))
                        Line()
                        Step(n: 3, text: "값 받아 오기", state: state(of: 3))
                    }
                    .padding(20)
                    .background(GS.card, in: RoundedRectangle(cornerRadius: 22, style: .continuous))
                    .overlay(RoundedRectangle(cornerRadius: 22, style: .continuous).stroke(GS.hair, lineWidth: 1))

                    if done {
                        Button { dismiss() } label: {
                            Text("시작하기")
                                .font(.system(size: 24, weight: .black))
                                .frame(maxWidth: .infinity).padding(.vertical, 20)
                                .background(GS.accent, in: RoundedRectangle(cornerRadius: 22, style: .continuous))
                                .foregroundStyle(.white)
                        }
                        .buttonStyle(.plain)
                    } else if failed {
                        Button { Task { await run() } } label: {
                            Text("다시 시도")
                                .font(.system(size: 22, weight: .black))
                                .frame(maxWidth: .infinity).padding(.vertical, 18)
                                .background(GS.accent, in: RoundedRectangle(cornerRadius: 22, style: .continuous))
                                .foregroundStyle(.white)
                        }
                        .buttonStyle(.plain)
                    }

                    // 잘 안 될 때만 편다. 평소에는 보이지 않는다.
                    DisclosureGroup(isExpanded: $showManual.animation()) {
                        VStack(spacing: 12) {
                            TextField("링크 또는 코드", text: $typed)
                                .autocorrectionDisabled().textInputAutocapitalization(.never).keyboardType(.URL)
                                .font(.system(size: 17, design: .rounded))
                                .padding(14)
                                .background(GS.card, in: RoundedRectangle(cornerRadius: 14))
                                .overlay(RoundedRectangle(cornerRadius: 14).stroke(GS.hair, lineWidth: 1))
                            HStack(spacing: 10) {
                                Button("붙여넣기") { if let s = UIPasteboard.general.string { typed = s } }
                                Spacer()
                                Button("이 주소로 연결") { apply(typed) }
                                    .font(.system(size: 17, weight: .bold))
                                    .disabled(typed.trimmingCharacters(in: .whitespaces).isEmpty)
                            }
                            Divider().overlay(GS.hair)
                            Button {
                                Task {
                                    await finder.scan()
                                    if let f = finder.found.first { apply(f.url) }
                                }
                            } label: {
                                HStack(spacing: 8) {
                                    if finder.scanning { ProgressView() }
                                    Text(finder.scanning ? "찾는 중이에요…" : "집 안에서 센서 직접 찾기")
                                }
                                .font(.system(size: 16, weight: .semibold))
                            }
                            .disabled(finder.scanning)
                            if !finder.note.isEmpty {
                                Text(finder.note).font(.system(size: 14)).foregroundStyle(GS.sub)
                                    .fixedSize(horizontal: false, vertical: true)
                            }
                        }
                        .padding(.top, 10)
                    } label: {
                        Text("주소 바꾸기").font(.system(size: 16, weight: .semibold)).foregroundStyle(GS.sub)
                    }

                    Spacer(minLength: 4)

                    Toggle(isOn: $alwaysShow) {
                        Text("앱 열 때마다 이 화면 보기").font(.system(size: 16)).foregroundStyle(GS.sub)
                    }
                    .tint(GS.accent)

                    Button {
                        alwaysShow = false
                        hideForever = true
                        dismiss()
                    } label: {
                        Text("다시 보지 않기")
                            .font(.system(size: 17, weight: .semibold)).foregroundStyle(GS.sub)
                            .frame(maxWidth: .infinity).padding(.vertical, 12)
                    }
                    .buttonStyle(.plain)
                }
                .padding(22)
            }
            .background(GS.bg)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("나중에") { dismiss() }.foregroundStyle(GS.sub)
                }
            }
            .onAppear { if typed.isEmpty { typed = feed.source } }
            .task { await run() }
        }
    }

    // MARK: - 단계

    private func state(of n: Int) -> ConnectStepState {
        if failed { return n == 1 ? .ok : (n == 2 ? .failed : .waiting) }
        if step > n { return .ok }
        if step == n { return .running }
        return .waiting
    }

    private var title: String {
        switch step {
        case 3: return "연결됐어요"
        case 9: return "연결하지 못했어요"
        default: return "연결하는 중이에요"
        }
    }
    private var subtitle: String {
        switch step {
        case 3: return "이제 어디에 계셔도 집 안이 어떤지 보입니다."
        case 9: return "인터넷이 켜져 있는지 확인하고 다시 눌러 주세요."
        default: return "잠시만 기다려 주세요.\n따로 하실 것은 없습니다."
        }
    }

    /// 실제로 하는 일을 단계로 보여 준다. 보여 주기 위한 가짜 지연은 넣지 않되,
    /// 단계가 눈에 남도록 아주 짧게만 머문다.
    private func run() async {
        step = 1
        try? await Task.sleep(for: .milliseconds(500))
        guard !feed.source.isEmpty else { step = 9; showManual = true; return }

        step = 2
        await feed.poll()
        if !feed.connected {
            try? await Task.sleep(for: .milliseconds(700))
            await feed.poll()                      // 한 번 더. 첫 요청이 깨어나는 데 걸릴 때가 있다.
        }
        guard feed.connected else {
            try? await Task.sleep(for: .milliseconds(300))
            step = 9; showManual = true; return
        }

        step = 3
    }

    private func apply(_ raw: String) {
        let v = Feed.normalize(raw, serviceBase: serviceBase.isEmpty ? nil : serviceBase)
        guard !v.isEmpty else { return }
        if let r = v.range(of: "/api/room") { serviceBase = String(v[v.startIndex..<r.lowerBound]) }
        feed.source = v
        Task { await run() }
    }
}

// MARK: - 조각

private struct Badge: View {
    let done: Bool
    let failed: Bool
    @State private var spin = false

    var body: some View {
        ZStack {
            Circle().fill(color.opacity(0.10)).frame(width: 120, height: 120)
            if done {
                Image(systemName: "checkmark").font(.system(size: 52, weight: .bold)).foregroundStyle(GS.live)
            } else if failed {
                Image(systemName: "exclamationmark").font(.system(size: 52, weight: .bold)).foregroundStyle(.orange)
            } else {
                Circle()
                    .trim(from: 0, to: 0.28)
                    .stroke(GS.accent, style: StrokeStyle(lineWidth: 6, lineCap: .round))
                    .frame(width: 84, height: 84)
                    .rotationEffect(.degrees(spin ? 360 : 0))
                    .animation(.linear(duration: 1.0).repeatForever(autoreverses: false), value: spin)
                    .onAppear { spin = true }
                Image(systemName: "house.fill").font(.system(size: 32)).foregroundStyle(GS.accent.opacity(0.7))
            }
        }
        .animation(.easeInOut(duration: 0.3), value: done)
    }

    private var color: Color { done ? GS.live : (failed ? .orange : GS.accent) }
}

private struct Step: View {
    let n: Int
    let text: String
    let state: ConnectStepState

    var body: some View {
        HStack(spacing: 14) {
            ZStack {
                Circle().fill(fill).frame(width: 30, height: 30)
                switch state {
                case .ok: Image(systemName: "checkmark").font(.system(size: 15, weight: .black)).foregroundStyle(.white)
                case .running: ProgressView().scaleEffect(0.7).tint(.white)
                case .failed: Image(systemName: "xmark").font(.system(size: 14, weight: .black)).foregroundStyle(.white)
                case .waiting: Text("\(n)").font(.system(size: 14, weight: .bold)).foregroundStyle(GS.sub)
                }
            }
            Text(text)
                .font(.system(size: 18, weight: state == .waiting ? .regular : .bold))
                .foregroundStyle(state == .waiting ? GS.sub : GS.ink)
            Spacer()
        }
        .padding(.vertical, 10)
        .animation(.easeInOut(duration: 0.25), value: state)
    }

    private var fill: Color {
        switch state {
        case .ok: return GS.live
        case .running: return GS.accent
        case .failed: return .orange
        case .waiting: return GS.hair
        }
    }
}

private struct Line: View {
    var body: some View {
        HStack { Rectangle().fill(GS.hair).frame(width: 2, height: 14).padding(.leading, 14); Spacer() }
    }
}

/// Step 이 쓰는 상태. ConnectSheet 안의 private enum 을 밖에서도 쓰려고 따로 둔다.
enum ConnectStepState { case waiting, running, ok, failed }

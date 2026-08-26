import SwiftUI
import UIKit

/// 연결 화면. 앱을 처음 열면 뜬다.
///
/// 기본은 **연결 링크 하나**다. 이걸 넣으면 집 밖에 있어도, 다른 통신망이어도 보인다.
/// 같은 집 안에 있을 때만 쓰는 두 번째 길(센서 직접 찾기)은 아래에 접어 둔다.
struct ConnectSheet: View {
    @EnvironmentObject var feed: Feed
    @Environment(\.dismiss) private var dismiss
    @StateObject private var finder = Discovery()
    @AppStorage("hideConnectSheet") private var hideForever = false
    @AppStorage("serviceBase") private var serviceBase = ""
    @AppStorage("alwaysShowConnect") private var alwaysShow = true
    @State private var typed = ""
    @State private var showLocal = false

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 22) {
                    ZStack {
                        Circle().fill((feed.connected ? GS.live : GS.accent).opacity(0.10))
                            .frame(width: 116, height: 116)
                        Image(systemName: feed.connected ? "checkmark" : "link")
                            .font(.system(size: 48, weight: .semibold))
                            .foregroundStyle(feed.connected ? GS.live : GS.accent)
                    }
                    .padding(.top, 8)

                    VStack(spacing: 10) {
                        Text(feed.connected ? "연결됐어요" : "연결 링크를 넣어 주세요")
                            .font(.system(size: 30, weight: .black)).foregroundStyle(GS.ink)
                            .multilineTextAlignment(.center)
                        Text(feed.connected
                             ? "이제 어디에 계셔도 집 안이 어떤지 보입니다."
                             : "받으신 링크나 코드를 아래에 넣으면 끝입니다.\n한 번만 하면 됩니다.")
                            .font(.system(size: 18)).foregroundStyle(GS.sub)
                            .multilineTextAlignment(.center)
                            .fixedSize(horizontal: false, vertical: true)
                    }

                    if feed.connected {
                        Button {
                            dismiss()
                        } label: {
                            Text("시작하기")
                                .font(.system(size: 24, weight: .black))
                                .frame(maxWidth: .infinity).padding(.vertical, 20)
                                .background(GS.accent, in: RoundedRectangle(cornerRadius: 22, style: .continuous))
                                .foregroundStyle(.white)
                        }
                        .buttonStyle(.plain)
                    } else {
                        VStack(spacing: 12) {
                            TextField("링크 또는 코드", text: $typed)
                                .autocorrectionDisabled().textInputAutocapitalization(.never).keyboardType(.URL)
                                .font(.system(size: 19, design: .rounded))
                                .multilineTextAlignment(.center)
                                .padding(18)
                                .background(GS.card, in: RoundedRectangle(cornerRadius: 18))
                                .overlay(RoundedRectangle(cornerRadius: 18).stroke(GS.hair, lineWidth: 1))

                            HStack(spacing: 10) {
                                Button {
                                    if let s = UIPasteboard.general.string { typed = s }
                                } label: {
                                    Text("붙여넣기").font(.system(size: 18, weight: .bold))
                                        .frame(maxWidth: .infinity).padding(.vertical, 16)
                                        .background(GS.card, in: RoundedRectangle(cornerRadius: 18))
                                        .overlay(RoundedRectangle(cornerRadius: 18).stroke(GS.hair, lineWidth: 1))
                                        .foregroundStyle(GS.ink)
                                }
                                Button {
                                    apply(typed)
                                } label: {
                                    Text("연결하기").font(.system(size: 18, weight: .black))
                                        .frame(maxWidth: .infinity).padding(.vertical, 16)
                                        .background(GS.accent, in: RoundedRectangle(cornerRadius: 18))
                                        .foregroundStyle(.white)
                                }
                                .disabled(typed.trimmingCharacters(in: .whitespaces).isEmpty)
                            }
                            .buttonStyle(.plain)
                        }
                    }

                    if !feed.connected {
                        DisclosureGroup(isExpanded: $showLocal.animation()) {
                            VStack(spacing: 12) {
                                Text("지금 집 안에 계시다면, 링크 없이 바로 찾을 수도 있어요.")
                                    .font(.system(size: 15)).foregroundStyle(GS.sub)
                                    .multilineTextAlignment(.center)
                                    .fixedSize(horizontal: false, vertical: true)
                                Button {
                                    Task { await finder.scan() }
                                } label: {
                                    HStack(spacing: 8) {
                                        if finder.scanning { ProgressView() }
                                        Text(finder.scanning ? "찾는 중이에요…" : "집 안에서 센서 찾기")
                                            .font(.system(size: 18, weight: .bold))
                                    }
                                    .frame(maxWidth: .infinity).padding(.vertical, 15)
                                    .background(GS.card, in: RoundedRectangle(cornerRadius: 18))
                                    .overlay(RoundedRectangle(cornerRadius: 18).stroke(GS.hair, lineWidth: 1))
                                    .foregroundStyle(GS.ink)
                                }
                                .buttonStyle(.plain)
                                .disabled(finder.scanning)

                                ForEach(finder.found) { f in
                                    Button { apply(f.url) } label: {
                                        HStack(spacing: 12) {
                                            Image(systemName: "sensor.fill").foregroundStyle(GS.accent)
                                            VStack(alignment: .leading, spacing: 2) {
                                                Text("우리 집 센서").font(.system(size: 17, weight: .bold))
                                                    .foregroundStyle(GS.ink)
                                                Text(f.label).font(.system(size: 14)).foregroundStyle(GS.sub)
                                            }
                                            Spacer()
                                            Image(systemName: "chevron.right").foregroundStyle(GS.sub.opacity(0.5))
                                        }
                                        .padding(15)
                                        .background(GS.card, in: RoundedRectangle(cornerRadius: 18))
                                        .overlay(RoundedRectangle(cornerRadius: 18).stroke(GS.hair, lineWidth: 1))
                                    }
                                    .buttonStyle(.plain)
                                }

                                if !finder.note.isEmpty {
                                    Text(finder.note).font(.system(size: 14)).foregroundStyle(GS.sub)
                                        .multilineTextAlignment(.center)
                                        .fixedSize(horizontal: false, vertical: true)
                                }
                            }
                            .padding(.top, 10)
                        } label: {
                            Text("집 안에 계신가요?")
                                .font(.system(size: 17, weight: .semibold)).foregroundStyle(GS.sub)
                        }
                    }

                    if feed.connected {
                        DisclosureGroup {
                            VStack(spacing: 10) {
                                TextField("링크 또는 코드", text: $typed)
                                    .autocorrectionDisabled().textInputAutocapitalization(.never).keyboardType(.URL)
                                    .font(.system(size: 17, design: .rounded))
                                    .padding(14)
                                    .background(GS.card, in: RoundedRectangle(cornerRadius: 14))
                                    .overlay(RoundedRectangle(cornerRadius: 14).stroke(GS.hair, lineWidth: 1))
                                HStack(spacing: 10) {
                                    Button("붙여넣기") { if let s = UIPasteboard.general.string { typed = s } }
                                    Spacer()
                                    Button("이 주소로 바꾸기") { apply(typed) }
                                        .font(.system(size: 17, weight: .bold))
                                }
                            }
                            .padding(.top, 8)
                        } label: {
                            Text("주소 바꾸기").font(.system(size: 16, weight: .semibold)).foregroundStyle(GS.sub)
                        }
                    }

                    Spacer(minLength: 8)

                    Toggle(isOn: $alwaysShow) {
                        Text("앱 열 때마다 이 화면 보기")
                            .font(.system(size: 16)).foregroundStyle(GS.sub)
                    }
                    .tint(GS.accent)

                    Button {
                        alwaysShow = false
                        hideForever = true
                        dismiss()
                    } label: {
                        Text("다시 보지 않기")
                            .font(.system(size: 17, weight: .semibold)).foregroundStyle(GS.sub)
                            .frame(maxWidth: .infinity).padding(.vertical, 14)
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
        }
    }

    private func apply(_ raw: String) {
        let v = Feed.normalize(raw, serviceBase: serviceBase.isEmpty ? nil : serviceBase)
        guard !v.isEmpty else { return }
        // 서비스 링크를 넣었다면 그 서버 주소를 기억한다. 다음엔 코드만 넣어도 된다.
        if let r = v.range(of: "/api/room") { serviceBase = String(v[v.startIndex..<r.lowerBound]) }
        feed.source = v
        Task { await feed.poll() }
    }
}

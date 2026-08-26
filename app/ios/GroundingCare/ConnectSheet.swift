import SwiftUI

/// 앱을 처음 열었을 때 뜨는 연결 화면.
///
/// 주소를 치라고 하면 거기서 끝난다. 열자마자 알아서 찾고, 찾은 것을 크게 보여 주고,
/// 한 번 누르면 연결된다. 연결이 되면 다음부터는 뜨지 않는다.
struct ConnectSheet: View {
    @EnvironmentObject var hub: HubClient
    @Environment(\.dismiss) private var dismiss
    @StateObject private var finder = Discovery()
    @AppStorage("hideConnectSheet") private var hideForever = false

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 22) {
                    ZStack {
                        Circle().fill(GS.accent.opacity(0.10)).frame(width: 116, height: 116)
                        Image(systemName: hub.connected ? "checkmark" : "dot.radiowaves.left.and.right")
                            .font(.system(size: 50, weight: .semibold))
                            .foregroundStyle(hub.connected ? GS.live : GS.accent)
                    }
                    .padding(.top, 10)

                    VStack(spacing: 10) {
                        Text(hub.connected ? "연결됐어요" : "우리 집 센서를 찾을게요")
                            .font(.system(size: 30, weight: .black))
                            .foregroundStyle(GS.ink)
                            .multilineTextAlignment(.center)
                        Text(hub.connected
                             ? "이제 집 안이 어떤지 바로 보실 수 있어요."
                             : "집 안 인터넷에 연결된 센서를 찾습니다.\n권한을 물어보면 '허용'을 눌러 주세요.")
                            .font(.system(size: 18))
                            .foregroundStyle(GS.sub)
                            .multilineTextAlignment(.center)
                            .fixedSize(horizontal: false, vertical: true)
                    }

                    if hub.connected {
                        Button {
                            hideForever = true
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
                        Button {
                            Task { await finder.scan() }
                        } label: {
                            HStack(spacing: 10) {
                                if finder.scanning { ProgressView().tint(.white) }
                                Text(finder.scanning ? "찾는 중이에요…" : "센서 찾기")
                                    .font(.system(size: 24, weight: .black))
                            }
                            .frame(maxWidth: .infinity).padding(.vertical, 20)
                            .background(GS.accent, in: RoundedRectangle(cornerRadius: 22, style: .continuous))
                            .foregroundStyle(.white)
                        }
                        .buttonStyle(.plain)
                        .disabled(finder.scanning)
                    }

                    if !finder.found.isEmpty {
                        VStack(spacing: 10) {
                            ForEach(finder.found) { f in
                                Button {
                                    hub.baseURL = f.url
                                } label: {
                                    HStack(spacing: 12) {
                                        Image(systemName: "sensor.fill")
                                            .font(.system(size: 22)).foregroundStyle(GS.accent).frame(width: 30)
                                        VStack(alignment: .leading, spacing: 3) {
                                            Text("우리 집 센서")
                                                .font(.system(size: 19, weight: .bold)).foregroundStyle(GS.ink)
                                            Text(f.label).font(.system(size: 15)).foregroundStyle(GS.sub)
                                        }
                                        Spacer()
                                        Image(systemName: hub.baseURL == f.url ? "checkmark.circle.fill" : "chevron.right")
                                            .foregroundStyle(hub.baseURL == f.url ? GS.live : GS.sub.opacity(0.5))
                                    }
                                    .padding(16)
                                    .background(GS.card, in: RoundedRectangle(cornerRadius: 20, style: .continuous))
                                    .overlay(RoundedRectangle(cornerRadius: 20, style: .continuous)
                                        .stroke(hub.baseURL == f.url ? GS.live : GS.hair, lineWidth: 1.5))
                                }
                                .buttonStyle(.plain)
                            }
                        }
                    }

                    if !finder.scanning && finder.found.isEmpty && finder.progress > 0 && !hub.connected {
                        Text("센서를 찾지 못했어요.\n집 안의 같은 인터넷(Wi-Fi)에 연결되어 있는지 확인하고 다시 눌러 주세요.")
                            .font(.system(size: 16)).foregroundStyle(GS.sub)
                            .multilineTextAlignment(.center)
                            .fixedSize(horizontal: false, vertical: true)
                    }

                    Spacer(minLength: 8)

                    Button {
                        hideForever = true
                        dismiss()
                    } label: {
                        Text("다시 보지 않기")
                            .font(.system(size: 17, weight: .semibold))
                            .foregroundStyle(GS.sub)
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
        }
        .task {
            // 열자마자 알아서 찾는다. 누르라고 시키지 않는다.
            if !hub.connected { await finder.scan() }
        }
        .interactiveDismissDisabled(false)
    }
}

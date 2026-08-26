import SwiftUI

/// 홈. 이 화면 하나만 봐도 되게 만든다.
/// 숫자와 그래프는 두지 않는다. 큰 글씨 한 줄과 큰 버튼 두 개가 전부다.
struct HomeView: View {
    @EnvironmentObject var hub: HubClient
    @State private var showCall = false

    private var s: RoomState { hub.state }
    private var alarm: Bool { s.state == .fall_suspect }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 20) {
                    BigCard(s: s, connected: hub.connected)

                    if alarm {
                        CallButton(big: true)
                        OkButton()
                    } else {
                        CallButton(big: false)
                    }

                    if !hub.connected { Trouble(base: hub.baseURL) }

                    NavigationLink { DayView() } label: {
                        RowLink(icon: "clock", title: "오늘 하루 보기",
                                sub: "언제 나가시고 언제 들어오셨는지")
                    }

                    if let latest = hub.events.first {
                        Panel("최근 소식") {
                            Text(Words.event(latest.kind, fallback: latest.message))
                                .font(.system(size: 19)).foregroundStyle(GS.ink)
                                .fixedSize(horizontal: false, vertical: true)
                            Text(hhmm(latest.t)).font(.system(size: 15)).foregroundStyle(GS.sub)
                        }
                    }

                    Text("카메라도 마이크도 쓰지 않습니다.\n사람을 찍지 않고 공간의 변화만 봅니다.")
                        .font(.system(size: 15))
                        .foregroundStyle(GS.sub)
                        .multilineTextAlignment(.center)
                        .padding(.top, 4)
                }
                .padding(18)
            }
            .background(alarm ? GS.danger.opacity(0.06) : GS.bg)
            .navigationTitle("우리 집")
            .navigationBarTitleDisplayMode(.inline)
            .refreshable { await hub.pollState() }
        }
    }
}

// MARK: - 큰 카드

private struct BigCard: View {
    let s: RoomState
    let connected: Bool

    private var tint: Color { connected ? GS.tint(s.state) : GS.away }

    var body: some View {
        VStack(spacing: 18) {
            ZStack {
                Circle().fill(.white.opacity(0.18)).frame(width: 132, height: 132)
                Image(systemName: connected ? Words.symbol(s.state) : "wifi.slash")
                    .font(.system(size: 62, weight: .semibold))
            }
            .padding(.top, 6)

            Text(connected ? Words.headline(s.state) : "연결이 끊겼어요")
                .font(.system(size: 42, weight: .black))
                .lineLimit(1).minimumScaleFactor(0.55)

            Text(connected ? Words.detail(s.state) : "같은 인터넷에 있는지 확인해 주세요.")
                .font(.system(size: 20))
                .multilineTextAlignment(.center)
                .opacity(0.95)
                .fixedSize(horizontal: false, vertical: true)
                .padding(.horizontal, 8)

            Text(Words.freshness(s.t, connected: connected))
                .font(.system(size: 16, weight: .semibold))
                .padding(.horizontal, 14).padding(.vertical, 8)
                .background(.white.opacity(0.20), in: Capsule())
                .padding(.bottom, 6)
        }
        .frame(maxWidth: .infinity)
        .foregroundStyle(.white)
        .padding(.vertical, 26).padding(.horizontal, 20)
        .background(
            LinearGradient(colors: [tint, tint.opacity(0.84)],
                           startPoint: .topLeading, endPoint: .bottomTrailing)
        )
        .clipShape(RoundedRectangle(cornerRadius: 30, style: .continuous))
        .shadow(color: tint.opacity(0.30), radius: 18, y: 8)
        .animation(.easeInOut(duration: 0.4), value: s.state)
        .animation(.easeInOut(duration: 0.4), value: connected)
    }
}

// MARK: - 큰 버튼들

private struct CallButton: View {
    let big: Bool
    var body: some View {
        Link(destination: URL(string: "tel://119")!) {
            HStack(spacing: 12) {
                Image(systemName: "phone.fill").font(.system(size: big ? 30 : 24, weight: .bold))
                Text(big ? "119 전화 걸기" : "119 전화 걸기")
                    .font(.system(size: big ? 30 : 24, weight: .black))
            }
            .frame(maxWidth: .infinity)
            .padding(.vertical, big ? 26 : 20)
            .background(GS.danger, in: RoundedRectangle(cornerRadius: 24, style: .continuous))
            .foregroundStyle(.white)
        }
    }
}

private struct OkButton: View {
    @EnvironmentObject var hub: HubClient
    @State private var done = false

    var body: some View {
        Button {
            done = true
            Task { await hub.ackAll() }
        } label: {
            Text(done ? "확인했습니다" : "괜찮습니다")
                .font(.system(size: 26, weight: .black))
                .frame(maxWidth: .infinity)
                .padding(.vertical, 22)
                .background(GS.card, in: RoundedRectangle(cornerRadius: 24, style: .continuous))
                .overlay(RoundedRectangle(cornerRadius: 24, style: .continuous).stroke(GS.hair, lineWidth: 1))
                .foregroundStyle(GS.ink)
        }
        .buttonStyle(.plain)
    }
}

struct RowLink: View {
    let icon: String, title: String, sub: String
    var body: some View {
        HStack(spacing: 14) {
            Image(systemName: icon).font(.system(size: 24)).foregroundStyle(GS.accent).frame(width: 32)
            VStack(alignment: .leading, spacing: 3) {
                Text(title).font(.system(size: 20, weight: .bold)).foregroundStyle(GS.ink)
                Text(sub).font(.system(size: 15)).foregroundStyle(GS.sub)
            }
            Spacer()
            Image(systemName: "chevron.right").foregroundStyle(GS.sub.opacity(0.6))
        }
        .padding(18)
        .background(GS.card, in: RoundedRectangle(cornerRadius: 22, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: 22, style: .continuous).stroke(GS.hair, lineWidth: 1))
    }
}

private struct Trouble: View {
    let base: String
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("센서와 연결되지 않았어요").font(.system(size: 18, weight: .bold)).foregroundStyle(GS.ink)
            Text("아래 설정에서 '우리 집 센서 찾기'를 한 번 눌러 주세요.")
                .font(.system(size: 16)).foregroundStyle(GS.sub)
                .fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(18)
        .background(Color.orange.opacity(0.10), in: RoundedRectangle(cornerRadius: 20, style: .continuous))
    }
}

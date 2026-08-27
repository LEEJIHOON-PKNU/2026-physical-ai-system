import SwiftUI

/// 홈. 이 화면 하나만 봐도 되게 만든다.
/// 숫자와 그래프는 두지 않는다. 큰 글씨 한 줄과 큰 버튼 두 개가 전부다.
struct HomeView: View {
    @EnvironmentObject var feed: Feed
    @State private var openDay = false
    @State private var care: CarePage?

    private var r: Feed.Room { feed.room }
    /// 센서가 다시 괜찮다고 해도, 확인을 누르기 전에는 경보 화면을 유지한다.
    private var alarm: Bool { feed.shownKind == .fall_suspect }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 20) {
                    BigCard(r: r, kind: feed.shownKind, connected: feed.connected)

                    if alarm {
                        CallButton(big: true)
                        OkButton(openCare: { care = .checkin })
                    } else {
                        CallButton(big: false)
                    }

                    if !feed.connected { Trouble(empty: feed.source.isEmpty) }

                    NavigationLink(isActive: $openDay) { DayView() } label: {
                        RowLink(icon: "clock", title: "오늘 하루 보기",
                                sub: "언제 나가시고 언제 들어오셨는지")
                    }

                    // 안부 묻기, 신고서, 보호자 초대. 여기서 바로 들어간다.
                    ForEach(CarePage.allCases) { page in
                        Button { care = page } label: {
                            RowLink(icon: page.icon, title: page.title, sub: page.sub)
                        }
                        .buttonStyle(.plain)
                    }

                    if let latest = r.events.first {
                        Panel("최근 소식") {
                            Text(Words.event(latest.kind, fallback: latest.text))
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
            .navigationTitle(r.home)
            .navigationBarTitleDisplayMode(.inline)
            .refreshable { await feed.poll() }
            .sheet(item: $care) { CareWebScreen(page: $0, base: feed.careBase) }
            .task { if Dev.screen == "day" { openDay = true } }
        }
    }
}

// MARK: - 큰 카드

private struct BigCard: View {
    let r: Feed.Room
    let kind: RoomStateKind
    let connected: Bool

    private var tint: Color { connected ? GS.tint(kind) : GS.away }

    var body: some View {
        VStack(spacing: 18) {
            ZStack {
                Circle().fill(.white.opacity(0.18)).frame(width: 132, height: 132)
                Image(systemName: connected ? Words.symbol(kind) : "wifi.slash")
                    .font(.system(size: 62, weight: .semibold))
            }
            .padding(.top, 6)

            Text(connected ? Words.headline(kind) : "아직 연결되지 않았어요")
                .font(.system(size: 42, weight: .black))
                .lineLimit(1).minimumScaleFactor(0.55)

            Text(connected ? Words.detail(kind) : "설정에서 연결 링크를 한 번만 넣어 주세요.")
                .font(.system(size: 20))
                .multilineTextAlignment(.center)
                .opacity(0.95)
                .fixedSize(horizontal: false, vertical: true)
                .padding(.horizontal, 8)

            // 센서에 직접 붙어 있으면 모델이 부른 동작을 그대로 얹는다.
            if connected, kind != .fall_suspect, !Words.activity(r.activity).isEmpty {
                HStack(spacing: 8) {
                    Text(Words.activity(r.activity)).font(.system(size: 20, weight: .black))
                    if r.confidence > 0 {
                        Text("\(Int((r.confidence * 100).rounded()))%")
                            .font(.system(size: 16, weight: .semibold)).opacity(0.8)
                    }
                }
                .padding(.horizontal, 16).padding(.vertical, 9)
                .background(.white.opacity(0.22), in: Capsule())
            }

            Text(Words.freshness(r.updated, connected: connected))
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
        .animation(.easeInOut(duration: 0.4), value: kind)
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
    @EnvironmentObject var feed: Feed
    @State private var done = false
    @State private var busy = false
    /// 로그인 전이라 앱에서 바로 내리지 못할 때 케어 화면을 연다.
    var openCare: () -> Void

    var body: some View {
        Button {
            guard !busy, !done else { return }
            feed.clearAlarm()             // 눌렀으면 소리부터 끊고 화면을 되돌린다
            busy = true
            Task {
                let cleared = await feed.ack()
                busy = false
                if cleared { done = true } else { openCare() }
            }
        } label: {
            Text(busy ? "확인하는 중…" : (done ? "확인했습니다" : "괜찮습니다"))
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
    let empty: Bool
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(empty ? "아직 연결하지 않았어요" : "지금은 값이 오지 않아요")
                .font(.system(size: 18, weight: .bold)).foregroundStyle(GS.ink)
            Text(empty
                 ? "설정에서 연결 링크를 한 번만 넣으면, 밖에 계셔도 계속 보입니다."
                 : "인터넷이 잠시 끊겼을 수 있어요. 곧 다시 붙습니다.")
                .font(.system(size: 16)).foregroundStyle(GS.sub)
                .fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(18)
        .background(Color.orange.opacity(0.10), in: RoundedRectangle(cornerRadius: 20, style: .continuous))
    }
}

import SwiftUI

/// 홈. 지금 방에서 무슨 일이 있는지 하나로 보여 준다.
/// 데이터는 수집할 때와 같은 길로 온다. 노드 → 랩 스테이션 → 이 앱.
struct HomeView: View {
    @EnvironmentObject var hub: HubClient

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 14) {
                    if !hub.connected { Disconnected(base: hub.baseURL) }

                    StateHero(s: hub.state, connected: hub.connected)

                    Panel("움직임", trailing: LiveDot(on: hub.connected)) {
                        Sparkline(values: hub.history.map(\.1), tint: GS.tint(hub.state.state))
                            .frame(height: 76)
                        HStack {
                            Text("지금 \(String(format: "%.3f", hub.state.motion_index))")
                                .font(.system(size: 13, weight: .semibold, design: .rounded))
                                .foregroundStyle(GS.sub)
                            Spacer()
                            Text(hub.history.last.map { hhmmss($0.0) } ?? "—")
                                .font(.system(size: 13, design: .rounded)).foregroundStyle(GS.sub)
                        }
                    }

                    Panel("재실") {
                        Meter(value: hub.state.presence_score, tint: GS.tint(hub.state.state))
                        HStack(spacing: 10) {
                            Stat(label: "재실도", value: String(format: "%.0f", hub.state.presence_score * 100), unit: "%")
                            Stat(label: "레이더 거리",
                                 value: hub.state.radar_distance_cm > 0 ? "\(hub.state.radar_distance_cm)" : "—",
                                 unit: hub.state.radar_distance_cm > 0 ? "cm" : nil)
                        }
                    }

                    if let v = hub.state.vitals, v.bpm > 0 {
                        Panel("호흡") {
                            HStack(spacing: 10) {
                                Stat(label: "분당 호흡", value: String(format: "%.0f", v.bpm), unit: "회", tint: GS.still)
                                Stat(label: "믿을 만함", value: String(format: "%.0f", v.conf * 100), unit: "%")
                                Stat(label: "잰 노드", value: "\(v.node)", unit: "번")
                            }
                            Text("가만히 있을 때만 잽니다. 움직이면 값이 사라집니다.")
                                .font(.caption).foregroundStyle(GS.sub)
                        }
                    }

                    Panel("센서") {
                        HStack(spacing: 10) {
                            Stat(label: "노드", value: "\(hub.state.nodes_online ?? hub.nodes.count)", unit: "대")
                            Stat(label: "링크", value: "\(hub.state.n_links)", unit: "개")
                            Stat(label: "레이더", value: "\(hub.state.n_radars)", unit: "대")
                        }
                        HStack {
                            Text("판단 근거").font(.caption).foregroundStyle(GS.sub)
                            Spacer()
                            Text(basis).font(.caption.weight(.semibold)).foregroundStyle(GS.ink)
                        }
                    }

                    if !hub.events.isEmpty {
                        Panel("최근 사건") {
                            ForEach(hub.events.prefix(3)) { e in EventRow(e: e) }
                        }
                    }

                    Text("카메라도 마이크도 쓰지 않습니다. Wi-Fi 신호의 흔들림과 레이더만 봅니다.")
                        .font(.caption).foregroundStyle(GS.sub)
                        .multilineTextAlignment(.center).padding(.top, 2)
                }
                .padding(16)
            }
            .background(GS.bg)
            .navigationTitle("GroundingSense")
            .navigationBarTitleDisplayMode(.inline)
            .refreshable { await hub.pollState(); await hub.pollNodes() }
        }
    }

    private var basis: String {
        let n = hub.state.n_links, r = hub.state.n_radars
        if n == 0 && r == 0 { return "값이 없습니다" }
        if n == 0 { return "레이더 \(r)대만" }
        if r == 0 { return "Wi-Fi 링크 \(n)개만" }
        return "링크 \(n)개 + 레이더 \(r)대"
    }
}

// MARK: - 큰 상태 카드

private struct StateHero: View {
    let s: RoomState
    let connected: Bool

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            HStack {
                Text(ACTIVITY_KO[s.activity] ?? s.activity)
                    .font(.system(size: 13, weight: .bold))
                    .padding(.horizontal, 11).padding(.vertical, 5)
                    .background(.white.opacity(0.22), in: Capsule())
                Spacer()
                HStack(spacing: 6) {
                    Circle().fill(.white.opacity(connected ? 0.95 : 0.4)).frame(width: 7, height: 7)
                    Text(connected ? "연결됨" : "끊김").font(.system(size: 13, weight: .semibold))
                }
                .opacity(0.9)
            }

            HStack(alignment: .center, spacing: 18) {
                Image(systemName: s.state.symbol)
                    .font(.system(size: 44, weight: .semibold))
                    .frame(width: 58)
                VStack(alignment: .leading, spacing: 6) {
                    Text(s.state.label)
                        .font(.system(size: 36, weight: .black))
                        .lineLimit(1).minimumScaleFactor(0.6)
                    Text(GS.hint(s.state))
                        .font(.system(size: 15))
                        .opacity(0.95)
                        .fixedSize(horizontal: false, vertical: true)
                }
                Spacer(minLength: 0)
            }

            HStack(spacing: 10) {
                HeroCell(label: "마지막 값", value: hhmm(s.t))
                HeroCell(label: "가만히 있은 시간", value: s.still_s.map { secondsKo($0) } ?? "—")
                HeroCell(label: "확신", value: "\(Int(s.confidence * 100))%")
            }
        }
        .foregroundStyle(.white)
        .padding(20)
        .background(
            LinearGradient(colors: [GS.tint(s.state), GS.tint(s.state).opacity(0.82)],
                           startPoint: .topLeading, endPoint: .bottomTrailing)
        )
        .clipShape(RoundedRectangle(cornerRadius: 26, style: .continuous))
        .shadow(color: GS.tint(s.state).opacity(0.28), radius: 16, y: 6)
        .animation(.easeInOut(duration: 0.35), value: s.state)
    }

    private struct HeroCell: View {
        let label: String, value: String
        var body: some View {
            VStack(alignment: .leading, spacing: 2) {
                Text(label).font(.system(size: 11)).opacity(0.85)
                Text(value).font(.system(size: 16, weight: .bold, design: .rounded))
                    .lineLimit(1).minimumScaleFactor(0.7)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.horizontal, 12).padding(.vertical, 10)
            .background(.white.opacity(0.18), in: RoundedRectangle(cornerRadius: 13, style: .continuous))
        }
    }
}

// MARK: - 조각

struct EventRow: View {
    let e: HubEvent
    var body: some View {
        HStack(alignment: .top, spacing: 11) {
            Circle().fill(color).frame(width: 8, height: 8).padding(.top, 6)
            VStack(alignment: .leading, spacing: 2) {
                Text(e.message).font(.system(size: 15)).foregroundStyle(GS.ink)
                    .fixedSize(horizontal: false, vertical: true)
                Text(hhmm(e.t)).font(.caption).foregroundStyle(GS.sub)
            }
            Spacer(minLength: 0)
        }
    }
    private var color: Color {
        switch e.severity {
        case "critical": return GS.danger
        case "warning": return .orange
        default: return GS.sub.opacity(0.6)
        }
    }
}

private struct Disconnected: View {
    let base: String
    var body: some View {
        HStack(spacing: 12) {
            Image(systemName: "wifi.exclamationmark").font(.title3).foregroundStyle(.orange)
            VStack(alignment: .leading, spacing: 2) {
                Text("허브에 닿지 않습니다").font(.system(size: 15, weight: .bold)).foregroundStyle(GS.ink)
                Text("같은 Wi-Fi 인지 확인하고, 설정에서 주소를 맞춰 주세요. 지금 \(base)")
                    .font(.caption).foregroundStyle(GS.sub).fixedSize(horizontal: false, vertical: true)
            }
            Spacer(minLength: 0)
        }
        .padding(14)
        .background(Color.orange.opacity(0.10), in: RoundedRectangle(cornerRadius: 16, style: .continuous))
    }
}

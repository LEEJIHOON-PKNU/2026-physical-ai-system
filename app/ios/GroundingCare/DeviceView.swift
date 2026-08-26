import SwiftUI

/// 장비. 노드가 몇 대 살아 있고 각각 무엇을 보고 있는지.
struct DeviceView: View {
    @EnvironmentObject var hub: HubClient

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 14) {
                    Panel("센서 묶음", trailing: LiveDot(on: hub.connected)) {
                        HStack(spacing: 10) {
                            Stat(label: "지금", value: hub.connected ? "잘 돌고 있어요" : "멈춰 있어요",
                                 tint: hub.connected ? GS.live : GS.away)
                            Stat(label: "판단 방식", value: judge)
                        }
                        Text("센서 \(hub.nodes.count)개가 서로 신호를 주고받으며 방 안을 봅니다.")
                            .font(.caption).foregroundStyle(GS.sub)
                    }

                    if hub.nodes.isEmpty {
                        Panel("노드") { Placeholder(text: "아직 올라온 노드가 없습니다.") }
                    }

                    ForEach(hub.nodes) { n in NodeCard(n: n) }
                }
                .padding(16)
            }
            .background(GS.bg)
            .navigationTitle("장비")
            .refreshable { await hub.pollNodes() }
        }
    }

    /// 모델 이름은 사람이 알 필요가 없다. 무엇으로 판단하는지만 말한다.
    private var judge: String {
        let m = hub.state.model.lowercased()
        if m.isEmpty || m == "-" { return "준비 중" }
        return m.contains("rule") ? "기본 규칙" : "학습한 모델"
    }
}

private struct NodeCard: View {
    let n: NodeInfo

    private func signal(_ rssi: Int) -> String {
        if rssi == 0 { return "—" }
        if rssi > -60 { return "좋음" }
        if rssi > -75 { return "보통" }
        return "약함"
    }
    private func signalTint(_ rssi: Int) -> Color {
        if rssi == 0 { return GS.sub }
        if rssi > -60 { return GS.live }
        if rssi > -75 { return GS.ink }
        return .orange
    }
    private func power(_ mv: Int) -> String {
        if mv == 0 { return "콘센트" }
        if mv > 3900 { return "충분" }
        if mv > 3600 { return "보통" }
        return "곧 갈아야 해요"
    }
    private func distance(_ r: Radar) -> Int { r.mov_cm > 0 ? r.mov_cm : r.stat_cm }

    var body: some View {
        Panel("노드 \(n.node_id)", trailing: HStack(spacing: 6) {
            Circle().fill(n.online ? GS.live : GS.sub.opacity(0.4)).frame(width: 7, height: 7)
            Text(n.online ? "살아 있음" : "조용함").font(.caption.weight(.semibold)).foregroundStyle(GS.sub)
        }) {
            // node-1 같은 기계 이름은 굳이 보여 주지 않는다.
            if !n.name.isEmpty && !n.name.lowercased().hasPrefix("node") {
                Text(n.name).font(.system(size: 14, weight: .semibold)).foregroundStyle(GS.ink)
            }
            if let st = n.stats {
                // dBm·Hz·V 는 쓰는 사람이 알 일이 아니다. 좋다·보통·약하다로만 말한다.
                HStack(spacing: 10) {
                    Stat(label: "신호", value: signal(st.wifi_rssi ?? 0), tint: signalTint(st.wifi_rssi ?? 0))
                    Stat(label: "전원", value: power(st.bat_mv ?? 0))
                }
            }
            if let r = n.radar {
                VStack(alignment: .leading, spacing: 8) {
                    Stat(label: "사람까지 거리",
                         value: distance(r) > 0 ? String(format: "%.1f", Double(distance(r)) / 100) : "—",
                         unit: distance(r) > 0 ? "m" : nil,
                         tint: distance(r) > 0 ? GS.still : GS.sub)
                    Text("가까울수록 왼쪽이 밝아집니다").font(.caption).foregroundStyle(GS.sub)
                    Gates(moving: r.gates_m, still: r.gates_s)
                }
            }
        }
    }
}

/// 레이더가 거리 구간마다 얼마나 강하게 반응하는지. 사람이 어디 있는지가 그림으로 보인다.
private struct Gates: View {
    let moving: [Int]
    let still: [Int]

    var body: some View {
        HStack(alignment: .bottom, spacing: 4) {
            ForEach(0..<max(moving.count, still.count), id: \.self) { i in
                VStack(spacing: 2) {
                    bar(moving.indices.contains(i) ? moving[i] : 0, GS.live)
                    bar(still.indices.contains(i) ? still[i] : 0, GS.still)
                    Text("\(i)").font(.system(size: 9)).foregroundStyle(GS.sub.opacity(0.7))
                }
            }
        }
        .frame(height: 78)
    }

    private func bar(_ v: Int, _ c: Color) -> some View {
        RoundedRectangle(cornerRadius: 3)
            .fill(c.opacity(v > 0 ? 0.25 + min(0.75, Double(v) / 100.0) : 0.10))
            .frame(height: max(4, CGFloat(min(100, v)) * 0.28))
            .animation(.easeOut(duration: 0.35), value: v)
    }
}

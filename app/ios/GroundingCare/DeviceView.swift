import SwiftUI

/// 장비. 노드가 몇 대 살아 있고 각각 무엇을 보고 있는지.
struct DeviceView: View {
    @EnvironmentObject var hub: HubClient

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 14) {
                    Panel("허브", trailing: LiveDot(on: hub.connected)) {
                        HStack(spacing: 10) {
                            Stat(label: "주소", value: short(hub.baseURL))
                            Stat(label: "모델", value: hub.state.model)
                        }
                        if let h = hub.state.hub {
                            Text("허브 노드 \(h.node_id)번 · \(h.ip)").font(.caption).foregroundStyle(GS.sub)
                        }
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

    private func short(_ s: String) -> String {
        s.replacingOccurrences(of: "http://", with: "").replacingOccurrences(of: "https://", with: "")
    }
}

private struct NodeCard: View {
    let n: NodeInfo

    var body: some View {
        Panel("노드 \(n.node_id)", trailing: HStack(spacing: 6) {
            Circle().fill(n.online ? GS.live : GS.sub.opacity(0.4)).frame(width: 7, height: 7)
            Text(n.online ? "살아 있음" : "조용함").font(.caption.weight(.semibold)).foregroundStyle(GS.sub)
        }) {
            if !n.name.isEmpty {
                Text(n.name).font(.system(size: 14, weight: .semibold)).foregroundStyle(GS.ink)
            }
            if let st = n.stats {
                let rssi = st.wifi_rssi ?? 0
                let hz = st.probe_hz ?? 0
                let mv = st.bat_mv ?? 0
                HStack(spacing: 10) {
                    Stat(label: "신호 세기", value: rssi != 0 ? "\(rssi)" : "—", unit: rssi != 0 ? "dBm" : nil)
                    Stat(label: "보낸 창", value: hz > 0 ? "\(hz)" : "—", unit: hz > 0 ? "Hz" : nil)
                    Stat(label: "전압", value: mv > 0 ? String(format: "%.2f", Double(mv) / 1000) : "—",
                         unit: mv > 0 ? "V" : nil)
                }
            }
            if let r = n.radar {
                VStack(alignment: .leading, spacing: 8) {
                    HStack(spacing: 10) {
                        Stat(label: "움직임 거리", value: r.mov_cm > 0 ? "\(r.mov_cm)" : "—", unit: r.mov_cm > 0 ? "cm" : nil)
                        Stat(label: "정지 거리", value: r.stat_cm > 0 ? "\(r.stat_cm)" : "—", unit: r.stat_cm > 0 ? "cm" : nil)
                    }
                    Text("레이더 게이트").font(.caption).foregroundStyle(GS.sub)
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

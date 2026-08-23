import SwiftUI
import Charts

struct DashboardView: View {
    @EnvironmentObject var hub: HubClient

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 16) {
                    StateCard(state: hub.state, connected: hub.connected)
                    MotionChart(history: hub.history)
                    ForEach(hub.nodes) { NodeRow(node: $0) }
                    if !hub.connected {
                        // first run / new home: the only thing a person has to do is pick their Wi-Fi
                        NavigationLink { ProvisioningView() } label: {
                            VStack(spacing: 8) {
                                Image(systemName: "wifi.router").font(.system(size: 40))
                                Text("허브를 집 Wi-Fi 에 연결하세요").font(.headline)
                                Text("전원을 꽂은 허브를 앱이 찾아 줍니다. Wi-Fi 를 고르고 비밀번호만 넣으면 끝.").font(.caption).foregroundStyle(.secondary).multilineTextAlignment(.center)
                                Text("허브 연결 시작").padding(.vertical, 8).frame(maxWidth: .infinity).background(Color.accentColor).foregroundStyle(.white).clipShape(RoundedRectangle(cornerRadius: 10))
                            }
                            .padding().frame(maxWidth: .infinity).background(Color(.secondarySystemBackground)).clipShape(RoundedRectangle(cornerRadius: 16))
                        }
                        .buttonStyle(.plain)
                    } else if hub.nodes.isEmpty {
                        ContentUnavailableView("노드가 없습니다", systemImage: "antenna.radiowaves.left.and.right.slash",
                                               description: Text("센서 전원을 확인하세요.\n\(hub.baseURL)"))
                    }
                }
                .padding()
            }
            .navigationTitle("GroundingSense")
            .refreshable { await hub.refreshEvents(); await hub.refreshTimeline() }
        }
    }
}

struct StateCard: View {
    let state: RoomState
    let connected: Bool

    var color: Color {
        switch state.state {
        case .absent: return .gray
        case .present_still: return .blue
        case .moving: return .green
        case .fall_suspect: return .red
        }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                Image(systemName: state.state.symbol).font(.largeTitle)
                VStack(alignment: .leading) {
                    Text(state.state.label).font(.system(size: 34, weight: .bold))
                    Text("활동 \(ACTIVITY_KO[state.activity] ?? state.activity) · 신뢰도 \(Int(state.confidence * 100))%\(state.zone.map { $0.name.isEmpty ? "" : " · 위치 \($0.name)" } ?? "")\((state.people ?? 0) >= 2 ? " · 인원 2+" : "")").font(.subheadline).opacity(0.9)
                }
                Spacer()
                Circle().fill(connected ? Color.green : Color.red).frame(width: 10, height: 10)
            }
            HStack {
                Stat(title: "모션", value: String(format: "%.3f", state.motion_index))
                Stat(title: "재실", value: "\(Int(state.presence_score * 100))%")
                Stat(title: "레이더", value: ["없음", "이동", "정지", "이동+정지"][min(3, max(0, state.radar_state))])
                Stat(title: "거리", value: state.radar_distance_cm > 0 ? "\(state.radar_distance_cm) cm" : "-")
            }
            HStack {
                Stat(title: "호흡", value: (state.vitals?.bpm ?? 0) > 0 ? String(format: "%.1f/분", state.vitals!.bpm) : "—")
                Stat(title: "걸음", value: (state.cadence_hz ?? 0) > 0 ? String(format: "%.1f Hz", state.cadence_hz!) : "—")
                Stat(title: "수면", value: SLEEP_KO[state.sleep?.state ?? "awake"] ?? "—")
                Stat(title: "정지", value: (state.still_s ?? 0) >= 60 ? "\((state.still_s ?? 0) / 60)분" : "\(state.still_s ?? 0)초")
            }
            if state.armed == true || state.intrusion == true {
                Text(state.intrusion == true ? "⚠️ 경계 모드 중 재실 감지 (침입 의심)" : "🔒 경계 모드").font(.caption).bold()
            }
            Text("링크 \(state.n_links) · 레이더 \(state.n_radars) · 노드 \(state.nodes_online ?? 0) · 허브 \(state.hub.map { "node-\($0.node_id)" } ?? "-") · \(state.model)")
                .font(.caption).opacity(0.8)
        }
        .padding()
        .foregroundStyle(.white)
        .background(color.gradient, in: RoundedRectangle(cornerRadius: 20))
        .animation(.spring, value: state.state)
    }
}

struct Stat: View {
    let title: String
    let value: String
    var body: some View {
        VStack(alignment: .leading) {
            Text(title).font(.caption2).opacity(0.8)
            Text(value).font(.headline)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(8)
        .background(.black.opacity(0.15), in: RoundedRectangle(cornerRadius: 10))
    }
}

struct MotionChart: View {
    let history: [(Date, Double)]
    var body: some View {
        VStack(alignment: .leading) {
            Text("모션 지수 (최근 5분)").font(.headline)
            Chart(Array(history.enumerated()), id: \.offset) { _, item in
                LineMark(x: .value("t", item.0), y: .value("motion", item.1))
                    .interpolationMethod(.catmullRom)
                AreaMark(x: .value("t", item.0), y: .value("motion", item.1))
                    .opacity(0.15)
            }
            .chartYAxis { AxisMarks(position: .leading) }
            .frame(height: 140)
        }
        .padding()
        .background(.thinMaterial, in: RoundedRectangle(cornerRadius: 16))
    }
}

struct NodeRow: View {
    let node: NodeInfo
    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Image(systemName: node.online ? "dot.radiowaves.left.and.right" : "wifi.slash")
                    .foregroundStyle(node.online ? .green : .red)
                Text(node.name).font(.headline)
                Spacer()
                if node.role == "hub" { Text("HUB").font(.caption2.bold()).padding(.horizontal, 6).padding(.vertical, 2).background(.blue.opacity(0.2), in: Capsule()) }
                if let s = node.stats {
                    Text("\(s.wifi_rssi ?? 0) dBm · \(s.probe_hz ?? 0) Hz · \((s.bat_mv ?? 0) > 0 ? String(format: "%.2f V", Double(s.bat_mv ?? 0) / 1000) : "USB")")
                        .font(.caption).foregroundStyle(.secondary)
                }
            }
            if let r = node.radar {
                HStack(spacing: 12) {
                    Text("레이더 " + (["없음", "이동", "정지", "이동+정지"][min(3, max(0, r.state))])).font(.caption)
                    Text("\(r.det_cm) cm").font(.caption.monospacedDigit())
                    Text("E \(r.mov_e)/\(r.stat_e)").font(.caption.monospacedDigit())
                }
                .foregroundStyle(.secondary)
                GateBars(moving: r.gates_m, still: r.gates_s)
            }
        }
        .padding()
        .background(.thinMaterial, in: RoundedRectangle(cornerRadius: 16))
    }
}

struct GateBars: View {
    let moving: [Int]
    let still: [Int]
    var body: some View {
        Chart {
            ForEach(Array(moving.prefix(9).enumerated()), id: \.offset) { i, v in
                BarMark(x: .value("gate", "\(i)"), y: .value("moving", v)).foregroundStyle(.green).position(by: .value("kind", "moving"))
            }
            ForEach(Array(still.prefix(9).enumerated()), id: \.offset) { i, v in
                BarMark(x: .value("gate", "\(i)"), y: .value("static", v)).foregroundStyle(.blue).position(by: .value("kind", "static"))
            }
        }
        .chartYScale(domain: 0...100)
        .chartYAxis(.hidden)
        .frame(height: 56)
    }
}

import SwiftUI

/// 기록 화면. 남는 것은 상태 세 가지와 알림뿐이다.
struct CareHistoryView: View {
    @EnvironmentObject var care: CareClient
    @State private var me: MePayload?

    var body: some View {
        NavigationStack {
            List {
                if let m = me {
                    Section("최근 24시간") {
                        StatusBar(points: m.timeline)
                    }
                    Section("알림") {
                        if m.alerts.isEmpty { Text("아직 알림이 없습니다.").foregroundStyle(.secondary) }
                        ForEach(m.alerts) { a in
                            VStack(alignment: .leading, spacing: 3) {
                                HStack {
                                    Text(kindName(a.kind)).font(.headline)
                                    Spacer()
                                    Text(statusName(a.status)).font(.caption.bold())
                                        .padding(.horizontal, 8).padding(.vertical, 3)
                                        .background(statusColour(a.status).opacity(0.18))
                                        .foregroundStyle(statusColour(a.status))
                                        .clipShape(Capsule())
                                }
                                Text(a.message).font(.callout).foregroundStyle(.secondary)
                                Text(stamp(a.t)).font(.caption2).foregroundStyle(.tertiary)
                            }
                            .padding(.vertical, 2)
                        }
                    }
                    Section("신고 기록") {
                        if m.reports.isEmpty { Text("신고한 적이 없습니다.").foregroundStyle(.secondary) }
                        ForEach(m.reports) { r in
                            NavigationLink { CareReportView(report: r) } label: {
                                VStack(alignment: .leading) {
                                    Text(r.mode == "auto" ? "자동 신고" : "직접 신고").font(.headline)
                                    Text(stamp(r.t)).font(.caption).foregroundStyle(.secondary)
                                }
                            }
                        }
                    }
                } else {
                    Text("불러오는 중…").foregroundStyle(.secondary)
                }
            }
            .navigationTitle("기록")
            .refreshable { await load() }
            .task { await load() }
        }
    }

    private func load() async {
        guard care.signedIn else { return }
        me = await care.me()
    }

    private func kindName(_ k: String) -> String {
        ["fall": "낙상 위험", "offline": "센서 끊김"][k] ?? k
    }
    private func statusName(_ s: String) -> String {
        ["pending": "확인 대기", "ack": "본인 확인", "resolved": "정상 복귀", "reported": "신고 완료"][s] ?? s
    }
    private func statusColour(_ s: String) -> Color {
        switch s {
        case "pending", "reported": return .red
        case "ack": return .green
        default: return .secondary
        }
    }
    private func stamp(_ t: Double) -> String {
        let f = DateFormatter(); f.dateFormat = "M월 d일 HH:mm"
        return f.string(from: Date(timeIntervalSince1970: t))
    }
}

private struct StatusBar: View {
    let points: [CareTimelinePoint]

    var body: some View {
        GeometryReader { geo in
            HStack(spacing: 0) {
                ForEach(Array(segments().enumerated()), id: \.offset) { _, seg in
                    Rectangle()
                        .fill(colour(seg.status))
                        .frame(width: geo.size.width * seg.share)
                }
            }
            .clipShape(RoundedRectangle(cornerRadius: 6))
        }
        .frame(height: 26)
        .padding(.vertical, 6)
    }

    private struct Seg { var status: CareStatus; var share: Double }

    private func segments() -> [Seg] {
        let end = Date().timeIntervalSince1970
        let start = end - 24 * 3600
        let pts = points.filter { $0.t >= start - 3600 }.sorted { $0.t < $1.t }
        guard !pts.isEmpty else { return [Seg(status: .unknown, share: 1)] }
        var out: [Seg] = []
        for (i, p) in pts.enumerated() {
            let from = max(start, p.t)
            let to = i + 1 < pts.count ? pts[i + 1].t : end
            if to > from { out.append(Seg(status: p.status, share: (to - from) / (end - start))) }
        }
        return out.isEmpty ? [Seg(status: .unknown, share: 1)] : out
    }

    private func colour(_ s: CareStatus) -> Color {
        switch s {
        case .active: return .green
        case .away: return Color(white: 0.75)
        case .fall_risk: return .red
        case .unknown: return .orange
        }
    }
}

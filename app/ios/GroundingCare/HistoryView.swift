import SwiftUI

/// 기록. 하루 흐름 띠와 사건 목록.
struct HistoryView: View {
    @EnvironmentObject var hub: HubClient

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 14) {
                    Panel("하루 흐름") {
                        if hub.timeline.isEmpty {
                            Placeholder(text: "아직 쌓인 값이 없습니다.")
                        } else {
                            DayStrip(buckets: hub.timeline)
                            HStack(spacing: 14) {
                                Legend(c: GS.live, t: "활동")
                                Legend(c: GS.still, t: "재실 정지")
                                Legend(c: GS.away, t: "부재")
                                Legend(c: GS.danger, t: "낙상 의심")
                            }
                        }
                    }

                    Panel("움직임 24시간") {
                        if hub.timeline.isEmpty {
                            Placeholder(text: "값을 기다리는 중")
                        } else {
                            Sparkline(values: hub.timeline.map(\.motion), tint: GS.accent).frame(height: 84)
                        }
                    }

                    Panel("사건", trailing: Text("\(hub.events.count)건").font(.caption).foregroundStyle(GS.sub)) {
                        if hub.events.isEmpty {
                            Placeholder(text: "아직 사건이 없습니다. 지금까지 이상이 없었다는 뜻입니다.")
                        }
                        ForEach(hub.events.prefix(30)) { e in
                            EventRow(e: e)
                            if e.id != hub.events.prefix(30).last?.id {
                                Divider().overlay(GS.hair)
                            }
                        }
                    }
                }
                .padding(16)
            }
            .background(GS.bg)
            .navigationTitle("기록")
            .refreshable { await hub.refreshEvents(); await hub.refreshTimeline() }
        }
    }
}

private struct DayStrip: View {
    let buckets: [TimelineBucket]

    var body: some View {
        VStack(spacing: 6) {
            GeometryReader { geo in
                HStack(spacing: 1) {
                    ForEach(Array(buckets.enumerated()), id: \.offset) { _, b in
                        Rectangle().fill(color(b))
                    }
                }
                .frame(width: geo.size.width)
            }
            .frame(height: 30)
            .clipShape(RoundedRectangle(cornerRadius: 8, style: .continuous))

            HStack {
                Text(buckets.first.map { hhmm($0.t) } ?? "").font(.caption2).foregroundStyle(GS.sub)
                Spacer()
                Text(buckets.last.map { hhmm($0.t) } ?? "").font(.caption2).foregroundStyle(GS.sub)
            }
        }
    }

    /// 그 시간 구간에서 가장 오래 있었던 상태로 칠한다.
    private func color(_ b: TimelineBucket) -> Color {
        let m = max(b.absent, max(b.present_still, max(b.moving, b.fall_suspect)))
        if m == 0 { return GS.hair }
        if b.fall_suspect == m && b.fall_suspect > 0 { return GS.danger }
        if b.moving == m { return GS.live }
        if b.present_still == m { return GS.still }
        return GS.away.opacity(0.55)
    }
}

private struct Legend: View {
    let c: Color; let t: String
    var body: some View {
        HStack(spacing: 5) {
            RoundedRectangle(cornerRadius: 3).fill(c).frame(width: 11, height: 11)
            Text(t).font(.caption2).foregroundStyle(GS.sub)
        }
    }
}

struct Placeholder: View {
    let text: String
    var body: some View {
        Text(text).font(.system(size: 14)).foregroundStyle(GS.sub)
            .frame(maxWidth: .infinity, alignment: .leading)
    }
}

import SwiftUI

/// 오늘 하루. 그래프 대신 문장으로 읽어 준다.
struct DayView: View {
    @EnvironmentObject var hub: HubClient

    var body: some View {
        ScrollView {
            VStack(spacing: 18) {
                Panel("오늘 하루") {
                    if hub.timeline.isEmpty {
                        Text("아직 쌓인 기록이 없어요.").font(.system(size: 18)).foregroundStyle(GS.sub)
                    } else {
                        Text(sentence)
                            .font(.system(size: 20)).foregroundStyle(GS.ink)
                            .fixedSize(horizontal: false, vertical: true)
                        Strip(buckets: hub.timeline)
                        HStack(spacing: 16) {
                            Dot(c: GS.live, t: "움직임")
                            Dot(c: GS.still, t: "쉬는 중")
                            Dot(c: GS.away, t: "집 비움")
                        }
                    }
                }

                Panel("있었던 일") {
                    if hub.events.isEmpty {
                        Text("특별한 일이 없었어요. 좋은 소식입니다.")
                            .font(.system(size: 18)).foregroundStyle(GS.sub)
                    }
                    ForEach(hub.events.prefix(20)) { e in
                        HStack(alignment: .top, spacing: 12) {
                            Text(hhmm(e.t))
                                .font(.system(size: 16, weight: .bold, design: .rounded))
                                .foregroundStyle(GS.sub).frame(width: 54, alignment: .leading)
                            Text(Words.event(e.kind, fallback: e.message))
                                .font(.system(size: 18)).foregroundStyle(GS.ink)
                                .fixedSize(horizontal: false, vertical: true)
                            Spacer(minLength: 0)
                        }
                        .padding(.vertical, 4)
                    }
                }
            }
            .padding(18)
        }
        .background(GS.bg)
        .navigationTitle("오늘 하루")
        .navigationBarTitleDisplayMode(.inline)
        .refreshable { await hub.refreshEvents(); await hub.refreshTimeline() }
    }

    /// 띠를 읽어 한 문장으로 만든다. 숫자를 세는 대신 사람이 말하듯.
    private var sentence: String {
        let moving = hub.timeline.reduce(0) { $0 + $1.moving }
        let still = hub.timeline.reduce(0) { $0 + $1.present_still }
        let away = hub.timeline.reduce(0) { $0 + $1.absent }
        let total = max(1, moving + still + away)
        let outPct = away * 100 / total
        let movePct = moving * 100 / total

        if outPct > 60 { return "오늘은 밖에 계신 시간이 길었어요." }
        if movePct > 35 { return "오늘은 평소보다 많이 움직이셨어요." }
        if movePct < 8 { return "오늘은 거의 쉬면서 보내셨어요." }
        return "오늘은 평소처럼 지내셨어요."
    }
}

private struct Strip: View {
    let buckets: [TimelineBucket]
    var body: some View {
        VStack(spacing: 8) {
            GeometryReader { geo in
                HStack(spacing: 1) {
                    ForEach(Array(buckets.enumerated()), id: \.offset) { _, b in
                        Rectangle().fill(color(b))
                    }
                }
                .frame(width: geo.size.width)
            }
            .frame(height: 34)
            .clipShape(RoundedRectangle(cornerRadius: 10, style: .continuous))
            HStack {
                Text(buckets.first.map { hhmm($0.t) } ?? "").font(.system(size: 14)).foregroundStyle(GS.sub)
                Spacer()
                Text(buckets.last.map { hhmm($0.t) } ?? "").font(.system(size: 14)).foregroundStyle(GS.sub)
            }
        }
    }
    private func color(_ b: TimelineBucket) -> Color {
        let m = max(b.absent, max(b.present_still, max(b.moving, b.fall_suspect)))
        if m == 0 { return GS.hair }
        if b.fall_suspect == m && b.fall_suspect > 0 { return GS.danger }
        if b.moving == m { return GS.live }
        if b.present_still == m { return GS.still }
        return GS.away.opacity(0.5)
    }
}

private struct Dot: View {
    let c: Color; let t: String
    var body: some View {
        HStack(spacing: 6) {
            RoundedRectangle(cornerRadius: 4).fill(c).frame(width: 14, height: 14)
            Text(t).font(.system(size: 15)).foregroundStyle(GS.sub)
        }
    }
}

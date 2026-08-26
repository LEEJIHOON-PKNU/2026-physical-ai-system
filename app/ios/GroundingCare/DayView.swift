import SwiftUI

/// 오늘 하루. 그래프 대신 문장으로 읽어 준다.
struct DayView: View {
    @EnvironmentObject var feed: Feed

    var body: some View {
        ScrollView {
            VStack(spacing: 18) {
                Panel("오늘 하루") {
                    if feed.room.day.isEmpty {
                        Text("아직 쌓인 기록이 없어요.").font(.system(size: 18)).foregroundStyle(GS.sub)
                    } else {
                        Text(sentence)
                            .font(.system(size: 20)).foregroundStyle(GS.ink)
                            .fixedSize(horizontal: false, vertical: true)
                        Strip(day: feed.room.day)
                        HStack(spacing: 16) {
                            Dot(c: GS.live, t: "움직임")
                            Dot(c: GS.still, t: "쉬는 중")
                            Dot(c: GS.away, t: "집 비움")
                        }
                    }
                }

                Panel("있었던 일") {
                    if feed.room.events.isEmpty {
                        Text("특별한 일이 없었어요. 좋은 소식입니다.")
                            .font(.system(size: 18)).foregroundStyle(GS.sub)
                    }
                    ForEach(feed.room.events.prefix(20)) { e in
                        HStack(alignment: .top, spacing: 12) {
                            Text(hhmm(e.t))
                                .font(.system(size: 16, weight: .bold, design: .rounded))
                                .foregroundStyle(GS.sub).frame(width: 54, alignment: .leading)
                            Text(Words.event(e.kind, fallback: e.text))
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
        .refreshable { await feed.poll() }
    }

    /// 띠를 읽어 한 문장으로 만든다. 숫자를 세는 대신 사람이 말하듯.
    private var sentence: String {
        let day = feed.room.day
        let moving = day.filter { $0.kind == .moving }.count
        let away = day.filter { $0.kind == .absent }.count
        let total = max(1, day.count)
        let outPct = away * 100 / total
        let movePct = moving * 100 / total

        if outPct > 60 { return "오늘은 밖에 계신 시간이 길었어요." }
        if movePct > 35 { return "오늘은 평소보다 많이 움직이셨어요." }
        if movePct < 8 { return "오늘은 거의 쉬면서 보내셨어요." }
        return "오늘은 평소처럼 지내셨어요."
    }
}

private struct Strip: View {
    let day: [Feed.Room.Slice]
    var body: some View {
        VStack(spacing: 8) {
            GeometryReader { geo in
                HStack(spacing: 1) {
                    ForEach(Array(day.enumerated()), id: \.offset) { _, s in
                        Rectangle().fill(GS.tint(s.kind))
                    }
                }
                .frame(width: geo.size.width)
            }
            .frame(height: 34)
            .clipShape(RoundedRectangle(cornerRadius: 10, style: .continuous))
            HStack {
                Text(day.first.map { hhmm($0.t) } ?? "").font(.system(size: 14)).foregroundStyle(GS.sub)
                Spacer()
                Text(day.last.map { hhmm($0.t) } ?? "").font(.system(size: 14)).foregroundStyle(GS.sub)
            }
        }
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

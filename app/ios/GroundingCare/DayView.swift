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
                    ForEach(grouped.prefix(12)) { g in
                        HStack(alignment: .top, spacing: 12) {
                            Text(hhmm(g.t))
                                .font(.system(size: 16, weight: .bold, design: .rounded))
                                .foregroundStyle(GS.sub).frame(width: 54, alignment: .leading)
                            Text(g.text)
                                .font(.system(size: 18)).foregroundStyle(GS.ink)
                                .fixedSize(horizontal: false, vertical: true)
                            Spacer(minLength: 0)
                            if g.count > 1 {
                                Text("\(g.count)번")
                                    .font(.system(size: 14, weight: .bold))
                                    .foregroundStyle(GS.sub)
                                    .padding(.horizontal, 9).padding(.vertical, 4)
                                    .background(GS.bg, in: Capsule())
                            }
                        }
                        .padding(.vertical, 5)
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

    struct Group: Identifiable { var id: String; var t: Double; var text: String; var count: Int }

    /// 같은 일이 잇달아 나오면 한 줄로 묶는다. 그러지 않으면 같은 문장이 열 줄씩 쌓인다.
    private var grouped: [Group] {
        var out: [Group] = []
        for e in feed.room.events {
            let text = Words.event(e.kind, fallback: e.text)
            if var last = out.last, last.text == text {
                last.count += 1
                out[out.count - 1] = last
            } else {
                out.append(Group(id: e.id, t: e.t, text: text, count: 1))
            }
        }
        return out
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

    private var spanText: String {
        guard let first = day.first?.t, let last = day.last?.t, last > first else { return "" }
        let h = Int((last - first) / 3600)
        return h >= 1 ? "\(h)시간 전" : "조금 전"
    }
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
            // 절대 시각을 양끝에 박으면 화면 시계와 어긋나 보인다. 상대로 말한다.
            HStack {
                Text(spanText).font(.system(size: 14)).foregroundStyle(GS.sub)
                Spacer()
                Text("지금").font(.system(size: 14, weight: .semibold)).foregroundStyle(GS.sub)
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

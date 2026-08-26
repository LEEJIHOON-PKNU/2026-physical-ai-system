import SwiftUI

// 화면 전체가 쓰는 색과 틀. 흰 바탕에 카드를 얹고, 색은 상태를 말할 때만 쓴다.

enum GS {
    static let bg = Color(red: 0.973, green: 0.976, blue: 0.980)
    static let card = Color.white
    static let ink = Color(red: 0.043, green: 0.071, blue: 0.125)
    static let sub = Color(red: 0.420, green: 0.447, blue: 0.502)
    static let hair = Color(red: 0.925, green: 0.937, blue: 0.949)
    static let accent = Color(red: 0.043, green: 0.478, blue: 0.333)

    static let live = Color(red: 0.063, green: 0.647, blue: 0.443)   // 활동
    static let still = Color(red: 0.145, green: 0.388, blue: 0.922)  // 재실 정지
    static let away = Color(red: 0.392, green: 0.451, blue: 0.525)   // 부재
    static let danger = Color(red: 0.863, green: 0.149, blue: 0.149) // 낙상

    static func tint(_ s: RoomStateKind) -> Color {
        switch s {
        case .moving: return live
        case .present_still: return still
        case .absent: return away
        case .fall_suspect: return danger
        }
    }

    /// 상태를 한 줄로 풀어 준다. 화면에서 이 문장이 제목보다 더 많이 읽힌다.
    static func hint(_ s: RoomStateKind) -> String {
        switch s {
        case .moving: return "집 안에서 움직이고 계십니다."
        case .present_still: return "집 안에 계시고 지금은 가만히 있습니다."
        case .absent: return "집 안에 사람이 잡히지 않습니다."
        case .fall_suspect: return "쓰러졌을 수 있습니다. 지금 확인이 필요합니다."
        }
    }
}

/// 흰 카드 하나. 제목은 없어도 된다.
struct Panel<Content: View>: View {
    var title: String? = nil
    var trailing: AnyView? = nil
    @ViewBuilder var content: Content

    init(_ title: String? = nil, @ViewBuilder content: () -> Content) {
        self.title = title; self.content = content(); self.trailing = nil
    }
    init<T: View>(_ title: String, trailing: T, @ViewBuilder content: () -> Content) {
        self.title = title; self.content = content(); self.trailing = AnyView(trailing)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            if let title {
                HStack {
                    Text(title).font(.system(size: 17, weight: .bold)).foregroundStyle(GS.ink)
                    Spacer()
                    trailing
                }
            }
            content
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(18)
        .background(GS.card, in: RoundedRectangle(cornerRadius: 22, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: 22, style: .continuous).stroke(GS.hair, lineWidth: 1))
        .shadow(color: .black.opacity(0.035), radius: 10, y: 3)
    }
}

/// 숫자 하나를 크게. 값이 없을 때도 자리를 지킨다.
struct Stat: View {
    let label: String
    let value: String
    var unit: String? = nil
    var tint: Color = GS.ink

    var body: some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(label).font(.system(size: 12, weight: .medium)).foregroundStyle(GS.sub)
            HStack(alignment: .firstTextBaseline, spacing: 2) {
                Text(value).font(.system(size: 22, weight: .bold, design: .rounded)).foregroundStyle(tint)
                if let unit { Text(unit).font(.system(size: 12, weight: .semibold)).foregroundStyle(GS.sub) }
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.vertical, 12).padding(.horizontal, 14)
        .background(GS.bg, in: RoundedRectangle(cornerRadius: 14, style: .continuous))
    }
}

/// 0~1 값을 가로 막대로.
struct Meter: View {
    let value: Double
    var tint: Color = GS.accent

    var body: some View {
        GeometryReader { geo in
            ZStack(alignment: .leading) {
                Capsule().fill(GS.hair)
                Capsule().fill(tint)
                    .frame(width: max(4, geo.size.width * min(1, max(0, value))))
                    .animation(.easeOut(duration: 0.4), value: value)
            }
        }
        .frame(height: 8)
    }
}

/// 살아 움직이는 선. 화면을 미러링할 때 이게 있어야 "지금 재고 있다"가 보인다.
struct Sparkline: View {
    let values: [Double]
    var tint: Color = GS.accent

    var body: some View {
        GeometryReader { geo in
            let pts = values.suffix(120).map { $0 }
            let hi = max(pts.max() ?? 1, 0.0001)
            let step = pts.count > 1 ? geo.size.width / CGFloat(pts.count - 1) : geo.size.width

            ZStack {
                if pts.count > 1 {
                    let path = Path { p in
                        for (i, v) in pts.enumerated() {
                            let x = CGFloat(i) * step
                            let y = geo.size.height * (1 - CGFloat(min(1, v / hi))) * 0.92 + 2
                            i == 0 ? p.move(to: .init(x: x, y: y)) : p.addLine(to: .init(x: x, y: y))
                        }
                    }
                    path.stroke(tint, style: StrokeStyle(lineWidth: 2.2, lineCap: .round, lineJoin: .round))
                    path.strokedPath(.init(lineWidth: 2.2))
                        .fill(tint.opacity(0.0))
                    Path { p in
                        p.addPath(path)
                        p.addLine(to: .init(x: geo.size.width, y: geo.size.height))
                        p.addLine(to: .init(x: 0, y: geo.size.height))
                        p.closeSubpath()
                    }
                    .fill(LinearGradient(colors: [tint.opacity(0.18), tint.opacity(0.0)],
                                         startPoint: .top, endPoint: .bottom))
                } else {
                    Text("값을 기다리는 중").font(.footnote).foregroundStyle(GS.sub)
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                }
            }
        }
    }
}

/// 연결 여부를 한눈에.
struct LiveDot: View {
    let on: Bool
    @State private var pulse = false

    var body: some View {
        ZStack {
            if on {
                Circle().fill(GS.live.opacity(0.28))
                    .frame(width: 18, height: 18)
                    .scaleEffect(pulse ? 1.0 : 0.55)
                    .opacity(pulse ? 0 : 1)
                    .animation(.easeOut(duration: 1.4).repeatForever(autoreverses: false), value: pulse)
            }
            Circle().fill(on ? GS.live : GS.sub.opacity(0.45)).frame(width: 8, height: 8)
        }
        .frame(width: 18, height: 18)
        .onAppear { pulse = true }
    }
}

func hhmm(_ t: Double) -> String {
    guard t > 0 else { return "—" }
    let f = DateFormatter(); f.dateFormat = "HH:mm"
    return f.string(from: Date(timeIntervalSince1970: t))
}

func hhmmss(_ d: Date) -> String {
    let f = DateFormatter(); f.dateFormat = "HH:mm:ss"
    return f.string(from: d)
}

func secondsKo(_ s: Int) -> String {
    if s < 60 { return "\(s)초" }
    if s < 3600 { return "\(s / 60)분" }
    return "\(s / 3600)시간 \((s % 3600) / 60)분"
}


/// 값이 아직 없을 때 자리를 지키는 한 줄.
struct Placeholder: View {
    let text: String
    var body: some View {
        Text(text).font(.system(size: 15)).foregroundStyle(GS.sub)
            .frame(maxWidth: .infinity, alignment: .leading)
    }
}

/// 사건 한 줄. 설치 화면에서 쓴다.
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

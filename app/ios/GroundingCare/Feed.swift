import Foundation
import Combine

/// 상태를 받아 오는 곳 하나.
///
/// 두 가지 길을 다 받는다.
///   1) 서비스 주소  https://…/api/room?k=코드   — 어디에 있든 된다. 이게 기본이다.
///   2) 같은 인터넷의 센서  http://192.168.0.5:8000 — 집 안에서만. 설치할 때 쓴다.
/// 어느 쪽이든 화면에는 같은 값이 뜬다.
@MainActor
final class Feed: ObservableObject {
    @Published var source: String { didSet { UserDefaults.standard.set(source, forKey: "feedSource") } }
    @Published var connected = false
    @Published var room = Room.empty
    @Published var lastError: String?

    private var timer: Timer?
    private var lastKind: RoomStateKind?

    /// 화면이 쓰는 값. 어느 길로 왔든 여기로 모인다.
    struct Room: Equatable {
        var kind: RoomStateKind
        var home: String
        var since: Double
        var updated: Double
        var nodes: Int
        var events: [Item]
        var day: [Slice]

        struct Item: Identifiable, Equatable { var id: String; var t: Double; var kind: String; var text: String }
        struct Slice: Equatable { var t: Double; var kind: RoomStateKind }

        static let empty = Room(kind: .absent, home: "우리 집", since: 0, updated: 0, nodes: 0, events: [], day: [])
    }

    init() {
        // 처음 켰을 때는 앱에 박아 둔 주소로 시작한다. 사용자가 칠 것이 없다.
        source = UserDefaults.standard.string(forKey: "feedSource") ?? GS_DEFAULT_LINK
        timer = Timer.scheduledTimer(withTimeInterval: 2.0, repeats: true) { [weak self] _ in
            Task { await self?.poll() }
        }
        Task { await poll() }
    }

    var isService: Bool { source.contains("/api/room") }

    func poll() async {
        guard !source.isEmpty else { connected = false; return }
        if isService { await pollService() } else { await pollSensor() }
    }

    // MARK: - 서비스 (어디서나)

    private struct RoomPayload: Decodable {
        struct Event: Decodable { var id: String; var t: Double; var kind: String; var message: String }
        struct Point: Decodable { var t: Double; var status: String }
        var home: String
        var status: String
        var since: Double
        var updated: Double
        var online: Bool
        var nodes: Int
        var events: [Event]
        var timeline: [Point]
    }

    private func pollService() async {
        guard let url = URL(string: source), let p: RoomPayload = await fetch(url) else {
            connected = false; return
        }
        connected = p.online
        room = Room(
            kind: Self.kind(fromCare: p.status),
            home: p.home,
            since: p.since,
            updated: p.updated,
            nodes: p.nodes,
            events: p.events.map { .init(id: $0.id, t: $0.t, kind: $0.kind, text: $0.message) },
            day: Self.buckets(p.timeline.map { (t: $0.t, kind: Self.kind(fromCare: $0.status)) })
        )
        announce()
        lastError = nil
    }

    /// 상태가 자주 튀면 띠가 바코드처럼 보인다. 하루를 48칸으로 묶고
    /// 칸마다 가장 오래 있었던 상태로 칠한다.
    private static func buckets(_ pts: [(t: Double, kind: RoomStateKind)], count: Int = 48) -> [Room.Slice] {
        guard let first = pts.first?.t, let last = pts.last?.t, last > first else {
            return pts.map { .init(t: $0.t, kind: $0.kind) }
        }
        let width = (last - first) / Double(count)
        var out: [Room.Slice] = []
        for i in 0..<count {
            let a = first + Double(i) * width, b = a + width
            let inside = pts.filter { $0.t >= a && $0.t < b }
            let kind: RoomStateKind
            if inside.isEmpty {
                kind = out.last?.kind ?? .absent          // 값이 없으면 앞 칸을 이어 간다
            } else if inside.contains(where: { $0.kind == .fall_suspect }) {
                kind = .fall_suspect                      // 위험은 한 번이라도 있으면 보여 준다
            } else {
                var tally: [RoomStateKind: Int] = [:]
                inside.forEach { tally[$0.kind, default: 0] += 1 }
                kind = tally.max { $0.value < $1.value }?.key ?? .absent
            }
            out.append(.init(t: a, kind: kind))
        }
        return out
    }

    /// 서비스는 상태를 세 가지로 줄여서 준다. 화면 쪽 이름으로 되돌린다.
    private static func kind(fromCare s: String) -> RoomStateKind {
        switch s {
        case "fall_risk": return .fall_suspect
        case "away": return .absent
        case "active": return .moving
        default: return .present_still
        }
    }

    // MARK: - 같은 인터넷의 센서 (설치용)

    private func pollSensor() async {
        guard let url = URL(string: source + "/api/state"), let s: RoomState = await fetch(url) else {
            connected = false; return
        }
        connected = true
        var events = room.events
        if let list: [HubEvent] = await fetch(URL(string: source + "/api/events?minutes=1440&limit=20")!) {
            events = list.map { .init(id: $0.id, t: $0.t, kind: $0.kind, text: $0.message) }
        }
        room = Room(kind: s.state, home: "우리 집", since: s.t, updated: s.t,
                    nodes: s.nodes_online ?? 0, events: events, day: room.day)
        announce()
        lastError = nil
    }

    // MARK: - 공통

    private func announce() {
        if room.kind == .fall_suspect && lastKind != .fall_suspect {
            Notifier.fallAlertSimple()
        }
        // 잠금화면에도 같은 값을 올린다. 폰을 켜지 않아도 보인다.
        if connected { LiveActivityManager.shared.apply(kind: room.kind.rawValue, home: room.home) }
        lastKind = room.kind
    }

    private func fetch<T: Decodable>(_ url: URL) async -> T? {
        var req = URLRequest(url: url)
        req.timeoutInterval = 4
        req.cachePolicy = .reloadIgnoringLocalCacheData
        guard let (data, resp) = try? await URLSession.shared.data(for: req),
              let http = resp as? HTTPURLResponse, http.statusCode == 200 else { return nil }
        return try? JSONDecoder().decode(T.self, from: data)
    }

    /// 사용자가 넣은 문자열을 쓸 수 있는 주소로 다듬는다.
    /// 링크를 통째로 넣어도 되고, 코드만 넣어도 되고, 집 안 주소를 넣어도 된다.
    static func normalize(_ raw: String, serviceBase: String?) -> String {
        var v = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        if v.isEmpty { return "" }
        if v.contains("/api/room") { return v }                       // 링크를 그대로 넣었다
        if !v.contains("://") && !v.contains(".") && !v.contains(":") {
            // 코드만 넣었다. 서비스 주소가 있으면 거기에 붙인다.
            if let b = serviceBase, !b.isEmpty { return "\(b)/api/room?k=\(v)" }
            return v
        }
        if !v.hasPrefix("http") { v = "http://" + v }
        while v.hasSuffix("/") { v.removeLast() }
        return v
    }
}

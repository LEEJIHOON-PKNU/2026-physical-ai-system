import Foundation
import Darwin

/// 같은 Wi-Fi 를 훑어 허브를 찾는다.
///
/// 주소를 손으로 치게 두면 시연장에서 반드시 한 번은 막힌다. 폰이 붙어 있는 망의
/// 대역을 알아낸 다음, 그 대역의 주소마다 /api/state 를 짧게 두드려 본다.
/// 답하는 곳이 허브다.
@MainActor
final class Discovery: ObservableObject {
    @Published var scanning = false
    @Published var found: [Found] = []
    @Published var progress: Double = 0

    struct Found: Identifiable, Equatable {
        var url: String
        var label: String
        var id: String { url }
    }

    /// 랩 스테이션은 8000, ESP 허브는 80 으로 답한다.
    private let ports = [8000, 80]

    func scan() async {
        guard !scanning else { return }
        scanning = true; found = []; progress = 0
        defer { scanning = false; progress = 1 }

        guard let prefix = Self.subnetPrefix() else { return }

        var candidates: [String] = []
        for p in ports {
            for host in 1...254 { candidates.append("http://\(prefix).\(host):\(p)") }
        }
        // mDNS 이름도 같이 본다. ESP 허브는 이쪽이 먼저 걸린다.
        candidates.insert("http://groundingsense.local", at: 0)

        let total = Double(candidates.count)
        var done = 0.0

        await withTaskGroup(of: Found?.self) { group in
            var running = 0
            var iterator = candidates.makeIterator()

            func addNext() {
                guard let c = iterator.next() else { return }
                running += 1
                group.addTask { await Self.probe(c) }
            }
            for _ in 0..<40 { addNext() }

            while let result = await group.next() {
                running -= 1
                done += 1
                progress = done / total
                if let r = result, !found.contains(r) { found.append(r) }
                addNext()
            }
        }
    }

    /// 한 곳을 짧게 두드려 본다. 허브면 상태 JSON 이 온다.
    private static func probe(_ base: String) async -> Found? {
        guard let url = URL(string: base + "/api/state") else { return nil }
        var req = URLRequest(url: url)
        req.timeoutInterval = 1.2
        req.cachePolicy = .reloadIgnoringLocalCacheData
        let cfg = URLSessionConfiguration.ephemeral
        cfg.timeoutIntervalForRequest = 1.2
        cfg.timeoutIntervalForResource = 1.5
        guard let (data, resp) = try? await URLSession(configuration: cfg).data(for: req),
              let http = resp as? HTTPURLResponse, http.statusCode == 200,
              let s = try? JSONDecoder().decode(RoomState.self, from: data) else { return nil }
        let who = base.contains(":8000") ? "랩 스테이션" : "허브"
        let nodes = s.nodes_online ?? 0
        return Found(url: base, label: "\(who) · 노드 \(nodes)대 · \(s.state.label)")
    }

    /// 이 폰이 붙어 있는 Wi-Fi 대역. 192.168.0.7 이면 "192.168.0" 을 돌려준다.
    static func subnetPrefix() -> String? {
        var addrs: UnsafeMutablePointer<ifaddrs>?
        guard getifaddrs(&addrs) == 0, let first = addrs else { return nil }
        defer { freeifaddrs(addrs) }

        var out: String?
        for ptr in sequence(first: first, next: { $0.pointee.ifa_next }) {
            let flags = Int32(ptr.pointee.ifa_flags)
            guard flags & IFF_UP == IFF_UP, flags & IFF_LOOPBACK == 0,
                  let sa = ptr.pointee.ifa_addr, sa.pointee.sa_family == UInt8(AF_INET) else { continue }
            let name = String(cString: ptr.pointee.ifa_name)
            guard name == "en0" || name.hasPrefix("en") else { continue }

            var host = [CChar](repeating: 0, count: Int(NI_MAXHOST))
            guard getnameinfo(sa, socklen_t(sa.pointee.sa_len), &host, socklen_t(host.count),
                              nil, 0, NI_NUMERICHOST) == 0 else { continue }
            let ip = String(cString: host)
            let parts = ip.split(separator: ".")
            if parts.count == 4 { out = parts.prefix(3).joined(separator: "."); break }
        }
        return out
    }
}

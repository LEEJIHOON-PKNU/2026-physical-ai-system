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
    /// 이 폰이 어느 망에 있는지. 화면에 그대로 보여 준다.
    /// 여기가 비어 있거나 노트북과 앞자리가 다르면 그게 원인이다.
    @Published var myIP: String = ""
    @Published var note: String = ""

    struct Found: Identifiable, Equatable {
        var url: String
        var label: String
        var id: String { url }
    }

    /// 랩 스테이션은 8000, ESP 허브는 80 으로 답한다.
    private let ports = [8000, 80]

    /// 세션을 하나만 만들어 돌려 쓴다. 주소마다 새로 만들면 금방 막힌다.
    private static let session: URLSession = {
        let cfg = URLSessionConfiguration.ephemeral
        cfg.timeoutIntervalForRequest = 1.2
        cfg.timeoutIntervalForResource = 1.6
        cfg.httpMaximumConnectionsPerHost = 6
        cfg.waitsForConnectivity = false
        return URLSession(configuration: cfg)
    }()

    /// 한 번 훑고, 아무것도 없으면 한 번 더 훑는다.
    /// iOS 는 로컬 네트워크 권한을 물어보면서 그 순간의 요청을 실패시킨다.
    /// 허용을 누른 직후 다시 훑어야 비로소 보인다.
    func scan() async {
        await pass()
        if found.isEmpty {
            note = "권한을 허용하셨다면 한 번 더 찾아볼게요…"
            try? await Task.sleep(for: .seconds(1))
            await pass()
        }
        if found.isEmpty {
            note = myIP.isEmpty
                ? "이 폰이 Wi-Fi 에 붙어 있지 않은 것 같아요."
                : "이 폰은 \(myIP) 에 있어요. 노트북도 같은 앞자리인지 확인해 주세요."
        } else {
            note = ""
        }
    }

    private func pass() async {
        guard !scanning else { return }
        scanning = true; found = []; progress = 0
        defer { scanning = false; progress = 1 }

        myIP = Self.myAddress() ?? ""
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
        guard let (data, resp) = try? await session.data(for: req),
              let http = resp as? HTTPURLResponse, http.statusCode == 200,
              let s = try? JSONDecoder().decode(RoomState.self, from: data) else { return nil }
        let who = base.contains(":8000") ? "랩 스테이션" : "허브"
        let nodes = s.nodes_online ?? 0
        return Found(url: base, label: "\(who) · 노드 \(nodes)대 · \(s.state.label)")
    }

    /// 이 폰이 붙어 있는 Wi-Fi 대역. 192.168.0.7 이면 "192.168.0" 을 돌려준다.
    static func subnetPrefix() -> String? {
        guard let ip = myAddress() else { return nil }
        let parts = ip.split(separator: ".")
        return parts.count == 4 ? parts.prefix(3).joined(separator: ".") : nil
    }

    /// 이 폰의 Wi-Fi 주소.
    static func myAddress() -> String? {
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
            out = String(cString: host)
            break
        }
        return out
    }
}

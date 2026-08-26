import Foundation
import Combine

/// Talks to hub/gsense/api.py over REST + WebSocket (URLSession only, no third-party deps).
@MainActor
final class HubClient: ObservableObject {
    @Published var baseURL: String {
        didSet { UserDefaults.standard.set(baseURL, forKey: "hubURL"); reconnect() }
    }
    @Published var connected = false
    @Published var state: RoomState = .placeholder
    @Published var nodes: [NodeInfo] = []
    @Published var events: [HubEvent] = []
    @Published var timeline: [TimelineBucket] = []
    @Published var history: [(Date, Double)] = []
    @Published var lastError: String?

    private var task: URLSessionWebSocketTask?
    private var session = URLSession(configuration: .default)
    private var retryDelay: TimeInterval = 1
    private var pollTimer: Timer?

    init() {
        baseURL = UserDefaults.standard.string(forKey: "hubURL") ?? "http://groundingsense.local"
        connect()
        // Polling works against both hubs (ESP hub: HTTP only; lab station: HTTP + WS).
        pollTimer = Timer.scheduledTimer(withTimeInterval: 1.0, repeats: true) { [weak self] _ in
            guard let self else { return }
            Task { await self.pollState() }
            self.pollTick += 1
            if self.pollTick % 3 == 0 { Task { await self.pollNodes() } }
            if self.pollTick % 10 == 0 { Task { await self.refreshEvents(); await self.refreshTimeline() } }
        }
    }

    private var pollTick = 0
    private var wsFailures = 0

    func pollState() async {
        if let s: RoomState = try? await get("/api/state") {
            apply(state: s)
            connected = true
        } else if !wsConnected {
            connected = false
        }
    }

    func pollNodes() async {
        struct N: Decodable { var nodes: [String: NodeInfo] }
        if let n: N = try? await get("/api/nodes") { nodes = n.nodes.values.sorted { $0.node_id < $1.node_id } }
    }

    private var wsConnected = false

    private func apply(state s: RoomState) {
        let wasFall = state.state == .fall_suspect
        let changed = s.t != state.t
        state = s
        if changed {
            history.append((Date(), s.motion_index))
            if history.count > 600 { history.removeFirst(history.count - 600) }
        }
        if s.state == .fall_suspect && !wasFall { Notifier.fallAlert(s) }
        LiveActivityManager.shared.update(with: s)
    }

    // MARK: - WebSocket
    func connect() {
        guard wsFailures < 3, let url = URL(string: baseURL.replacingOccurrences(of: "http", with: "ws") + "/ws") else { return }
        task?.cancel(with: .goingAway, reason: nil)
        let t = session.webSocketTask(with: url)
        task = t
        t.resume()
        receive()
        Task { await refreshEvents(); await refreshTimeline() }
    }

    func reconnect() { retryDelay = 1; wsFailures = 0; wsConnected = false; connect() }

    private func receive() {
        task?.receive { [weak self] result in
            Task { @MainActor in
                guard let self else { return }
                switch result {
                case .failure(let err):
                    self.wsConnected = false
                    self.wsFailures += 1
                    self.lastError = self.wsFailures >= 3 ? nil : err.localizedDescription   // ESP hub: no WS, polling only
                    self.scheduleRetry()
                case .success(let msg):
                    self.wsConnected = true
                    if case .string(let s) = msg, let data = s.data(using: .utf8) { self.handle(data) }
                    self.receive()
                }
            }
        }
    }

    private func scheduleRetry() {
        let d = retryDelay
        retryDelay = min(retryDelay * 2, 15)
        DispatchQueue.main.asyncAfter(deadline: .now() + d) { [weak self] in self?.connect() }
    }

    private struct Envelope: Decodable {
        var type: String
        var state: RoomState?
        var nodes: [String: NodeInfo]?
        var event: HubEvent?
    }

    private func handle(_ data: Data) {
        let dec = JSONDecoder()
        guard let env = try? dec.decode(Envelope.self, from: data) else { return }
        switch env.type {
        case "hello", "state":
            if let s = env.state { apply(state: s) }
            if let n = env.nodes { nodes = n.values.sorted { $0.node_id < $1.node_id } }
        case "nodes":
            if let n = env.nodes { nodes = n.values.sorted { $0.node_id < $1.node_id } }
        case "event":
            if let e = env.event {
                events.removeAll { $0.id == e.id }
                events.insert(e, at: 0)
            }
        default: break
        }
    }

    // MARK: - REST
    private func get<T: Decodable>(_ path: String) async throws -> T {
        guard let url = URL(string: baseURL + path) else { throw URLError(.badURL) }
        let (data, _) = try await session.data(from: url)
        return try JSONDecoder().decode(T.self, from: data)
    }

    private func post<T: Decodable>(_ path: String, body: [String: Any] = [:]) async throws -> T {
        guard let url = URL(string: baseURL + path) else { throw URLError(.badURL) }
        var req = URLRequest(url: url)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try JSONSerialization.data(withJSONObject: body)
        let (data, _) = try await session.data(for: req)
        return try JSONDecoder().decode(T.self, from: data)
    }

    func refreshEvents() async {
        if let e: [HubEvent] = try? await get("/api/events?minutes=1440&limit=100") { events = e }
    }

    func refreshTimeline(minutes: Int = 180) async {
        if let t: [TimelineBucket] = try? await get("/api/timeline?minutes=\(minutes)&step_s=300") { timeline = t }
    }

    /// 화면의 "괜찮습니다". 열려 있는 경보를 한 번에 닫는다.
    func ackAll() async {
        for e in events where !e.ack { await ack(e) }
        await refreshEvents()
    }

    func ack(_ event: HubEvent) async {
        struct R: Decodable { var ok: Bool }
        _ = try? await post("/api/events/\(event.id)/ack?note=iphone") as R
        await refreshEvents()
    }

    func startRecording(name: String) async {
        struct R: Decodable { var ok: Bool }
        _ = try? await post("/api/record/start", body: ["name": name]) as R
    }

    func stopRecording() async {
        struct R: Decodable { var ok: Bool }
        _ = try? await post("/api/record/stop") as R
    }

    func label(_ label: String) async {
        struct R: Decodable { var ok: Bool }
        _ = try? await post("/api/labels", body: ["label": label, "source": "iphone"]) as R
    }

    /// v0.7: 허브에 연결된 상태에서 Wi-Fi 바꾸기 (학교로 가져가기 전). 허브는 저장 즉시 새 Wi-Fi로 옮겨 간다.
    func setWifi(ssid: String, pass: String) async -> Bool {
        guard let url = URL(string: baseURL + "/api/wifi") else { return false }
        var req = URLRequest(url: url); req.httpMethod = "POST"; req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try? JSONSerialization.data(withJSONObject: ["ssid": ssid, "pass": pass])
        do { let (_, r) = try await URLSession.shared.data(for: req); return (r as? HTTPURLResponse)?.statusCode == 200 } catch { return true }   // 허브가 바로 끊으면 응답이 없을 수 있음
    }
    /// 허브가 보는 주변 Wi-Fi 목록 (허브 /setup 페이지의 option 값을 긁는다)
    func hubWifiList() async -> [String] {
        guard let url = URL(string: baseURL + "/setup") else { return [] }
        guard let (d, _) = try? await URLSession.shared.data(from: url), let html = String(data: d, encoding: .utf8) else { return [] }
        var out: [String] = []
        for part in html.components(separatedBy: "<option value=\"").dropFirst() { if let q = part.firstIndex(of: "\"") { let v = String(part[..<q]); if !v.isEmpty { out.append(v) } } }
        return out
    }
}

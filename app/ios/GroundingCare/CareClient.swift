import Foundation
import Combine

/// 케어 사이트(클라우드)와 이야기한다.
///
/// 허브는 집 공유기를 통해 사이트로 상태를 올리므로, 이 앱은 집 Wi-Fi 밖에서도
/// 같은 값을 본다. 허브에 직접 붙는 `HubClient` 는 장비 점검용으로 남겨 둔다.
@MainActor
final class CareClient: ObservableObject {
    @Published var baseURL: String { didSet { UserDefaults.standard.set(baseURL, forKey: "careURL") } }
    @Published var signedIn = false
    @Published var profile: CareProfile?
    @Published var status: CareStatusPayload?
    @Published var lastError: String?
    @Published var busy = false

    private var session: URLSession
    private var timer: Timer?
    private var lastStatus: CareStatus?

    init() {
        baseURL = UserDefaults.standard.string(forKey: "careURL") ?? "https://groundingsense.vercel.app"
        let cfg = URLSessionConfiguration.default
        cfg.httpCookieStorage = HTTPCookieStorage.shared     // 로그인 세션 쿠키를 그대로 쓴다
        cfg.httpShouldSetCookies = true
        cfg.requestCachePolicy = .reloadIgnoringLocalCacheData
        session = URLSession(configuration: cfg)
        Task { await refresh() }
        timer = Timer.scheduledTimer(withTimeInterval: 3.0, repeats: true) { [weak self] _ in
            Task { await self?.pollStatus() }
        }
    }

    // MARK: - 로그인
    func login(phone: String, password: String) async -> Bool {
        busy = true; defer { busy = false }
        do {
            let _: OkProfile = try await post("/api/auth/login", ["phone": phone, "password": password])
            await refresh()
            return true
        } catch {
            lastError = message(of: error)
            return false
        }
    }

    func logout() async {
        _ = try? await post("/api/auth/logout", [:]) as Ok
        signedIn = false; profile = nil; status = nil
    }

    func refresh() async {
        do {
            let me: MePayload = try await get("/api/me")
            profile = me.profile
            status = me.status
            signedIn = true
            apply(me.status)
        } catch {
            signedIn = false
        }
    }

    func pollStatus() async {
        guard signedIn else { return }
        if let s: CareStatusPayload = try? await get("/api/status") {
            status = s
            apply(s)
        }
    }

    private func apply(_ s: CareStatusPayload) {
        LiveActivityManager.shared.updateCare(status: s.status.rawValue)
        if s.status == .fall_risk && lastStatus != .fall_risk {
            Notifier.fallAlertCare(remain: s.alert?.remain_s ?? 0)
        }
        lastStatus = s.status
    }

    // MARK: - 동작
    func ack(_ alertId: String) async {
        _ = try? await post("/api/alerts/\(alertId)/ack", ["by": "아이폰"]) as Ok
        await refresh()
    }

    func emergency(note: String) async -> CareReport? {
        busy = true; defer { busy = false }
        do {
            let r: EmergencyResponse = try await post("/api/emergency", ["note": note])
            await refresh()
            return r.report
        } catch {
            lastError = message(of: error)
            return nil
        }
    }

    /// 기록 화면이 쓰는 전체 묶음.
    func me() async -> MePayload? {
        try? await get("/api/me")
    }

    // MARK: - 통신
    private struct Ok: Decodable { var ok: Bool? }
    private struct OkProfile: Decodable { var ok: Bool }

    private func get<T: Decodable>(_ path: String) async throws -> T {
        guard let url = URL(string: baseURL + path) else { throw URLError(.badURL) }
        let (data, resp) = try await session.data(from: url)
        try check(resp, data)
        return try JSONDecoder().decode(T.self, from: data)
    }

    @discardableResult
    private func post<T: Decodable>(_ path: String, _ body: [String: Any]) async throws -> T {
        guard let url = URL(string: baseURL + path) else { throw URLError(.badURL) }
        var req = URLRequest(url: url)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try JSONSerialization.data(withJSONObject: body)
        let (data, resp) = try await session.data(for: req)
        try check(resp, data)
        return try JSONDecoder().decode(T.self, from: data)
    }

    private struct ApiError: Decodable, Error { var error: String }

    private func check(_ resp: URLResponse, _ data: Data) throws {
        guard let http = resp as? HTTPURLResponse, !(200...299).contains(http.statusCode) else { return }
        if let e = try? JSONDecoder().decode(ApiError.self, from: data) { throw e }
        throw URLError(.badServerResponse)
    }

    private func message(of error: Error) -> String {
        if let e = error as? ApiError { return e.error }
        return "연결하지 못했습니다. 인터넷을 확인해 주세요."
    }
}

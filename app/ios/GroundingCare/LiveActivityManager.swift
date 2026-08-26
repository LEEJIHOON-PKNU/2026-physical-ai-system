import Foundation
#if os(iOS) && canImport(ActivityKit)
import ActivityKit
#endif

/// Keeps one Live Activity (Lock Screen / Dynamic Island) in sync with the room state.
@MainActor
final class LiveActivityManager {
    static let shared = LiveActivityManager()
    #if os(iOS) && canImport(ActivityKit)
    private var activity: Activity<CareActivityAttributes>?
    #endif

    func start(home: String = "우리 집") {
        #if os(iOS) && canImport(ActivityKit)
        guard ActivityAuthorizationInfo().areActivitiesEnabled, activity == nil else { return }
        let attrs = CareActivityAttributes(home: home)
        let content = ActivityContent(state: CareActivityAttributes.ContentState(state: "absent", activity: "empty", motion: 0, updated: Date()), staleDate: nil)
        activity = try? Activity.request(attributes: attrs, content: content, pushType: nil)
        #endif
    }

    func update(with s: RoomState) {
        #if os(iOS) && canImport(ActivityKit)
        guard let activity else { return }
        let st = CareActivityAttributes.ContentState(state: s.state.rawValue, activity: s.activity, motion: s.motion_index, updated: Date())
        Task { await activity.update(ActivityContent(state: st, staleDate: Date().addingTimeInterval(120))) }
        #endif
    }

    /// 케어 사이트에서 온 세 가지 상태를 잠금화면 위젯에 반영한다.
    func updateCare(status: String) {
        #if os(iOS) && canImport(ActivityKit)
        guard let activity else { return }
        let mapped = status == "fall_risk" ? "fall_suspect" : (status == "away" ? "absent" : "moving")
        let st = CareActivityAttributes.ContentState(state: mapped, activity: status, motion: 0, updated: Date())
        Task { await activity.update(ActivityContent(state: st, staleDate: Date().addingTimeInterval(300))) }
        #endif
    }

    func stop() {
        #if os(iOS) && canImport(ActivityKit)
        guard let activity else { return }
        Task { await activity.end(nil, dismissalPolicy: .immediate) }
        self.activity = nil
        #endif
    }
}

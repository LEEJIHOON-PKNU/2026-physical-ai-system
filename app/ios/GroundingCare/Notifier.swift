import Foundation
import UserNotifications
#if canImport(UIKit)
import UIKit
#endif

enum Notifier {
    static func requestPermission() {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound, .badge]) { _, _ in }
    }

    static func fallAlert(_ s: RoomState) {
        let content = UNMutableNotificationContent()
        content.title = "낙상 의심 감지"
        content.body = "급격한 움직임 후 장시간 정지가 감지되었습니다. 확인이 필요합니다."
        content.sound = .defaultCritical
        content.interruptionLevel = .timeSensitive
        let req = UNNotificationRequest(identifier: "fall-\(Int(s.t))", content: content, trigger: nil)
        UNUserNotificationCenter.current().add(req)
        #if canImport(UIKit)
        UINotificationFeedbackGenerator().notificationOccurred(.error)
        #endif
    }
}

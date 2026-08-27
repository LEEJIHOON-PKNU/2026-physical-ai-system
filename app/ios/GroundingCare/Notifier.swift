import Foundation
import UserNotifications
#if canImport(UIKit)
import UIKit
#endif

enum Notifier {
    static func requestPermission() {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound, .badge]) { _, _ in }
    }

    /// 케어 사이트가 알려 준 낙상. 앱이 열려 있거나 백그라운드일 때 울린다.
    /// 앱이 완전히 꺼져 있을 때의 경보는 홈 화면에 설치한 웹 앱(웹 푸시)이 맡는다.
    static func fallAlertCare(remain: Int) {
        let content = UNMutableNotificationContent()
        content.title = "낙상 위험 감지"
        content.body = remain > 0
            ? "\(remain)초 안에 확인하지 않으면 주소가 담긴 신고서가 자동으로 만들어집니다."
            : "낙상 감지. 신고서가 만들어졌습니다."
        content.sound = .defaultCritical
        content.interruptionLevel = .timeSensitive
        let req = UNNotificationRequest(identifier: "care-fall-\(Int(Date().timeIntervalSince1970))", content: content, trigger: nil)
        UNUserNotificationCenter.current().add(req)
        #if canImport(UIKit)
        UINotificationFeedbackGenerator().notificationOccurred(.error)
        #endif
    }

    /// 화면 어디서 왔든 같은 경보. 앱이 열려 있거나 백그라운드일 때 울린다.
    static func fallAlertSimple() {
        let c = UNMutableNotificationContent()
        c.title = "낙상 감지"
        c.body = "쓰러지신 뒤 움직임이 없습니다. 지금 확인해 주세요."
        c.sound = .defaultCritical
        c.interruptionLevel = .timeSensitive      // 집중 모드를 뚫고 뜬다
        UNUserNotificationCenter.current().add(
            UNNotificationRequest(identifier: "gs-fall-\(Int(Date().timeIntervalSince1970))", content: c, trigger: nil))
    }

    static func fallAlert(_ s: RoomState) {
        let content = UNMutableNotificationContent()
        content.title = "낙상 의심 감지"
        content.body = "쓰러진 뒤 오래 움직이지 않으셨습니다. 지금 확인해 주세요."
        content.sound = .defaultCritical
        content.interruptionLevel = .timeSensitive
        let req = UNNotificationRequest(identifier: "fall-\(Int(s.t))", content: content, trigger: nil)
        UNUserNotificationCenter.current().add(req)
        #if canImport(UIKit)
        UINotificationFeedbackGenerator().notificationOccurred(.error)
        #endif
    }
}

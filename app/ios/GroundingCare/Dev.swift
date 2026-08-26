import Foundation

/// 발표 자료를 만들려고 화면을 그대로 찍을 때 쓰는 스위치.
///
/// 시뮬레이터를 손으로 눌러 가며 찍으면 매번 달라진다. 실행 인자로 어느 화면을
/// 열지 정해 두면 스크립트가 같은 그림을 몇 번이고 뽑을 수 있다.
///   xcrun simctl launch booted kr.ac.pknu.grounding.care -gsSkipConnect YES -gsScreen day
enum Dev {
    static var skipConnect: Bool { UserDefaults.standard.bool(forKey: "gsSkipConnect") }
    static var showAdmin: Bool { UserDefaults.standard.bool(forKey: "gsAdmin") }
    /// "" | "day" | "device"
    static var screen: String { UserDefaults.standard.string(forKey: "gsScreen") ?? "" }
    static var tab: Int { UserDefaults.standard.integer(forKey: "gsTab") }
    /// 캡처할 때 권한 팝업이 화면을 덮지 않게 한다.
    static var noPrompt: Bool { UserDefaults.standard.bool(forKey: "gsNoPrompt") }
}

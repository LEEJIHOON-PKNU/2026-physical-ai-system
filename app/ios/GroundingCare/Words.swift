import SwiftUI

/// 화면에 나가는 말. 어려운 말을 쓰지 않는다.
/// 재실·부재·모션 지수 같은 말은 이 파일 밖으로 나가지 않는다.
enum Words {
    /// 큰 글씨로 한 줄.
    static func headline(_ s: RoomStateKind) -> String {
        switch s {
        case .moving: return "잘 계십니다"
        case .present_still: return "집에 계십니다"
        case .absent: return "집에 안 계십니다"
        case .fall_suspect: return "낙상 감지"
        }
    }

    /// 그 아래 한 줄. 무엇을 보고 그렇게 말하는지.
    static func detail(_ s: RoomStateKind) -> String {
        switch s {
        case .moving: return "방 안에서 움직이고 계세요."
        case .present_still: return "집에 계시고\n지금은 쉬고 계세요."
        case .absent: return "집 안에 아무도 없는 것 같아요."
        case .fall_suspect: return "쓰러지신 뒤 움직임이 없습니다.\n지금 확인해 주세요."
        }
    }

    static func symbol(_ s: RoomStateKind) -> String {
        switch s {
        case .moving: return "figure.walk"
        case .present_still: return "sofa.fill"
        case .absent: return "door.left.hand.closed"
        case .fall_suspect: return "exclamationmark.triangle.fill"
        }
    }

    /// 마지막으로 값이 온 때를 사람 말로.
    static func freshness(_ t: Double, connected: Bool) -> String {
        guard connected, t > 0 else { return "지금은 확인할 수 없어요" }
        let s = Int(Date().timeIntervalSince1970 - t)
        if s < 15 { return "방금 확인했어요" }
        if s < 60 { return "\(s)초 전에 확인했어요" }
        if s < 3600 { return "\(s / 60)분 전에 확인했어요" }
        return "\(s / 3600)시간 전에 확인했어요"
    }

    /// 모델이 부른 동작을 사람 말로. 빈 방이나 모르는 값이면 비워 둔다.
    static func activity(_ a: String) -> String {
        guard !a.isEmpty, a != "empty" else { return "" }
        return ACTIVITY_KO[a] ?? ""
    }

    /// 센서가 몇 개 살아 있는지. 숫자 하나만 말한다.
    static func sensors(_ n: Int) -> String {
        n > 0 ? "센서 \(n)개가 지켜보고 있어요" : "센서가 연결되지 않았어요"
    }

    /// 사건 한 줄을 쉬운 말로. 짧게 끊어야 목록이 읽힌다.
    static func event(_ kind: String, fallback: String) -> String {
        switch kind {
        case "fall_suspect", "fall": return "쓰러지셨을 수 있어요"
        case "presence", "present": return "집에 들어오셨어요"
        case "absent", "empty": return "집을 비우셨어요"
        case "inactive", "still": return "한참 움직임이 없었어요"
        case "checkin": return "안부 확인에 답이 없어요"
        case "intrusion": return "빈집에서 움직임이 있었어요"
        case "mismatch": return "확인이 필요해요"
        case "offline": return "센서가 조용해요"
        default: return fallback
        }
    }
}

import Foundation

// 케어 사이트(web/src/server) 의 JSON 과 같은 모양.
// 화면에 나오는 상태는 세 가지뿐이다. 무엇을 하고 있었는지는 서버에도 남지 않는다.

enum CareStatus: String, Codable {
    case active, away, fall_risk, unknown

    var label: String {
        switch self {
        case .active: return "활동 중"
        case .away: return "부재 중"
        case .fall_risk: return "낙상 위험"
        case .unknown: return "확인 불가"
        }
    }
    var hint: String {
        switch self {
        case .active: return "집 안에서 평소처럼 지내고 있습니다."
        case .away: return "집 안에 사람이 없습니다."
        case .fall_risk: return "쓰러졌을 수 있습니다. 지금 확인이 필요합니다."
        case .unknown: return "허브에서 값이 올라오지 않습니다."
        }
    }
    var symbol: String {
        switch self {
        case .active: return "figure.walk"
        case .away: return "house"
        case .fall_risk: return "exclamationmark.triangle.fill"
        case .unknown: return "questionmark.circle"
        }
    }
}

struct CareMember: Codable, Equatable {
    var id: String
    var phone: String
    var name: String
    var birth: String
    var gender: String
    var zip: String
    var addr: String
    var addr_detail: String
    var health: String
    var home_name: String

    var fullAddress: String { [addr, addr_detail].filter { !$0.isEmpty }.joined(separator: " ") }
}

struct CareGuardian: Codable, Equatable, Identifiable {
    var id: String
    var name: String
    var relation: String
    var phone: String
}

struct CareSettings: Codable, Equatable {
    var auto_report_s: Int
    var siren: Int
    var ntfy: String
}

struct CareHub: Codable, Equatable {
    var key: String
    var name: String
    var last_seen: Double
    var status: CareStatus
    var nodes: Int
    var fw: String
}

struct CareProfile: Codable, Equatable {
    var member: CareMember
    var guardians: [CareGuardian]
    var settings: CareSettings
    var hubs: [CareHub]
}

struct CareAlertRef: Codable, Equatable {
    var id: String
    var t: Double
    var status: String
    var message: String
    var report: String?
    var remain_s: Int
}

struct CareStatusPayload: Codable, Equatable {
    var status: CareStatus
    var since: Double
    var updated: Double
    var online: Bool
    var hubs: [CareHub]
    var alert: CareAlertRef?
    var t: Double
}

struct CareAlert: Codable, Equatable, Identifiable {
    var id: String
    var t: Double
    var kind: String
    var severity: String
    var status: String
    var message: String
    var ack_by: String?
    var report: String?
}

struct CareReport: Codable, Equatable, Hashable, Identifiable {
    var id: String
    var t: Double
    var mode: String
    var status: String
    var body: String?
}

struct CareTimelinePoint: Codable, Equatable {
    var t: Double
    var status: CareStatus
}

struct MePayload: Codable {
    var profile: CareProfile
    var status: CareStatusPayload
    var alerts: [CareAlert]
    var reports: [CareReport]
    var timeline: [CareTimelinePoint]
}

struct EmergencyResponse: Codable {
    var ok: Bool
    var report: CareReport
    var call: String
}

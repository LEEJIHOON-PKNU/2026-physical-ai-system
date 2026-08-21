import Foundation

// Mirrors hub/gsense/api.py JSON. Kept in Shared/ so the widget can decode too.

enum RoomStateKind: String, Codable, CaseIterable {
    case absent, present_still, moving, fall_suspect

    var label: String {
        switch self {
        case .absent: return "부재"
        case .present_still: return "재실 · 정지"
        case .moving: return "활동 중"
        case .fall_suspect: return "낙상 의심"
        }
    }
    var symbol: String {
        switch self {
        case .absent: return "house"
        case .present_still: return "figure.seated.side"
        case .moving: return "figure.walk"
        case .fall_suspect: return "exclamationmark.triangle.fill"
        }
    }
}

struct RoomState: Codable, Equatable {
    var state: RoomStateKind
    var activity: String
    var confidence: Double
    var motion_index: Double
    var presence_score: Double
    var radar_state: Int
    var radar_distance_cm: Int
    var n_links: Int
    var n_radars: Int
    var t: Double
    var model: String
    var recording: Bool?
    var session_id: String?
    var nodes_online: Int?
    var hub: HubRef?
    var alert: Bool?
    // v0.5 (optional: older hubs do not send them)
    var vitals: Vitals? = nil
    var cadence_hz: Double? = nil
    var still_s: Int? = nil
    var inactivity_min: Int? = nil
    var zone: Zone? = nil
    var people: Int? = nil
    var sleep: Sleep? = nil
    var armed: Bool? = nil
    var intrusion: Bool? = nil

    static let placeholder = RoomState(state: .absent, activity: "empty", confidence: 0, motion_index: 0, presence_score: 0,
                                       radar_state: 0, radar_distance_cm: 0, n_links: 0, n_radars: 0, t: 0, model: "-",
                                       recording: false, session_id: nil, nodes_online: 0, hub: nil, alert: nil)
}

struct HubRef: Codable, Equatable { var node_id: Int; var ip: String }
struct Vitals: Codable, Equatable { var bpm: Double; var conf: Double; var node: Int }
struct Zone: Codable, Equatable { var node: Int; var name: String; var score: Double? }
struct Sleep: Codable, Equatable { var state: String; var minutes: Int; var tracking: Bool?; var night: Bool?; var mode: String? }

let ACTIVITY_KO: [String: String] = ["empty": "비어 있음", "stand": "서 있음", "sit": "앉아 있음", "lie": "누워 있음", "walk": "걷는 중", "fall": "낙상", "still": "정지"]
let SLEEP_KO: [String: String] = ["awake": "깨어 있음", "resting": "휴식", "asleep": "수면 중", "restless": "뒤척임"]

struct Radar: Codable, Equatable {
    var state: Int
    var mov_cm: Int
    var mov_e: Int
    var stat_cm: Int
    var stat_e: Int
    var det_cm: Int
    var gates_m: [Int]
    var gates_s: [Int]
    var light: Int
    var out: Int
}

struct NodeStats: Codable, Equatable {
    var uptime_s: Int?
    var csi_rx_total: Int?
    var csi_dropped: Int?
    var probe_hz: Int?
    var wifi_rssi: Int?
    var phy_mode: Int?
    var bat_mv: Int?
    var free_heap_kb: Int?
}

struct NodeInfo: Codable, Equatable, Identifiable {
    var node_id: Int
    var name: String
    var age_s: Double
    var online: Bool
    var radar: Radar?
    var stats: NodeStats?
    var role: String?
    var ip: String?
    var id: Int { node_id }
}

struct HubEvent: Codable, Equatable, Identifiable {
    var id: String
    var t: Double
    var iso: String
    var kind: String
    var severity: String
    var message: String
    var ack: Bool
}

struct TimelineBucket: Codable, Equatable, Identifiable {
    var t: Double
    var iso: String
    var absent: Double
    var present_still: Double
    var moving: Double
    var fall_suspect: Double
    var motion: Double
    var id: Double { t }
}

/// Live Activity content (shared with the widget extension).
#if os(iOS) && canImport(ActivityKit)
import ActivityKit

struct CareActivityAttributes: ActivityAttributes {
    public struct ContentState: Codable, Hashable {
        var state: String        // RoomStateKind.rawValue
        var activity: String
        var motion: Double
        var updated: Date
    }
    var home: String
}
#endif

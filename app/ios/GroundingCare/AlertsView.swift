import SwiftUI

struct AlertsView: View {
    @EnvironmentObject var hub: HubClient

    var body: some View {
        NavigationStack {
            List {
                if hub.events.isEmpty {
                    ContentUnavailableView("이벤트 없음", systemImage: "checkmark.seal", description: Text("낙상 의심·장시간 정지·노드 오프라인 이벤트가 여기에 표시됩니다."))
                }
                ForEach(hub.events) { e in
                    HStack(alignment: .top) {
                        Image(systemName: icon(e)).foregroundStyle(color(e))
                        VStack(alignment: .leading) {
                            Text(e.message).font(.body)
                            Text(e.iso.replacingOccurrences(of: "T", with: " ")).font(.caption).foregroundStyle(.secondary)
                        }
                        Spacer()
                        if !e.ack && e.severity != "info" {
                            Button("확인") { Task { await hub.ack(e) } }.buttonStyle(.bordered)
                        }
                    }
                    .opacity(e.ack ? 0.5 : 1)
                }
            }
            .navigationTitle("알림")
            .refreshable { await hub.refreshEvents() }
        }
    }

    func icon(_ e: HubEvent) -> String {
        switch e.kind {
        case "fall_suspect": return "exclamationmark.triangle.fill"
        case "long_stillness": return "zzz"
        case "node_offline": return "wifi.slash"
        case "node_online": return "wifi"
        default: return "person.fill.checkmark"
        }
    }
    func color(_ e: HubEvent) -> Color {
        switch e.severity { case "critical": return .red; case "warning": return .orange; default: return .secondary }
    }
}

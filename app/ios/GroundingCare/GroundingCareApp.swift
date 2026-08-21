import SwiftUI

@main
struct GroundingCareApp: App {
    @StateObject private var hub = HubClient()

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(hub)
                .task { Notifier.requestPermission() }
        }
    }
}

struct RootView: View {
    @EnvironmentObject var hub: HubClient
    var body: some View {
        TabView {
            DashboardView().tabItem { Label("홈", systemImage: "house.fill") }
            TimelineView().tabItem { Label("기록", systemImage: "chart.bar.xaxis") }
            AlertsView().tabItem { Label("알림", systemImage: "bell.badge") }
            SettingsView().tabItem { Label("설정", systemImage: "gearshape") }
        }
        .tint(hub.state.state == .fall_suspect ? .red : .accentColor)
    }
}

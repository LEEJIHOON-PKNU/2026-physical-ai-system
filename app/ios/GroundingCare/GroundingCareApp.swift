import SwiftUI

@main
struct GroundingCareApp: App {
    @StateObject private var care = CareClient()
    @StateObject private var hub = HubClient()

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(care)
                .environmentObject(hub)
                .task { Notifier.requestPermission() }
        }
    }
}

struct RootView: View {
    @EnvironmentObject var care: CareClient
    @EnvironmentObject var hub: HubClient

    var body: some View {
        TabView {
            CareHomeView().tabItem { Label("홈", systemImage: "house.fill") }
            CareHistoryView().tabItem { Label("기록", systemImage: "chart.bar.xaxis") }
            DashboardView().tabItem { Label("장비", systemImage: "antenna.radiowaves.left.and.right") }
            SettingsView().tabItem { Label("설정", systemImage: "gearshape") }
        }
        .tint(care.status?.status == .fall_risk ? .red : .accentColor)
    }
}

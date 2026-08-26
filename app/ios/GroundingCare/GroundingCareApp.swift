import SwiftUI

/// 데이터를 모을 때와 같은 길로 값을 받는다. 노드 → 랩 스테이션 → 이 앱.
/// 같은 Wi-Fi 에만 있으면 되고, 바깥 서버는 거치지 않는다.
@main
struct GroundingCareApp: App {
    @StateObject private var hub = HubClient()

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(hub)
                .tint(GS.accent)
                .task { Notifier.requestPermission() }
        }
    }
}

struct RootView: View {
    @EnvironmentObject var hub: HubClient

    var body: some View {
        TabView {
            HomeView().tabItem { Label("홈", systemImage: "house.fill") }
            HistoryView().tabItem { Label("기록", systemImage: "chart.bar.xaxis") }
            DeviceView().tabItem { Label("장비", systemImage: "antenna.radiowaves.left.and.right") }
            SettingsView().tabItem { Label("설정", systemImage: "gearshape") }
        }
        .tint(hub.state.state == .fall_suspect ? GS.danger : GS.accent)
    }
}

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
    @AppStorage("hideConnectSheet") private var hideConnect = false
    @State private var showConnect = false

    var body: some View {
        // 탭은 둘뿐이다. 볼 것과 맞출 것.
        TabView {
            HomeView().tabItem { Label("우리 집", systemImage: "house.fill") }
            SettingsView().tabItem { Label("설정", systemImage: "gearshape") }
        }
        .tint(hub.state.state == .fall_suspect ? GS.danger : GS.accent)
        .sheet(isPresented: $showConnect) { ConnectSheet() }
        .task {
            // 처음 열었을 때만. "다시 보지 않기" 를 누르거나 한 번 붙고 나면 안 뜬다.
            try? await Task.sleep(for: .milliseconds(600))
            if !hideConnect && !hub.connected { showConnect = true }
        }
    }
}

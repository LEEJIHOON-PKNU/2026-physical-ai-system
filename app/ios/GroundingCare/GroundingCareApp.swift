import SwiftUI

/// 링크 하나로 어디서든 본다.
/// 노드 → 랩 스테이션 → 서비스 → 이 앱. 집 밖에 있어도, 통신망이 달라도 보인다.
/// 집 안에서 설치할 때만 센서에 직접 붙는 두 번째 길을 쓴다.
@main
struct GroundingCareApp: App {
    @StateObject private var feed = Feed()
    @StateObject private var hub = HubClient()

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(feed)
                .environmentObject(hub)
                .tint(GS.accent)
                .task { Notifier.requestPermission() }
        }
    }
}

struct RootView: View {
    @EnvironmentObject var feed: Feed
    @AppStorage("hideConnectSheet") private var hideConnect = false
    @AppStorage("alwaysShowConnect") private var alwaysShow = true
    @State private var showConnect = false

    var body: some View {
        // 탭은 둘뿐이다. 볼 것과 맞출 것.
        TabView {
            HomeView().tabItem { Label("우리 집", systemImage: "house.fill") }
            SettingsView().tabItem { Label("설정", systemImage: "gearshape") }
        }
        .tint(feed.room.kind == .fall_suspect ? GS.danger : GS.accent)
        .sheet(isPresented: $showConnect) { ConnectSheet() }
        .task {
            // 시험하는 동안은 열 때마다 뜬다. 설정에서 끌 수 있고,
            // 끄면 처음 한 번이나 연결이 없을 때만 뜬다.
            try? await Task.sleep(for: .milliseconds(500))
            if alwaysShow || (!hideConnect && !feed.connected) { showConnect = true }
        }
    }
}

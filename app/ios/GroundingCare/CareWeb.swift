import SwiftUI
import WebKit

/// 안부 묻기, 신고서, 보호자 초대를 앱 안에서 연다.
///
/// 홈 화면은 상태만 읽으면 되니 연결 코드 하나로 끝난다. 그런데 이 셋은 다르다.
/// 누가 물었는지, 누구 주소가 신고서에 들어가는지, 누구를 부르는지가 남아야 해서
/// 로그인한 사람만 할 수 있다. 그래서 케어 서비스 화면을 그대로 앱 안에 띄운다.
///
/// 한 번 로그인하면 쿠키가 남고, 그 쿠키를 앱 쪽으로도 넘긴다. 그다음부터는
/// 홈의 "괜찮습니다" 같은 버튼이 화면을 열지 않고 곧바로 서버에 닿는다.
enum CarePage: String, Identifiable, CaseIterable {
    case checkin, reports, family

    var id: String { rawValue }

    var path: String {
        switch self {
        case .checkin: return "/"
        case .reports: return "/history"
        case .family: return "/account#family"
        }
    }

    var title: String {
        switch self {
        case .checkin: return "안부 묻기"
        case .reports: return "신고서"
        case .family: return "보호자 초대"
        }
    }

    var sub: String {
        switch self {
        case .checkin: return "지금 괜찮으신지 여쭤 봅니다"
        case .reports: return "주소와 지병이 담긴 신고서"
        case .family: return "코드를 주면 가족도 같이 봅니다"
        }
    }

    var icon: String {
        switch self {
        case .checkin: return "hand.wave"
        case .reports: return "doc.text"
        case .family: return "person.2"
        }
    }
}

/// 앱 안에 띄우는 케어 화면 한 장.
struct CareWebScreen: View {
    let page: CarePage
    let base: String

    @Environment(\.dismiss) private var dismiss
    @State private var loading = true

    private var target: URL? { URL(string: base + page.path) }

    var body: some View {
        NavigationStack {
            Group {
                if let target {
                    ZStack(alignment: .top) {
                        CareWeb(url: target, loading: $loading)
                        if loading {
                            ProgressView().padding(.top, 14)
                        }
                    }
                } else {
                    VStack(spacing: 12) {
                        Image(systemName: "wifi.slash").font(.system(size: 44)).foregroundStyle(GS.sub)
                        Text("아직 연결되지 않았어요")
                            .font(.system(size: 20, weight: .bold)).foregroundStyle(GS.ink)
                        Text("설정에서 연결 링크를 한 번만 넣으면 여기서 바로 할 수 있습니다.")
                            .font(.system(size: 16)).foregroundStyle(GS.sub)
                            .multilineTextAlignment(.center)
                    }
                    .padding(30)
                }
            }
            .navigationTitle(page.title)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("닫기") { dismiss() }
                }
            }
        }
    }
}

/// 케어 서비스를 그리는 웹뷰. 로그인 쿠키는 남기고, 앱 쪽에도 같이 넘긴다.
struct CareWeb: UIViewRepresentable {
    let url: URL
    @Binding var loading: Bool

    func makeUIView(context: Context) -> WKWebView {
        let cfg = WKWebViewConfiguration()
        cfg.websiteDataStore = .default()          // 앱을 껐다 켜도 로그인이 남는다
        let web = WKWebView(frame: .zero, configuration: cfg)
        web.navigationDelegate = context.coordinator
        web.allowsBackForwardNavigationGestures = true
        web.load(URLRequest(url: url))
        return web
    }

    func updateUIView(_ web: WKWebView, context: Context) {}

    func makeCoordinator() -> Coordinator { Coordinator(self) }

    final class Coordinator: NSObject, WKNavigationDelegate {
        private let parent: CareWeb
        init(_ parent: CareWeb) { self.parent = parent }

        func webView(_ web: WKWebView, didStartProvisionalNavigation navigation: WKNavigation!) {
            parent.loading = true
        }

        func webView(_ web: WKWebView, didFinish navigation: WKNavigation!) {
            parent.loading = false
            // 웹에서 받은 로그인 쿠키를 앱 쪽으로 넘긴다. 그래야 홈의 버튼도 서버에 닿는다.
            web.configuration.websiteDataStore.httpCookieStore.getAllCookies { cookies in
                cookies.forEach { HTTPCookieStorage.shared.setCookie($0) }
            }
        }

        func webView(_ web: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
            parent.loading = false
        }

        func webView(_ web: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
            parent.loading = false
        }
    }
}

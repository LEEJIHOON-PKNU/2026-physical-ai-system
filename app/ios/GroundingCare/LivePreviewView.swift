import SwiftUI

/// 잠금화면에 어떻게 보이는지 그대로 보여 준다.
/// 위젯이 쓰는 그림(LockScreenView)을 그대로 쓰므로 실제와 다르지 않다.
struct LivePreviewView: View {
    @EnvironmentObject var feed: Feed

    private let all = ["moving", "present_still", "absent", "fall_suspect"]

    var body: some View {
        ScrollView {
            VStack(spacing: 16) {
                Text("폰을 켜지 않아도 잠금화면에서 이렇게 보입니다.")
                    .font(.system(size: 16)).foregroundStyle(GS.sub)
                    .multilineTextAlignment(.center)
                    .padding(.top, 6)

                ForEach(all, id: \.self) { k in
                    VStack(alignment: .leading, spacing: 8) {
                        LockScreenView(state: k, home: feed.room.home, updated: Date())
                            .background(liveColor(k))
                            .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
                        if k == feed.room.kind.rawValue {
                            Text("지금 이 상태입니다")
                                .font(.system(size: 13, weight: .bold)).foregroundStyle(GS.live)
                        }
                    }
                }
            }
            .padding(18)
        }
        .background(GS.bg)
        .navigationTitle("잠금화면 미리 보기")
        .navigationBarTitleDisplayMode(.inline)
    }
}

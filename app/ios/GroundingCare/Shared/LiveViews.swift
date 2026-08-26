import SwiftUI

// 잠금화면 위젯이 쓰는 그림. 앱과 위젯이 같은 것을 보게 Shared 에 둔다.
// 여기 나오는 말도 앱과 같아야 한다. "부재"·"모션" 같은 말은 쓰지 않는다.

func liveHeadline(_ s: String) -> String {
    switch s {
    case "moving": return "잘 계십니다"
    case "present_still": return "집에 계십니다"
    case "absent": return "집에 안 계십니다"
    case "fall_suspect": return "확인이 필요합니다"
    default: return "확인 중"
    }
}

func liveDetail(_ s: String) -> String {
    switch s {
    case "moving": return "방 안에서 움직이고 계세요"
    case "present_still": return "지금은 쉬고 계세요"
    case "absent": return "집 안에 아무도 없어요"
    case "fall_suspect": return "한번 연락해 보세요"
    default: return "값을 기다리는 중"
    }
}

func liveShort(_ s: String) -> String {
    switch s {
    case "moving": return "활동"
    case "present_still": return "휴식"
    case "absent": return "외출"
    case "fall_suspect": return "확인!"
    default: return "—"
    }
}

func liveSymbol(_ s: String) -> String {
    switch s {
    case "moving": return "figure.walk"
    case "present_still": return "sofa.fill"
    case "absent": return "door.left.hand.closed"
    case "fall_suspect": return "exclamationmark.triangle.fill"
    default: return "house"
    }
}

func liveColor(_ s: String) -> Color {
    switch s {
    case "moving": return Color(red: 0.063, green: 0.647, blue: 0.443)
    case "present_still": return Color(red: 0.145, green: 0.388, blue: 0.922)
    case "absent": return Color(red: 0.392, green: 0.451, blue: 0.525)
    case "fall_suspect": return Color(red: 0.863, green: 0.149, blue: 0.149)
    default: return Color(red: 0.392, green: 0.451, blue: 0.525)
    }
}

/// 잠금화면에 뜨는 칸. 폰을 켜지 않아도 이것만 보면 된다.
struct LockScreenView: View {
    let state: String
    let home: String
    let updated: Date

    var body: some View {
        HStack(spacing: 14) {
            ZStack {
                Circle().fill(.white.opacity(0.22)).frame(width: 52, height: 52)
                Image(systemName: liveSymbol(state)).font(.system(size: 25, weight: .semibold))
            }
            VStack(alignment: .leading, spacing: 3) {
                Text(liveHeadline(state)).font(.system(size: 21, weight: .black))
                Text(liveDetail(state)).font(.system(size: 14)).opacity(0.92)
            }
            Spacer(minLength: 0)
            VStack(alignment: .trailing, spacing: 3) {
                Text(home).font(.system(size: 12, weight: .semibold)).opacity(0.85)
                Text(updated, style: .time).font(.system(size: 14, weight: .bold, design: .rounded))
            }
        }
        .padding(16)
        .foregroundStyle(.white)
    }
}

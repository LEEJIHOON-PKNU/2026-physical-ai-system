import SwiftUI
import WidgetKit
#if os(iOS) && canImport(ActivityKit)
import ActivityKit
#endif

#if os(iOS) && canImport(ActivityKit)
@main
struct CareWidgetBundle: WidgetBundle {
    var body: some Widget {
        CareLiveActivity()
    }
}

struct CareLiveActivity: Widget {
    var body: some WidgetConfiguration {
        ActivityConfiguration(for: CareActivityAttributes.self) { ctx in
            LockScreenView(state: ctx.state, home: ctx.attributes.home)
        } dynamicIsland: { ctx in
            DynamicIsland {
                DynamicIslandExpandedRegion(.leading) { Image(systemName: symbol(ctx.state.state)).font(.title2) }
                DynamicIslandExpandedRegion(.center) { Text(label(ctx.state.state)).font(.headline) }
                DynamicIslandExpandedRegion(.trailing) { Text(String(format: "%.2f", ctx.state.motion)).font(.caption.monospacedDigit()) }
                DynamicIslandExpandedRegion(.bottom) { Text("\(ctx.attributes.home) · \(ctx.state.activity) · \(ctx.state.updated.formatted(date: .omitted, time: .shortened))").font(.caption2) }
            } compactLeading: {
                Image(systemName: symbol(ctx.state.state))
            } compactTrailing: {
                Text(short(ctx.state.state)).font(.caption2)
            } minimal: {
                Image(systemName: symbol(ctx.state.state))
            }
        }
    }
}

struct LockScreenView: View {
    let state: CareActivityAttributes.ContentState
    let home: String
    var body: some View {
        HStack {
            Image(systemName: symbol(state.state)).font(.largeTitle)
            VStack(alignment: .leading) {
                Text(label(state.state)).font(.title3.bold())
                Text("\(home) · \(state.activity)").font(.caption)
            }
            Spacer()
            Text(state.updated.formatted(date: .omitted, time: .shortened)).font(.caption.monospacedDigit())
        }
        .padding()
        .activityBackgroundTint(color(state.state).opacity(0.85))
        .foregroundStyle(.white)
    }
}

func symbol(_ s: String) -> String { RoomStateKind(rawValue: s)?.symbol ?? "house" }
func label(_ s: String) -> String { RoomStateKind(rawValue: s)?.label ?? s }
func short(_ s: String) -> String {
    switch s { case "absent": return "부재"; case "present_still": return "정지"; case "moving": return "활동"; case "fall_suspect": return "낙상!"; default: return s }
}
func color(_ s: String) -> Color {
    switch s { case "absent": return .gray; case "present_still": return .blue; case "moving": return .green; case "fall_suspect": return .red; default: return .gray }
}
#endif

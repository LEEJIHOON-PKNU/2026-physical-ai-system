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
            LockScreenView(state: ctx.state.state, home: ctx.attributes.home, updated: ctx.state.updated)
                .activityBackgroundTint(liveColor(ctx.state.state).opacity(0.92))
        } dynamicIsland: { ctx in
            DynamicIsland {
                DynamicIslandExpandedRegion(.leading) {
                    Image(systemName: liveSymbol(ctx.state.state)).font(.title2)
                        .foregroundStyle(liveColor(ctx.state.state))
                }
                DynamicIslandExpandedRegion(.center) {
                    Text(liveHeadline(ctx.state.state)).font(.headline)
                }
                DynamicIslandExpandedRegion(.trailing) {
                    Text(ctx.state.updated, style: .time).font(.caption.monospacedDigit())
                }
                DynamicIslandExpandedRegion(.bottom) {
                    Text("\(ctx.attributes.home) · \(liveDetail(ctx.state.state))").font(.caption2)
                }
            } compactLeading: {
                Image(systemName: liveSymbol(ctx.state.state)).foregroundStyle(liveColor(ctx.state.state))
            } compactTrailing: {
                Text(liveShort(ctx.state.state)).font(.caption2)
            } minimal: {
                Image(systemName: liveSymbol(ctx.state.state)).foregroundStyle(liveColor(ctx.state.state))
            }
        }
    }
}
#endif

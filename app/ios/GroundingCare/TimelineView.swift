import SwiftUI
import Charts

struct TimelineView: View {
    @EnvironmentObject var hub: HubClient
    @State private var minutes = 180

    var body: some View {
        NavigationStack {
            VStack(alignment: .leading) {
                Picker("범위", selection: $minutes) {
                    Text("3시간").tag(180); Text("12시간").tag(720); Text("24시간").tag(1440)
                }
                .pickerStyle(.segmented)
                .onChange(of: minutes) { _, m in Task { await hub.refreshTimeline(minutes: m) } }

                Chart(hub.timeline) { b in
                    BarMark(x: .value("t", Date(timeIntervalSince1970: b.t)), y: .value("이동", b.moving)).foregroundStyle(.green)
                    BarMark(x: .value("t", Date(timeIntervalSince1970: b.t)), y: .value("정지", b.present_still)).foregroundStyle(.blue)
                    BarMark(x: .value("t", Date(timeIntervalSince1970: b.t)), y: .value("낙상의심", b.fall_suspect)).foregroundStyle(.red)
                }
                .chartYScale(domain: 0...1)
                .frame(height: 220)
                .padding(.vertical)

                Summary(buckets: hub.timeline)
                Spacer()
            }
            .padding()
            .navigationTitle("활동 기록")
            .task { await hub.refreshTimeline(minutes: minutes) }
        }
    }
}

struct Summary: View {
    let buckets: [TimelineBucket]
    var body: some View {
        let n = max(1, buckets.count)
        let moving = buckets.map(\.moving).reduce(0, +) / Double(n)
        let still = buckets.map(\.present_still).reduce(0, +) / Double(n)
        let absent = buckets.map(\.absent).reduce(0, +) / Double(n)
        Grid(alignment: .leading) {
            GridRow { Text("활동").foregroundStyle(.green); Text("\(Int(moving * 100))%") }
            GridRow { Text("정지 재실").foregroundStyle(.blue); Text("\(Int(still * 100))%") }
            GridRow { Text("부재").foregroundStyle(.gray); Text("\(Int(absent * 100))%") }
        }
        .font(.headline)
    }
}

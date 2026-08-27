import AVFoundation
#if canImport(UIKit)
import UIKit
#endif

/// 낙상 경보음.
///
/// 무음 스위치를 올려 둔 폰에서도 소리가 나야 한다. 그런데 알림음만으로는 그게 안 된다.
/// 무음을 넘기는 긴급 알림 권한은 애플에 따로 심사를 받아야 하기 때문이다.
/// 그래서 알림과 별개로 앱이 직접 소리를 낸다. 오디오 세션을 .playback 으로 열면
/// 무음 모드에서도 그대로 울린다. 진동도 같이 준다.
///
/// 설정에서 끌 수 있다. 끄면 화면과 알림만 뜨고 조용하다.
@MainActor
final class Siren: ObservableObject {
    static let shared = Siren()

    private var player: AVAudioPlayer?
    private var buzz: Timer?

    /// 설정 스위치. 처음에는 켜져 있다.
    static var enabled: Bool {
        get { UserDefaults.standard.object(forKey: "alarmSound") as? Bool ?? true }
        set { UserDefaults.standard.set(newValue, forKey: "alarmSound") }
    }

    /// 지금 울리고 있는지. 설정 화면이 이 값을 보고 버튼 글자를 바꾼다.
    @Published private(set) var ringing = false

    /// 경보를 울린다. 이미 울리고 있으면 아무것도 하지 않는다.
    /// seconds 를 주면 그만큼만 울리고 스스로 멈춘다. 소리를 시험해 볼 때 쓴다.
    func start(seconds: Double? = nil, force: Bool = false) {
        guard force || Self.enabled else { return }
        guard player == nil else { return }

        do {
            let session = AVAudioSession.sharedInstance()
            try session.setCategory(.playback, mode: .default, options: [.duckOthers])
            try session.setActive(true)
            let p = try AVAudioPlayer(data: Self.siren())
            p.numberOfLoops = -1
            p.volume = 1.0
            p.prepareToPlay()
            p.play()
            player = p
            ringing = true
        } catch {
            player = nil
        }

        #if canImport(UIKit)
        let shake = { UINotificationFeedbackGenerator().notificationOccurred(.error) }
        shake()
        buzz = Timer.scheduledTimer(withTimeInterval: 1.7, repeats: true) { _ in
            Task { @MainActor in shake() }
        }
        #endif

        if let seconds {
            Task { @MainActor in
                try? await Task.sleep(for: .seconds(seconds))
                self.stop()
            }
        }
    }

    func stop() {
        player?.stop()
        player = nil
        ringing = false
        buzz?.invalidate()
        buzz = nil
        try? AVAudioSession.sharedInstance().setActive(false, options: [.notifyOthersOnDeactivation])
    }

    // MARK: - 소리 만들기

    /// 두 음이 번갈아 울리는 경보음을 그 자리에서 만든다. 음원 파일을 들고 다니지 않는다.
    private static func siren() -> Data {
        let rate = 22_050.0
        let stepSeconds = 0.34                    // 이만큼마다 음이 바뀐다
        let steps = 6                             // 2초쯤 만들어 두고 이어 붙여 돌린다
        let perStep = Int(rate * stepSeconds)
        let total = perStep * steps

        var pcm = [Int16](repeating: 0, count: total)
        for i in 0..<total {
            let high = (i / perStep) % 2 == 0
            let freq = high ? 880.0 : 660.0
            // 음이 바뀌는 자리에서 딱딱 소리가 나지 않게 앞뒤를 깎는다.
            let within = Double(i % perStep) / Double(perStep)
            let envelope = min(1.0, min(within, 1.0 - within) * 14.0)
            let v = sin(2.0 * .pi * freq * Double(i) / rate) * envelope * 0.78
            pcm[i] = Int16(max(-1.0, min(1.0, v)) * 32_000.0)
        }

        var out = Data()
        func u32(_ v: UInt32) { withUnsafeBytes(of: v.littleEndian) { out.append(contentsOf: $0) } }
        func u16(_ v: UInt16) { withUnsafeBytes(of: v.littleEndian) { out.append(contentsOf: $0) } }
        func tag(_ s: String) { out.append(contentsOf: Array(s.utf8)) }

        let dataBytes = UInt32(pcm.count * 2)
        tag("RIFF"); u32(36 + dataBytes); tag("WAVE")
        tag("fmt "); u32(16); u16(1); u16(1)              // PCM, 모노
        u32(UInt32(rate)); u32(UInt32(rate) * 2); u16(2); u16(16)
        tag("data"); u32(dataBytes)
        out.reserveCapacity(out.count + pcm.count * 2)
        for s in pcm { u16(UInt16(bitPattern: s)) }
        return out
    }
}

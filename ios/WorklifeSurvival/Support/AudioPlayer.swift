import AVFoundation
import Observation

@MainActor
@Observable
final class AudioPlayer {
    enum Effect: String, CaseIterable {
        case tap, correct, wrong, fall, land
    }

    private static let mutedKey = "isMuted"
    private static let musicVolume: Float = 0.32

    private(set) var isMuted = UserDefaults.standard.bool(forKey: mutedKey)
    @ObservationIgnored private var music: AVAudioPlayer?
    @ObservationIgnored private var effects: [Effect: AVAudioPlayer] = [:]

    init() {
        // `.ambient` respeita o modo silencioso e não interrompe outros áudios.
        try? AVAudioSession.sharedInstance().setCategory(.ambient)
        music = try? AVAudioPlayer(contentsOf: SharedAssets.url("audio/theme.mp3"))
        music?.numberOfLoops = -1
        music?.volume = isMuted ? 0 : Self.musicVolume
        for effect in Effect.allCases {
            let url = SharedAssets.url("audio/\(effect.rawValue).wav")
            effects[effect] = try? AVAudioPlayer(contentsOf: url)
            effects[effect]?.prepareToPlay()
        }
    }

    func startMusic() {
        if music?.isPlaying == false { music?.play() }
    }

    func play(_ effect: Effect) {
        guard !isMuted, let player = effects[effect] else { return }
        player.currentTime = 0
        player.play()
    }

    func toggleMute() {
        isMuted.toggle()
        UserDefaults.standard.set(isMuted, forKey: Self.mutedKey)
        music?.volume = isMuted ? 0 : Self.musicVolume
    }
}

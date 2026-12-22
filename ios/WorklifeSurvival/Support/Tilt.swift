import CoreMotion
import UIKit

/// Inclinação do aparelho, usada no paralaxe da tela inicial.
@MainActor
final class Tilt {
    private let motion = CMMotionManager()
    private var rest: Double?
    private var value = 0.0

    func start() {
        guard motion.isDeviceMotionAvailable, !motion.isDeviceMotionActive else { return }
        motion.deviceMotionUpdateInterval = 1 / 60
        motion.startDeviceMotionUpdates()
    }

    func stop() {
        motion.stopDeviceMotionUpdates()
        rest = nil
    }

    /// De -1 a 1. O jeito de segurar vira o novo centro aos poucos.
    func read() -> Double {
        guard let gravity = motion.deviceMotion?.gravity else { return 0 }
        let scene = UIApplication.shared.connectedScenes.first as? UIWindowScene
        let side = scene?.interfaceOrientation == .landscapeLeft ? 1.0 : -1.0
        let angle = gravity.y * side
        rest = Motion.lerp(rest ?? angle, angle, 0.01)
        let aim = min(1, max(-1, (angle - (rest ?? angle)) * 3))
        value = Motion.lerp(value, aim, 0.1)
        return value
    }
}

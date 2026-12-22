import Foundation

/// Curvas de animação, com valores de 0 a 1. Iguais às de `motion.py`.
enum Motion {
    static func progress(_ time: Double, from start: Double, lasting duration: Double) -> Double {
        min(1, max(0, (time - start) / duration))
    }

    static func lerp(_ a: Double, _ b: Double, _ t: Double) -> Double { a + (b - a) * t }

    static func easeIn(_ t: Double) -> Double { t * t }

    static func easeOut(_ t: Double) -> Double { 1 - pow(1 - t, 3) }

    static func easeInOut(_ t: Double) -> Double { t * t * (3 - 2 * t) }

    /// Cai, quica uma vez e para. Nunca passa do chão.
    static func bounce(_ t: Double) -> Double {
        if t < 0.62 { return pow(t / 0.62, 2) }
        let u = (t - 0.62) / 0.38
        return 1 - 0.24 * u * (1 - u)
    }

    /// Passa um pouco do ponto antes de parar, como uma mola.
    static func spring(_ t: Double) -> Double {
        t <= 0 || t >= 1 ? t : 1 - exp(-6.5 * t) * cos(9 * t)
    }
}

/// Percurso a pé: arranca, mantém o ritmo e freia, com passos na medida.
///
/// A cada instante guarda a distância percorrida, a fase do passo (um ciclo tem
/// dois passos) e o tamanho da passada. Como a fase nasce da distância, o pé
/// que está no chão nunca escorrega.
struct Gait {
    struct Moment {
        var distance: Double
        var phase: Double
        var stride: Double
    }

    private static let steps = 240
    private let start: Double
    private let duration: Double
    private let moments: [Moment]

    init(distance: Double, duration: Double, cycle: Double, start: Double = 0) {
        self.start = start
        self.duration = duration
        let speeds = (0..<Self.steps).map { index in
            let time = (Double(index) + 0.5) / Double(Self.steps) * duration
            return Motion.easeInOut(min(1, time / 0.4, (duration - time) / 0.5))
        }
        let unit = distance / speeds.reduce(0, +)
        let strides = speeds.map { max(0.35, $0) }
        let turns = zip(speeds, strides).reduce(0) { $0 + $1.0 * unit / (cycle * $1.1) }
        // Ajusta a passada para terminar com os pés juntos, como começou.
        let fit = turns / max(0.5, (turns * 2).rounded() / 2)
        var moment = Moment(distance: 0, phase: 0.25, stride: 0)
        var moments = [moment]
        for (speed, stride) in zip(speeds, strides) {
            moment.stride = stride * fit
            moment.distance += speed * unit
            moment.phase += speed * unit / (cycle * moment.stride)
            moments.append(moment)
        }
        self.moments = moments
    }

    func at(_ time: Double) -> Moment {
        let position = Motion.progress(time, from: start, lasting: duration) * Double(Self.steps)
        let index = min(Self.steps - 1, Int(position))
        let (a, b, t) = (moments[index], moments[index + 1], position - Double(index))
        return Moment(
            distance: Motion.lerp(a.distance, b.distance, t),
            phase: Motion.lerp(a.phase, b.phase, t),
            stride: Motion.lerp(a.stride, b.stride, t)
        )
    }
}

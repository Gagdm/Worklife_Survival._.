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

    /// Passa um pouco do ponto antes de parar, como uma mola.
    static func spring(_ t: Double) -> Double {
        t <= 0 || t >= 1 ? t : 1 - exp(-6.5 * t) * cos(9 * t)
    }
}

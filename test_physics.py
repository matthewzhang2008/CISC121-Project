"""Run with python -m unittest test_physics from the project directory."""
import unittest

from braking import slide
from physics import DT, HEIGHT, RADIUS, Pod, step


class PhysicsChecks(unittest.TestCase):
    def test_controlled_impacts(self):
        for mass_b, rebound, expected in [(2, 1, (0, 3)), (4, 1, (-1, 2)), (2, 0, (1.5, 1.5))]:
            with self.subTest(mass_b=mass_b, rebound=rebound):
                a = Pod(220, 100, 0, 0, vx=3)
                b = Pod(440, 100, 0, 0, mass=mass_b)
                for frame in range(240):
                    if step([a, b], frame * DT, False, False, rebound):
                        break
                self.assertAlmostEqual(a.vx, expected[0])
                self.assertAlmostEqual(b.vx, expected[1])
                self.assertAlmostEqual(a.mass*a.vx + b.mass*b.vx, 6)

    def test_half_second_push(self):
        pod = Pod(120, 200, 8, 0)
        for frame in range(120):
            step([pod], frame * DT, False, False)
        self.assertAlmostEqual(pod.vx, 2)

    def test_stopping_distance(self):
        for speed in (2, 4, 6):
            for mu in (0.2, 0.4, 0.6):
                with self.subTest(speed=speed, friction=mu):
                    t, distance, final_speed = slide(speed, mu, 20)
                    self.assertAlmostEqual(t, speed / (mu * 9.8))
                    self.assertAlmostEqual(distance, speed**2 / (2 * mu * 9.8))
                    self.assertAlmostEqual(final_speed, 0)

    def test_floor_friction(self):
        pod = Pod(120, HEIGHT - RADIUS, 0, 0, vx=2)
        for frame in range(120):
            step([pod], frame * DT, True, True)
        self.assertAlmostEqual(pod.vx, 0)
        self.assertAlmostEqual(pod.y, HEIGHT - RADIUS)


if __name__ == "__main__":
    unittest.main()


"""Dynamics for the free lab and guided experiments. Screen y points down."""
from dataclasses import dataclass
from itertools import combinations
import math

WIDTH, HEIGHT = 800, 430
RADIUS = 22
PIXELS_PER_METRE = 45
MASS = 2
PUSH_TIME = 0.5
DT = 1 / 120
GRAVITY = 9.8
FLOOR_FRICTION = 0.45


# Each pod stores position in pixels, force in newtons, velocity in m/s and mass in kg.
@dataclass
class Pod:
    x: float
    y: float
    fx: float
    fy: float
    vx: float = 0
    vy: float = 0
    mass: float = MASS


def move_pod(pod, pushing, gravity, friction):
    ax = 0
    ay = 0
    # While the push lasts, Newton's second law gives the acceleration along each axis.
    if pushing:
        ax = pod.fx / pod.mass
        ay = pod.fy / pod.mass
    if gravity:
        ay += GRAVITY

    pod.vx += ax * DT
    pod.vy += ay * DT

    # A pod resting on the floor can slide. A pod in the air feels no floor friction.
    on_floor = pod.y >= HEIGHT - RADIUS - 0.01
    if friction and on_floor and ay > 0:
        # Friction can stop a slide, but it shouldn't push the pod backwards.
        speed_lost = FLOOR_FRICTION * ay * DT
        speed_left = max(0, abs(pod.vx) - speed_lost)
        pod.vx = math.copysign(speed_left, pod.vx)

    # Velocity times time gives metres. Convert that distance to pixels to move the pod.
    pod.x += pod.vx * PIXELS_PER_METRE * DT
    pod.y += pod.vy * PIXELS_PER_METRE * DT


def collide(a, b, restitution):
    dx = b.x - a.x
    dy = b.y - a.y
    distance = math.hypot(dx, dy)
    if distance > 2 * RADIUS:
        return False

    # Find the direction from A to B. If their centres match, separate sideways.
    if distance == 0:
        nx, ny = 1, 0
    else:
        nx, ny = dx / distance, dy / distance

    # A step can carry the circles slightly inside each other. Move each back by half the
    # overlap.
    overlap = (2 * RADIUS - distance) / 2
    a.x -= nx * overlap
    a.y -= ny * overlap
    b.x += nx * overlap
    b.y += ny * overlap

    # Only bounce if the pods are still moving toward each other.
    # Measure relative speed along the line between centres. Sideways motion doesn't affect the
    # bounce.
    closing_speed = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny
    if closing_speed > 0:
        # Restitution sets the rebound: 0 means no separation speed, 1 restores the full
        # closing speed.
        impulse = closing_speed * (1 + restitution) / (1 / a.mass + 1 / b.mass)
        # The pods receive equal and opposite changes in momentum. Dividing by mass gives each
        # change in velocity.
        a.vx -= impulse * nx / a.mass
        a.vy -= impulse * ny / a.mass
        b.vx += impulse * nx / b.mass
        b.vy += impulse * ny / b.mass
    return True


def stop_at_walls(pod):
    # Stop motion into the wall. The pod can still slide along it.
    if pod.x < RADIUS or pod.x > WIDTH - RADIUS:
        pod.x = min(WIDTH - RADIUS, max(RADIUS, pod.x))
        pod.vx = 0
    if pod.y < RADIUS or pod.y > HEIGHT - RADIUS:
        pod.y = min(HEIGHT - RADIUS, max(RADIUS, pod.y))
        pod.vy = 0


def step(pods, elapsed, gravity, friction, restitution=0.6):
    # The small margin keeps rounding at the half-second mark from adding an extra push.
    pushing = elapsed < PUSH_TIME - 1e-9
    for pod in pods:
        move_pod(pod, pushing, gravity, friction)

    hit = False
    # Check each pair once, even when the player has added a third or fourth pod.
    for a, b in combinations(pods, 2):
        if collide(a, b, restitution):
            hit = True

    for pod in pods:
        stop_at_walls(pod)
    return hit

"""Basketball challenges. Coordinates are pixels with positive y pointing down."""
import math
import time
import tkinter as tk
from tkinter import ttk

from display import PauseButton, WorldCanvas
from force_inputs import ForceInputs

PIXELS_PER_METRE = 45
BALL_MASS = 0.625
PUSH_TIME = 0.25
ARROW_SCALE = 5  # pixels per newton
# Each level gives the name, centre of the rim (x, y) and width of the opening in pixels.
LEVELS = (("Free throw", 390, 255, 100), ("Long shot", 520, 255, 90),
          ("High hoop", 560, 195, 78))
START = (105, 325)
R = 13
GRAVITY = 9.8 * PIXELS_PER_METRE
DT = 1 / 120


def scored(old, new, hoop_x, hoop_y, width):
    # Follow the ball centre across the rim plane and require both edges to fit.
    if old[1] < hoop_y <= new[1]:
        # The ball can cross between two steps. Find its horizontal position at the exact
        # height of the rim.
        fraction = (hoop_y - old[1]) / (new[1] - old[1])
        x = old[0] + fraction * (new[0] - old[0])
        return abs(x - hoop_x) <= width / 2 - R
    return False


# Snowball also uses this shot loop. It supplies its own target drawing and hit check.
class Basketball:
    levels = LEVELS
    title = "Basketball"
    target_name = "Hoop"

    def __init__(self, page, trail, home):
        self.page, self.trail, self.home = page, trail, home
        self.level = 0
        self.timer = None
        self.heading = tk.StringVar()
        self.message = tk.StringVar()
        ttk.Label(page, textvariable=self.heading, style="Title.TLabel").pack()
        self.canvas = WorldCanvas(page, width=760, height=400, bg="#ffffff", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.mouse("<ButtonPress-1>", self.press)
        self.canvas.mouse("<B1-Motion>", self.move)
        self.canvas.mouse("<ButtonRelease-1>", self.release)
        self.inputs = ForceInputs(page, self.title, 30, self.set_force)
        self.measure = tk.StringVar()
        ttk.Label(page, textvariable=self.measure).pack(pady=(4, 3))
        ttk.Label(page, text="0° right, 90° up   |   0.625 kg ball   |   Net push for 0.25 s before release   |   Gravity 9.8 m/s²").pack()
        bar = ttk.Frame(page)
        bar.pack(pady=4)
        self.pause = PauseButton(bar, self)
        self.pause.pack(side="right", padx=(8, 0))
        # One button changes jobs as the shot progresses: shoot, retry or advance.
        self.action = ttk.Button(bar, style="Primary.TButton")
        self.action.pack(side="left", pady=4)
        ttk.Label(page, textvariable=self.message).pack()
        self.begin_level()

    def begin_level(self):
        name, self.hx, self.hy, self.width = self.levels[self.level]
        self.heading.set(f"{self.title} {self.level+1}/{len(self.levels)}   {name}")
        # Store the arrow as an offset from the release point. Negative y aims upward.
        self.aim = (52, -78)
        self.attempts = 0
        self.ready()

    def ready(self):
        self.pause.active(False)
        self.state = "ready"
        self.dragging = False
        self.inputs.enabled(True)
        self.inputs.display(self.aim[0] / ARROW_SCALE, self.aim[1] / ARROW_SCALE)
        self.ball = START
        self.message.set("Drag from the ball toward your target. Aim higher for a taller arc.")
        self.action.configure(text="Shoot", command=self.shoot)
        self.canvas.delete("trail")
        self.draw()

    def set_force(self, fx, fy):
        self.aim = (fx * ARROW_SCALE, fy * ARROW_SCALE)
        self.draw()

    def press(self, event):
        if self.state == "ready":
            # The player can start a drag on the ball or grab the arrow at its tip.
            tip = (START[0]+self.aim[0], START[1]+self.aim[1])
            self.dragging = min(math.dist((event.x,event.y), point) for point in (START,tip)) <= R+5

    def move(self, event):
        if self.dragging:
            dx, dy = event.x-START[0], event.y-START[1]
            # At five pixels per newton, 150 pixels is the 30 N limit. Scale both axes to keep
            # the angle.
            scale = max(1, math.hypot(dx,dy)/150)
            self.aim = (dx/scale, dy/scale)
            self.inputs.display(self.aim[0] / ARROW_SCALE, self.aim[1] / ARROW_SCALE)
            self.draw()

    def release(self, event):
        self.dragging = False

    def shoot(self):
        if self.state != "ready":
            return
        self.dragging = False
        if self.inputs.vector() is None:
            self.message.set("Enter a force from 0 to 30 N and a numeric angle.")
            return
        self.inputs.enabled(False)
        self.pause.active(True)
        self.state = "flying"
        self.attempts += 1
        self.action.state(["disabled"])
        force_x = self.aim[0] / ARROW_SCALE
        force_y = self.aim[1] / ARROW_SCALE
        # A longer push gives the ball more speed before release.
        # Force times push time gives impulse. Divide by mass for m/s, then convert to pixels
        # per second.
        self.vx = force_x * PUSH_TIME / BALL_MASS * PIXELS_PER_METRE
        self.vy = force_y * PUSH_TIME / BALL_MASS * PIXELS_PER_METRE
        self.started = time.monotonic()
        self.frames = 0
        self.message.set(f"Shot {self.attempts}")
        self.tick()

    def tick(self):
        # Work out how many physics steps should have happened since release, even if drawing
        # was delayed.
        target = int((time.monotonic()-self.started)/DT)
        while self.frames < target:
            old = self.ball
            x, y = old
            x += self.vx * DT
            # Gravity changes vertical speed during the step, so its contribution to distance
            # is half of g times time squared.
            y += self.vy * DT + 0.5 * GRAVITY * DT**2
            self.ball = (x, y)
            self.vy += GRAVITY*DT
            self.frames += 1
            # Leave a dot every six physics steps so trail spacing shows how fast the ball was
            # moving.
            if self.trail.get() and self.frames % 6 == 0:
                self.canvas.create_oval(x-2,y-2,x+2,y+2,fill="#4782bd",outline="",tags="trail")
            if self.hit_target(old):
                self.finish(True)
                return
            if y+R >= 390 or x < -R or x > 760+R:
                self.finish(False)
                return
        self.draw()
        self.timer = self.page.after(16,self.tick)

    def hit_target(self, old):
        return scored(old, self.ball, self.hx, self.hy, self.width)

    def finish(self, made):
        self.timer = None
        self.pause.active(False)
        self.state = "done"
        self.draw()
        self.action.state(["!disabled"])
        if made:
            self.level += 1
            last = self.level == len(self.levels)
            self.message.set("All levels cleared!" if last else f"Target reached! Shots taken: {self.attempts}")
            self.action.configure(text="Main menu" if last else "Next level",
                                  command=self.home if last else self.begin_level)
        else:
            self.message.set("Missed! Adjust the angle or length of your arrow and try again.")
            self.action.configure(text="Retry shot", command=self.ready)

    def draw(self):
        speed = math.hypot(*self.aim) / ARROW_SCALE * PUSH_TIME / BALL_MASS
        self.measure.set(f"{self.target_name} from release: {(self.hx-START[0])/PIXELS_PER_METRE:.2f} m right, "
                         f"{(START[1]-self.hy)/PIXELS_PER_METRE:.2f} m up   |   Release speed: {speed:.2f} m/s")
        c = self.canvas
        # Redraw the ball and target. The trail has its own tag so earlier dots stay visible.
        c.delete("scene")
        x, y = self.ball
        self.draw_target(c)
        self.draw_ball(c, x, y)
        if self.state == "ready":
            c.create_line(x,y,x+self.aim[0],y+self.aim[1],arrow="last",fill="#266ab0",width=3,tags="scene")

    def draw_target(self, c):
        left, right = self.hx-self.width/2, self.hx+self.width/2
        for start in range(8, 760, 54):
            c.create_line(start, 399, start+13, 390, fill="#9dbbd6", tags="scene")
        c.create_line(0,390,760,390,fill="#9fb4bd",tags="scene")
        c.create_line(left,self.hy,left+12,self.hy+32,right-12,self.hy+32,right,self.hy,
                      fill="#266ab0",tags="scene")
        for i in range(1, 5):
            top = left + self.width*i/5
            c.create_line(top,self.hy,top-6,self.hy+16,top,self.hy+30,fill="#658ab0",tags="scene")
        c.create_line(left,self.hy,right,self.hy,fill="#ff774e",width=4,tags="scene")

    def draw_ball(self, c, x, y):
        c.ball(x, y, R, "basketball")

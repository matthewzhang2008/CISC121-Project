"""Twin-pod playground. Positions are pixels, velocities are metres per second."""
import math
import time
import tkinter as tk
from tkinter import ttk

from theme import apply_theme
from display import WorldCanvas, PauseButton
from force_inputs import ForceInputs

from physics import Pod, step, WIDTH, HEIGHT, RADIUS, PIXELS_PER_METRE, DT, PUSH_TIME
from investigations import Investigations
from braking import BrakingLab


# The free lab keeps each pod, its force controls and its drawing in the same order.
class Lab:
    def __init__(self, root):
        self.root = root

        # The checkboxes share these Tk variables with the simulation. A click changes what the
        # next physics step reads.
        self.gravity = tk.BooleanVar()
        self.friction = tk.BooleanVar()
        self.status = tk.StringVar()
        ttk.Label(root, text="Free lab", style="Title.TLabel").pack(anchor="w")
        ttk.Label(root, text="Drag a pod to place it. Drag its blue handle to aim. Longer arrows give a stronger push.").pack(anchor="w")
        self.c = WorldCanvas(root, width=WIDTH, height=HEIGHT, bg="#ffffff", highlightthickness=0)
        self.c.pack(fill="both", expand=True)
        self.c.mouse("<ButtonPress-1>", self.press)
        self.c.mouse("<B1-Motion>", self.move)
        self.c.mouse("<ButtonRelease-1>", self.release)
        self.editor = ttk.Frame(root)
        self.editor.pack(anchor="w")
        # Each callback remembers its own pod index (i=i), so editing B's force only changes B.
        self.inputs = [ForceInputs(self.editor, name, 25, lambda x, y, i=i: self.set_force(i, x, y))
                       for i, name in enumerate(("Pod A", "Pod B"))]
        self.measure = tk.StringVar()
        ttk.Label(root, textvariable=self.measure).pack(anchor="w", pady=(4, 2))
        ttk.Label(root, text="0° right, 90° up   |   Each pod: 2 kg   |   Push duration: 0.50 s").pack(anchor="w")
        bar = ttk.Frame(root)
        bar.pack(fill="x", pady=(5, 5))
        for label, var in (("Gravity", self.gravity), ("Floor friction", self.friction)):
            ttk.Checkbutton(bar, text=label, variable=var).pack(side="left", padx=(0, 6))
        self.add = ttk.Button(bar, text="Add ball", command=self.add_ball)
        self.add.pack(side="left")
        self.pause = PauseButton(bar, self)
        self.pause.pack(side="left", padx=6)
        ttk.Button(bar, text="Launch", style="Primary.TButton", command=self.launch).pack(side="left")
        ttk.Button(bar, text="Try again", command=self.reset).pack(side="left", padx=6)
        ttk.Label(root, textvariable=self.status).pack(anchor="w")
        # Starting values for Try again: x, y, horizontal force and vertical force.
        self.setup = [(150, 220, 8, 0), (625, 145, -5, 0)]
        self.timer = None
        self.reset()

    def add_ball(self):
        i = len(self.pods)
        if self.running or i >= 4:
            return
        # Look along the top of the arena for space to fit another whole pod.
        for x in range(100, WIDTH-50, 80):
            if all(math.hypot(x-p.x, 80-p.y) > 2*RADIUS for p in self.pods):
                break
        self.pods.append(Pod(x, 80, 4, 0))
        self.setup.append((x, 80, 4, 0))
        fields = ForceInputs(self.editor, "Pod " + "ABCD"[i], 25,
                             lambda fx, fy: self.set_force(i, fx, fy))
        self.inputs.append(fields)
        fields.display(4, 0)
        if len(self.pods) == 4:
            self.add.state(["disabled"])
        self.draw()

    def reset(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
        self.timer = None
        self.pause.active(False)
        self.add.configure(state="normal" if len(self.setup)<4 else "disabled")
        self.running = False
        self.drag = None
        # Build fresh pods from the saved setup so a retry starts with zero velocity.
        self.pods = [Pod(*values) for values in self.setup]
        for fields, pod in zip(self.inputs, self.pods):
            fields.enabled(True)
            fields.display(pod.fx, pod.fy)
        self.status.set("Mission: Can you make the pods bump? Each pod weighs 2 kg.")
        self.draw()

    def set_force(self, index, fx, fy):
        p = self.pods[index]
        p.fx, p.fy = fx, fy
        self.draw()

    def handle(self, pod):
        # Keep the grip accessible even when the force points out of the arena.
        return (max(6, min(WIDTH-6, pod.x + 4*pod.fx)),
                max(6, min(HEIGHT-6, pod.y + 4*pod.fy)))

    def press(self, e):
        if self.running:
            return
        for i, p in enumerate(self.pods):
            # Check the arrow handle first. A short arrow can put its handle inside the pod.
            if math.dist((e.x, e.y), self.handle(p)) <= 10:
                self.drag = (i, "aim", 0, 0)
                return
            if math.hypot(e.x-p.x, e.y-p.y) <= RADIUS:
                # Remember where the player grabbed the pod so its centre doesn't jump to the
                # mouse.
                self.drag = (i, "place", e.x-p.x, e.y-p.y)
                return

    def release(self, event):
        self.drag = None

    def move(self, e):
        if not self.drag:
            return
        i, mode, ox, oy = self.drag
        p = self.pods[i]
        if mode == "aim":
            dx, dy = e.x-p.x, e.y-p.y
            # Four pixels of arrow represent one newton. For longer drags, cap the force at 25
            # N and keep its direction.
            divisor = max(4, math.hypot(dx, dy)/25)
            p.fx, p.fy = dx/divisor, dy/divisor
            self.inputs[i].display(p.fx, p.fy)
        else:
            x = min(WIDTH-RADIUS, max(RADIUS, e.x-ox))
            y = min(HEIGHT-RADIUS, max(RADIUS, e.y-oy))
            if all(other is p or math.hypot(x-other.x, y-other.y) >= 2*RADIUS for other in self.pods):
                p.x, p.y = x, y
        self.draw()

    def launch(self):
        if self.running:
            return
        if any(fields.vector() is None for fields in self.inputs):
            self.status.set("Enter a force from 0 to 25 N and a numeric angle for each pod.")
            return
        for fields in self.inputs:
            fields.enabled(False)
        # Save the player's positions and forces before the first step moves anything.
        self.setup = [(p.x, p.y, p.fx, p.fy) for p in self.pods]
        self.pause.active(True)
        self.add.state(["disabled"])
        self.running = True
        self.drag = None
        self.elapsed = 0
        self.started = time.monotonic()
        self.hit = False
        self.tick()

    def tick(self):
        target = min(10, time.monotonic()-self.started)
        # Catch up to the clock in 1/120-second steps. One screen refresh can cover several
        # steps.
        while self.elapsed + DT <= target + 1e-9:
            self.hit |= step(self.pods, self.elapsed, self.gravity.get(), self.friction.get())
            self.elapsed += DT
        self.status.set("Mission complete! The pods bumped." if self.hit else
                        "Applying your push..." if self.elapsed < PUSH_TIME else "Push finished. Watch where the pods go.")
        self.draw()
        if target < 10:
            # Ask Tk to draw the next frame later so it can handle clicks like Pause in
            # between.
            self.timer = self.root.after(16, self.tick)
        else:
            self.timer = None
            self.pause.active(False)
            if not self.hit:
                self.status.set("They missed! Choose Try again to adjust your aim.")

    def draw(self):
        a, b = self.pods[:2]
        # The ruler reads metres and treats up as positive. Canvas coordinates count down from
        # the top.
        dx, dy = (b.x-a.x)/PIXELS_PER_METRE, (a.y-b.y)/PIXELS_PER_METRE
        self.measure.set(f"B relative to A: x {dx:+.2f} m, y {dy:+.2f} m   |   Centre distance {math.hypot(dx,dy):.2f} m"
                         f"   |   Speed A {math.hypot(a.vx,a.vy):.2f}, B {math.hypot(b.vx,b.vy):.2f} m/s")
        c = self.c
        c.delete("all")
        c.create_line(0, HEIGHT-1, WIDTH, HEIGHT-1, fill="#8eacc5", width=3)
        for gx in range(0, WIDTH, 45):
            c.create_line(gx, 0, gx, HEIGHT, fill="#e7eff8")
        for gy in range(HEIGHT, 0, -45):
            c.create_line(0, gy, WIDTH, gy, fill="#e7eff8")
        for p, name in zip(self.pods, "ABCD"):
            color = "#225d99"
            x, y = p.x, p.y
            c.ball(x, y, RADIUS, "pod")
            c.create_text(x, y+9, text=name, fill=color)
            if not self.running or self.elapsed < PUSH_TIME:
                hx, hy = x+4*p.fx, y+4*p.fy
                c.create_line(x,y,hx,hy,fill="#266ab0",width=3,arrow="last")
                if not self.running:
                    hx, hy = self.handle(p)
                    c.create_oval(hx-5,hy-5,hx+5,hy+5,fill="#266ab0")
                c.create_text(min(WIDTH-30,max(30,x)), y-32 if y>44 else y+32,
                              text=f"{math.hypot(p.fx,p.fy):.1f} N",fill=color)


from basketball import Basketball
from snowball import Snowball


# One window hosts all the screens. The game keeps settings and the trial notebook when a page
# closes.
class Game:
    def __init__(self, root):
        self.root = root
        apply_theme(root)
        root.minsize(820, 600)
        root.title("Twin Pod Lab")
        self.fullscreen = tk.BooleanVar(value=True)
        root.attributes("-fullscreen", True)
        root.bind("<Escape>", lambda event: self.set_fullscreen(False))
        root.bind("<F11>", lambda event: self.set_fullscreen(not self.fullscreen.get()))
        self.records = []
        self.trail = tk.BooleanVar(value=True)
        self.activity_instance = None
        self.page = None
        self.home()

    def screen(self):
        # Cancel the old page's next frame before destroying the widgets it would draw on.
        if self.activity_instance and self.activity_instance.timer is not None:
            self.page.after_cancel(self.activity_instance.timer)
        self.activity_instance = None
        if self.page:
            self.page.destroy()
        self.page = ttk.Frame(self.root, padding=12)
        self.page.pack(fill="both", expand=True)
        return self.page

    def home(self):
        page = self.screen()
        body = ttk.Frame(page)
        body.pack(expand=True)
        # A miniature collision track uses the same pod graphics as the free lab.
        track = WorldCanvas(body, 660, 135, bg="#f0f6fc", highlightthickness=0)
        track.configure(height=135)
        track.pack(fill="x", pady=(0, 20))
        for x in range(28, 640, 18):
            tick = 8 if (x - 28) % 90 == 0 else 4
            track.create_line(x, 100, x, 100+tick, fill="#9db8d4")
        track.create_line(28, 100, 634, 100, fill="#a9bfd4")
        for x, radius, tip in ((212, 25, 302), (452, 18, 402)):
            track.ball(x, 99-radius, radius, "pod")
            track.create_line(x, 61-radius, tip, 61-radius, fill="#2468af", width=2, arrow="last")
        ttk.Label(body, text="Twin Pod Lab", style="Hero.TLabel").pack(anchor="w")
        ttk.Label(body, text="Experiment with forces, collisions and projectile motion.",
                  style="Note.TLabel").pack(anchor="w", pady=(1, 19))
        actions = ttk.Frame(body)
        actions.pack(anchor="w")
        for title, action, style in (("Lab", self.lab, "Primary.TButton"), ("Play", self.play, "TButton"),
                                    ("Guide", self.guide, "TButton"), ("Settings", self.settings, "TButton")):
            ttk.Button(actions, text=title, command=action, style=style, width=11).pack(side="left", padx=(0, 8))

    def activity(self):
        page = self.screen()
        # Activity screens share this row. Each lab can add its own navigation beside Main
        # menu.
        self.nav = ttk.Frame(page)
        self.nav.pack(fill="x", pady=(0, 6))
        ttk.Button(self.nav, text="Main menu", command=self.home).pack(side="left")
        return page

    def play(self):
        page = self.activity()
        body = ttk.Frame(page)
        body.pack(expand=True)
        ttk.Label(body, text="Choose a challenge", style="Title.TLabel").pack(anchor="w", pady=(0, 16))
        # Keep the challenge class with its description so each button opens the matching game.
        for activity, detail in ((Basketball, "Aim a shot through three hoops."),
                                 (Snowball, "Reach the snowman on two icy ledges.")):
            row = ttk.Frame(body)
            row.pack(fill="x", pady=6)
            ttk.Button(row, text=activity.title, width=16,
                       command=lambda cls=activity: self.challenge(cls)).pack(side="left")
            ttk.Label(row, text=detail, style="Note.TLabel").pack(side="left", padx=16)

    def challenge(self, cls):
        self.activity_instance = cls(self.activity(), self.trail, self.home)

    def set_fullscreen(self, enabled):
        self.fullscreen.set(enabled)
        self.root.attributes("-fullscreen", enabled)

    def lab(self):
        page = self.activity()
        ttk.Button(self.nav, text="Guided collision experiments", command=self.investigations).pack(side="left", padx=8)
        ttk.Button(self.nav, text="Stopping distance", command=self.braking).pack(side="left")
        self.activity_instance = Lab(page)

    def braking(self):
        page = self.activity()
        ttk.Button(self.nav, text="Back to free lab", command=self.lab).pack(side="left", padx=8)
        self.activity_instance = BrakingLab(page)

    def investigations(self):
        page = self.activity()
        ttk.Button(self.nav, text="Back to free lab", command=self.lab).pack(side="left", padx=8)
        self.activity_instance = Investigations(page, self.records)

    def guide(self):
        page = self.activity()
        body = ttk.Frame(page)
        body.pack(pady=18)
        ttk.Label(body, text="Field guide", style="Title.TLabel").pack(anchor="w")
        sections = (
            ("Aim a push", "Drag the arrow or type a force and angle. Force is measured in newtons. "
             "0 degrees points right, 90 up, and 180 left. A longer arrow means more force."),
            ("Read a shot", "Play shows the target distance and height from release. Try a shot, then keep the force "
             "fixed and change only the angle. Use the trail to compare the shape of the flight."),
            ("Build a collision", "In Lab, drag the balls into position. Add ball gives you up to four, each with its own "
             "force and angle. Gravity pulls down. Floor friction slows a sliding ball while it presses on the floor."),
            ("Try a prediction", "Turn gravity off. Give A 8 N at 0 degrees. A half-second push on its 2 kg mass "
             "adds 2 m/s of speed. Launch with a clear path, then pause and check speed A."),
            ("Repeat", "Resume continues from the paused instant. Try again restores your lab launch setup. "
             "F11 switches fullscreen and Escape returns to a window."))
        for title, detail in sections:
            ttk.Label(body, text=title, style="Section.TLabel").pack(anchor="w", pady=(12, 2))
            ttk.Label(body, text=detail, wraplength=580, justify="left").pack(anchor="w")

    def settings(self):
        page = self.activity()
        body = ttk.Frame(page)
        body.pack(expand=True)
        ttk.Label(body, text="Settings", style="Title.TLabel").pack(anchor="w", pady=(0, 12))
        ttk.Checkbutton(body, text="Fullscreen (F11)", variable=self.fullscreen,
                        command=lambda: self.set_fullscreen(self.fullscreen.get())).pack(anchor="w", pady=5)
        ttk.Checkbutton(body, text="Show shot trail", variable=self.trail).pack(anchor="w", pady=5)


if __name__ == "__main__":
    window = tk.Tk()
    Game(window)
    # Tk waits here for clicks, key presses and scheduled animation frames.
    window.mainloop()



"""Predict the stopping distance of a sliding pod on a level track."""
import math
import time
import tkinter as tk
from tkinter import ttk

from display import WorldCanvas, PauseButton
from physics import GRAVITY, MASS


def slide(speed, friction, elapsed):
    """Constant kinetic friction acts until the pod comes to rest."""
    # On a level track, sliding friction slows the pod by mu times g. Its mass cancels out.
    deceleration = friction * GRAVITY
    stop_time = speed / deceleration
    # Only count time spent sliding. Using a later time in this formula would send the pod
    # backwards.
    t = min(elapsed, stop_time)
    distance = speed * t - 0.5 * deceleration * t*t
    return t, distance, max(0, speed - deceleration*t)


class BrakingLab:
    def __init__(self, page):
        self.page = page
        self.timer = None
        # Keep one previous result so players can compare surfaces or double the launch speed.
        self.last = None
        ttk.Label(page, text="Stopping distance", style="Title.TLabel").pack(pady=5)
        ttk.Label(page, text="Run at 2 m/s, then double the speed on the same surface. How far will the pod slide?").pack()
        self.canvas = WorldCanvas(page, 800, 250, bg="white", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        row = ttk.Frame(page)
        row.pack(pady=6)
        self.inputs = []
        for title, values in (("Initial speed (m/s)", (2, 4, 6)), ("Friction coefficient", (0.2, 0.4, 0.6))):
            ttk.Label(row, text=title).pack(side="left", padx=5)
            box = ttk.Combobox(row, values=values, width=5, state="readonly")
            box.current(0)
            box.pack(side="left", padx=(0, 12))
            # Show the new starting conditions as soon as the player chooses them.
            box.bind("<<ComboboxSelected>>", lambda event: self.preview())
            self.inputs.append(box)
        ttk.Label(row, text="Your prediction (m)").pack(side="left")
        self.guess = ttk.Entry(row, width=8)
        self.guess.pack(side="left", padx=5)
        bar = ttk.Frame(page)
        bar.pack(pady=4)
        self.run = ttk.Button(bar, text="Release pod", style="Primary.TButton", command=self.start)
        self.run.pack(side="left", padx=5)
        self.pause = PauseButton(bar, self)
        self.pause.pack(side="left")
        self.feedback = tk.StringVar()
        footer = ttk.Frame(page, height=58)
        footer.pack(fill="x", pady=4)
        footer.pack_propagate(False)
        ttk.Label(footer, textvariable=self.feedback, wraplength=760, justify="center",
                  anchor="center").pack(fill="both", expand=True)
        self.preview()

    def preview(self):
        self.speed, self.mu = (float(box.get()) for box in self.inputs)
        self.feedback.set("The pod slides without rolling. Its mass is 2 kg. Each tick on the track marks 1 metre.")
        self.draw(0)

    def start(self):
        try:
            self.prediction = float(self.guess.get())
            if not math.isfinite(self.prediction) or self.prediction < 0:
                raise ValueError
        except ValueError:
            self.feedback.set("Enter a predicted distance of zero or more metres.")
            return
        # Keep the starting speed, surface and prediction fixed until the pod stops.
        for widget in [*self.inputs, self.guess, self.run]:
            widget.configure(state="disabled")
        self.pause.active(True)
        self.started = time.monotonic()
        self.feedback.set("Friction acts to the left. Watch the speed and the two energy bars.")
        self.tick()

    def tick(self):
        elapsed = time.monotonic() - self.started
        self.draw(elapsed)
        if elapsed < self.speed / (self.mu*GRAVITY):
            self.timer = self.page.after(16, self.tick)
        else:
            self.timer = None
            self.pause.active(False)
            for box in self.inputs:
                box.configure(state="readonly")
            self.guess.configure(state="normal")
            self.run.configure(state="normal")
            _, distance, _ = slide(self.speed, self.mu, elapsed)
            result = f"Stopped at {distance:.2f} m. Your prediction was {self.prediction:g} m."
            if self.last:
                old_speed, old_mu, old_distance = self.last
                result += f" Previous: {old_speed:g} m/s, friction {old_mu:g}, distance {old_distance:.2f} m."
            self.last = self.speed, self.mu, distance
            self.feedback.set(result + "\nStopping distance = initial speed squared / (2 × friction coefficient × g).")

    def draw(self, elapsed):
        c = self.canvas
        c.delete("all")
        t, distance, speed = slide(self.speed, self.mu, elapsed)
        start_energy = MASS*self.speed**2 / 2
        kinetic = MASS*speed**2 / 2
        # Both bars use the starting kinetic energy as their scale. Energy lost to friction
        # shows up as thermal gain.
        for label, value, y, colour in (("Kinetic", kinetic, 52, "#327fc4"),
                                         ("Thermal gain", start_energy-kinetic, 84, "#d68b32")):
            c.create_text(42, y, text=label, anchor="w", fill="#164781")
            c.create_rectangle(155,y-6,345,y+6,fill="#e9eff6",outline="")
            c.create_rectangle(155,y-6,155+190*value/start_energy,y+6,fill=colour,outline="")
            c.create_text(358,y,text=f"{value:.2f} J",anchor="w",fill="#164781")
        c.create_text(510,53,text=f"Speed   {speed:.2f} m/s",anchor="w",fill="#164781")
        c.create_text(510,84,text=f"Time     {t:.2f} s",anchor="w",fill="#164781")
        c.create_line(50,185,750,185,fill="#567da4",width=2)
        for metre in range(11):
            x = 50+70*metre
            c.create_line(x,185,x,192,fill="#567da4")
            c.create_text(x,205,text=f"{metre} m",fill="#164781")
        x = 50+70*distance
        c.ball(x,169,16,"pod")
        c.create_text(x,139,text=f"{distance:.2f} m",fill="#164781")


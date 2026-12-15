"""Controlled head-on collision experiments using the free lab's physics solver."""
import csv
import math
import time
import tkinter as tk
from tkinter import filedialog, ttk

from display import PauseButton, WorldCanvas
from physics import DT, RADIUS, Pod, step


# Only one variable changes from the reference trial in each comparison.
TRIALS = {
    "1. Pass the motion": (2, 1, "Two equal masses meet in an elastic collision. How fast will B move?"),
    "2. Double the cargo": (4, 1, "B now has twice the mass. Predict B's speed, then watch which way A travels."),
    "3. Lose the bounce": (2, 0, "Return to equal masses. With zero rebound, how fast will B travel alongside A?"),
}
COLUMNS = ("Trial", "Experiment", "Mass A (kg)", "Mass B (kg)", "Restitution",
           "Predicted B (m/s)", "A before (m/s)", "B before (m/s)", "A after (m/s)",
           "B after (m/s)", "Momentum before (kg m/s)", "Momentum after (kg m/s)",
           "Energy before (J)", "Energy after (J)")


def measurements(pods):
    a, b = pods
    # These trials run along a straight track. Leftward velocity subtracts from momentum, but
    # still adds kinetic energy.
    momentum = sum(p.mass*p.vx for p in pods)
    energy = sum(0.5*p.mass*p.vx**2 for p in pods)
    return a.vx, b.vx, momentum, energy


class Investigations:
    def __init__(self, page, records):
        # The main menu owns the records list, so earlier trials survive a trip back to the
        # free lab.
        self.page, self.records = page, records
        self.timer = None
        self.question = tk.StringVar()
        self.result = tk.StringVar()
        ttk.Label(page, text="Collision investigations", style="Title.TLabel").pack(pady=(3, 7))
        self.trial = ttk.Combobox(page, values=list(TRIALS), state="readonly", width=30)
        self.trial.current(0)
        self.trial.pack(pady=(0, 3))
        self.trial.bind("<<ComboboxSelected>>", lambda event: self.prepare())
        ttk.Label(page, textvariable=self.question, wraplength=680).pack(pady=4)
        self.canvas = WorldCanvas(page, width=800, height=170, bg="#ffffff", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        row = ttk.Frame(page)
        row.pack(pady=(8, 4))
        ttk.Label(row, text="Predict B's outgoing speed (m/s)").pack(side="left")
        self.guess = ttk.Entry(row, width=8)
        self.guess.pack(side="left", padx=(8, 12))
        self.run = ttk.Button(row, text="Run trial", style="Primary.TButton", command=self.start)
        self.run.pack(side="left")
        self.pause = PauseButton(row, self)
        self.pause.pack(side="left", padx=(8, 0))
        # Two rows are enough for one impact: the instant before contact and the instant after.
        self.table = ttk.Treeview(page, columns=("time","a","b","p","k"), show="headings", height=2)
        for key, title in zip(self.table["columns"], ("At impact", "A velocity (m/s)", "B velocity (m/s)", "Total p (kg m/s)", "Total KE (J)")):
            self.table.heading(key, text=title)
            self.table.column(key, width={"time": 100, "a": 155, "b": 155, "p": 165, "k": 125}[key], anchor="center")
        self.table.pack(pady=(6, 8))
        result_box = ttk.Frame(page, height=58)
        result_box.pack(fill="x")
        result_box.pack_propagate(False)
        ttk.Label(result_box, textvariable=self.result, wraplength=720, justify="center", anchor="center").pack(fill="both", expand=True)
        self.export = ttk.Button(page, command=self.save)
        self.export.pack(pady=(6, 2))
        self.prepare()

    def prepare(self):
        # Look up B's mass and the rebound setting together. A starts each comparison the same
        # way.
        self.mass, self.elasticity, question = TRIALS[self.trial.get()]
        self.question.set(f"{question}\nA starts at +3 m/s and B at rest. Gravity and friction are off. "
                          f"Rebound coefficient e = {self.elasticity}.")
        self.pods = [Pod(220, 100, 0, 0, vx=3), Pod(440, 100, 0, 0, mass=self.mass)]
        self.guess.delete(0, "end")
        self.table.delete(*self.table.get_children())
        self.result.set("Positive velocity points right. Compare each experiment with trial 1.")
        self.export.configure(text=f"Export trial notebook ({len(self.records)})",
                              state="normal" if self.records else "disabled")
        self.draw()

    def draw(self):
        c = self.canvas
        c.delete("all")
        for x in range(40, 800, 45):
            c.create_line(x,125,x,133,fill="#809fbf")
        c.create_line(30,125,770,125,fill="#4474a4")
        for name, p in zip("AB",self.pods):
            c.ball(p.x, 100, RADIUS, "pod")
            c.create_text(p.x,100,text=f"{name}",fill="#164781")
            c.create_text(p.x,52,text=f"{p.mass} kg",anchor="e" if name == "A" else "w",fill="#164781")
            if abs(p.vx)>0.001:
                c.create_line(p.x,68,p.x+14*p.vx,68,arrow="last",fill="#164781")

    def start(self):
        try:
            self.prediction = float(self.guess.get())
            # The guess is a speed in m/s, so it must be finite and at least zero.
            if not math.isfinite(self.prediction) or self.prediction < 0:
                raise ValueError
        except ValueError:
            self.result.set("Enter a speed of zero or greater, then run the trial.")
            return
        self.pods[0].x, self.pods[0].vx = 220, 3
        self.pods[1].x, self.pods[1].vx = 440, 0
        self.elapsed = 0
        self.impact = None
        self.table.delete(*self.table.get_children())
        self.result.set("Watch the arrows as the pods meet.")
        for widget in (self.trial, self.run, self.guess):
            widget.configure(state="disabled")
        self.started = time.monotonic()
        self.pause.active(True)
        self.tick()

    def tick(self):
        target = time.monotonic()-self.started
        while self.elapsed+DT <= target:
            # Save the incoming velocities before step changes them. Record only the first
            # contact.
            before = measurements(self.pods)
            hit = step(self.pods,self.elapsed,False,False,self.elasticity)
            self.elapsed += DT
            if hit and self.impact is None:
                self.impact = self.elapsed
                self.record(before, measurements(self.pods))
            # Let the pods travel for another second so the player can see the outcome after
            # the readings are saved.
            if self.impact is not None and self.elapsed-self.impact >= 1:
                self.draw()
                self.timer = None
                self.pause.active(False)
                self.trial.configure(state="readonly")
                self.run.configure(state="normal")
                self.guess.configure(state="normal")
                return
        self.draw()
        self.timer = self.page.after(16,self.tick)

    def record(self, before, after):
        for label, values in (("Before",before), ("After",after)):
            self.table.insert("", "end", values=(label, *(f"{v:.2f}" for v in values)))
        # Keep full precision in the notebook. Only the on-screen table rounds to two decimals.
        self.records.append((len(self.records)+1, self.trial.get(), 2, self.mass, self.elasticity,
                             self.prediction, *before[:2], *after[:2], before[2], after[2], before[3], after[3]))
        self.export.configure(text=f"Export trial notebook ({len(self.records)})", state="normal")
        # Compare the guess to B's speed (magnitude), even though the table reports signed
        # velocities.
        error = abs(self.prediction-abs(after[1]))
        if after[0] < 0:
            observation = "A rebounds to the left."
        elif self.elasticity == 0:
            observation = "The pods leave at the same speed."
        else:
            observation = "A comes to rest."
        self.result.set(f"Predicted {self.prediction:g} m/s   |   Measured {after[1]:.2f} m/s   |   Difference {error:.2f} m/s\n"
                        f"{observation} Kinetic energy changed by {after[3]-before[3]:.2f} J.")

    def save(self):
        path = filedialog.asksaveasfilename(parent=self.page, defaultextension=".csv",
                                            initialfile="collision_trials.csv", filetypes=[("CSV","*.csv")])
        # Cancelling the file picker returns an empty path and leaves the notebook in memory.
        if path:
            try:
                with open(path,"w",newline="",encoding="utf-8-sig") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(COLUMNS)
                    writer.writerows(self.records)
            except OSError as error:
                self.result.set(f"Could not save the notebook: {error}")


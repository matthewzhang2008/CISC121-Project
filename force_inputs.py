"""Numeric controls for a force vector. Canvas y increases downward."""
import math
import tkinter as tk
from tkinter import ttk


class ForceInputs:
    def __init__(self, parent, name, maximum, changed):
        self.maximum = maximum
        self.changed = changed
        self.syncing = False
        row = ttk.Frame(parent)
        row.pack(anchor="w", pady=3)
        ttk.Label(row, text=name, width=12).pack(side="left")
        self.variables = []
        self.entries = []
        for label in (f"Force (0–{maximum} N)", "Angle (degrees)"):
            ttk.Label(row, text=label).pack(side="left", padx=5)
            var = tk.StringVar()
            entry = ttk.Entry(row, textvariable=var, width=8)
            entry.pack(side="left", padx=(0, 8))
            self.variables.append(var)
            self.entries.append(entry)
            var.trace_add("write", self.edit)

    def vector(self):
        try:
            force, angle = (float(v.get()) for v in self.variables)
        except ValueError:
            return None
        if not 0 <= force <= self.maximum or not math.isfinite(angle):
            return None
        theta = math.radians(angle % 360)
        return force * math.cos(theta), -force * math.sin(theta)

    def edit(self, *_):
        if not self.syncing:
            vector = self.vector()
            if vector is not None:
                self.changed(*vector)

    def display(self, x, y):
        self.syncing = True
        self.variables[0].set(f"{math.hypot(x,y):.2f}")
        self.variables[1].set(f"{math.degrees(math.atan2(-y,x)) % 360:.1f}")
        self.syncing = False

    def enabled(self, yes):
        for entry in self.entries:
            entry.configure(state="normal" if yes else "disabled")

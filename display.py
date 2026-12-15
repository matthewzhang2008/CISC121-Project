"""Display a fixed-size physics world at the window's current scale."""
import time
import tkinter as tk
from tkinter import ttk
from sprites import sphere_image


class WorldCanvas(tk.Canvas):
    def __init__(self, parent, width, height, **options):
        super().__init__(parent, width=width, height=80, **options)
        self.world_size = width, height
        self.images = {}
        self.zoom = 1
        self.offset = (0, 0)
        self.bind("<Configure>", self.resize)

    def resize(self, event):
        width, height = self.world_size
        # Fit the whole world in the window with one scale factor so circles stay round.
        zoom = min(event.width / width, event.height / height)
        offset = ((event.width-width*zoom)/2, (event.height-height*zoom)/2)
        # Undo the old centring, resize the drawing, then centre it in the new window.
        self.move("all", -self.offset[0], -self.offset[1])
        self.scale("all", 0, 0, zoom/self.zoom, zoom/self.zoom)
        self.move("all", *offset)
        self.zoom, self.offset = zoom, offset

        # Tk scales image positions but keeps their pixel sizes. Rebuild the balls at the new
        # radius.
        if self.images:
            self.images.clear()
            for item in self.find_withtag("sphere"):
                tag = next(t for t in self.gettags(item) if t.startswith("material:"))
                _, surface, radius = tag.split(":")
                self.itemconfigure(item, image=self.sprite(surface, float(radius)))

    def sprite(self, surface, radius):
        pixels = max(1, round(radius * self.zoom))
        # Balls with the same material and screen radius can share one image across frames.
        key = surface, pixels
        if key not in self.images:
            self.images[key] = sphere_image(self, pixels, surface)
        return self.images[key]

    def ball(self, x, y, radius, surface, tag="scene"):
        tags = (tag, "sphere", f"material:{surface}:{radius}")
        return self.create_image(x, y, image=self.sprite(surface, radius), tags=tags)

    def _create(self, itemType, args, kw):
        # New drawings use world coordinates. Apply the same zoom and margins as the items
        # already on screen.
        item = super()._create(itemType, args, kw)
        self.scale(item, 0, 0, self.zoom, self.zoom)
        self.move(item, *self.offset)
        return item

    def mouse(self, sequence, callback):
        # Undo the display transform before passing the click to the game. Dragging then works
        # at any window size.
        def dispatch(event):
            event.x = (event.x-self.offset[0])/self.zoom
            event.y = (event.y-self.offset[1])/self.zoom
            callback(event)
        self.bind(sequence, dispatch)


# Every activity keeps the ID of its next frame so this button can cancel it.
class PauseButton(ttk.Button):
    def __init__(self, parent, simulation):
        super().__init__(parent, text="Pause", command=self.toggle)
        self.simulation = simulation
        self.active(False)

    def active(self, enabled):
        self.paused_at = None
        self.configure(text="Pause", state="normal" if enabled else "disabled")

    def toggle(self):
        sim = self.simulation
        if self.paused_at is None:
            self.paused_at = time.monotonic()
            self.master.master.after_cancel(sim.timer)
            sim.timer = None
            self.configure(text="Resume")
        else:
            # Shift the start time by the length of the pause so the simulation resumes at the
            # same instant.
            sim.started += time.monotonic() - self.paused_at
            self.paused_at = None
            self.configure(text="Pause")
            sim.tick()


"""Shared typography, colours and button states for the desktop lab."""
import math
import tkinter as tk
from tkinter import font, ttk

INK = "#193b60"
BLUE = "#155bb7"


def button_tile(root, colour):
    # ttk stretches the centre and keeps the eight-pixel corners round.
    image = tk.PhotoImage(master=root, width=20, height=20)
    rgb = bytes.fromhex(colour[1:])
    rows = []
    for y in range(20):
        row = []
        for x in range(20):
            # Blend the outermost corner pixels into white to soften the button outline.
            distance = math.hypot(max(abs(x - 9.5) - 2, 0), max(abs(y - 9.5) - 2, 0))
            opacity = max(0, min(1, 8 - distance))
            row.append("#%02x%02x%02x" % tuple(round(255 + opacity*(c-255)) for c in rgb))
        rows.append("{" + " ".join(row) + "}")
    image.put(" ".join(rows))
    return image


def apply_theme(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    available = set(font.families(root))
    # Use the first installed font in the list, with Tk's own font as the fallback.
    family = next((f for f in ("Inter", "Segoe UI", "Helvetica Neue", "DejaVu Sans") if f in available),
                  font.nametofont("TkDefaultFont").actual("family"))
    for name in ("TkDefaultFont", "TkTextFont", "TkHeadingFont", "TkMenuFont"):
        font.nametofont(name).configure(family=family, size=10)
    root.configure(background="white")
    style.configure(".", font="TkDefaultFont", foreground=INK, background="white",
                    bordercolor="#bacde0", lightcolor="#d9e5ef", darkcolor="#b6cbdd",
                    fieldbackground="white", selectbackground="#cce3ff", selectforeground=INK)
    # Screens refer to these named heading styles instead of choosing a font size for each
    # label.
    for name, size in (("Hero", 36), ("Title", 21), ("Section", 13)):
        style.configure(name+".TLabel", font=(family, size, "bold"), foreground="#12365f")
    style.configure("Note.TLabel", foreground="#486681")
    style.configure("Treeview", rowheight=29, background="white", fieldbackground="white", borderwidth=0)
    style.configure("Treeview.Heading", font=(family, 10, "bold"), background="#eaf3fc", relief="flat", padding=4)
    style.configure("TEntry", padding=(6, 4))
    style.configure("TCombobox", padding=(7, 3))
    style.map("TCombobox", fieldbackground=[("readonly", "#f2f7fc")])
    style.map("TEntry", fieldbackground=[("disabled", "#eef3f7")])
    style.map("TCheckbutton", background=[("active", "#eff6ff")])
    # The open dropdown is a Tk listbox with its own colour options.
    root.option_add("*TCombobox*Listbox.foreground", INK)
    root.option_add("*TCombobox*Listbox.background", "white")
    root.option_add("*TCombobox*Listbox.selectBackground", BLUE)
    root.option_add("*TCombobox*Listbox.selectForeground", "white")

    # Keep the images alive for as long as the window uses them. Tk stores the image names.
    root.button_images = []
    for name, colours, text in (
        ("TButton", ("#e8f1fb", "#d6e8fa", "#c2dcf6"), INK),
        ("Primary.TButton", (BLUE, "#104e9f", "#103f7d"), "white"),
    ):
        tiles = [button_tile(root, c) for c in (*colours, "#eef2f6")]
        root.button_images.extend(tiles)
        edge = name + ".rounded"
        style.element_create(edge, "image", tiles[0], ("disabled", tiles[3]),
                             ("pressed", tiles[2]), ("active", tiles[1]), border=8, sticky="nsew")
        # Wrap the label and its keyboard focus indicator inside the rounded image.
        style.layout(name, [(edge, {"sticky":"nsew","children":[("Button.focus", {"sticky":"nsew",
            "children":[("Button.padding", {"sticky":"nsew","children":[("Button.label", {"sticky":"nsew"})]})]})]})])
        style.configure(name, font=(family, 10, "bold"), padding=(13, 6), anchor="center",
                        foreground=text, focusthickness=1, focuscolor=text)
        style.map(name, foreground=[("disabled", "#596c80")])

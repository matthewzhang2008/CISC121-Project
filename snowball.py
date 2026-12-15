"""Launch a packed snowball at a snowman balanced on an icy shelf."""
import math
import time
from basketball import Basketball, DT, GRAVITY, R


# The launch controls and flight come from Basketball. This challenge changes what counts as a
# hit.
class Snowball(Basketball):
    title = "Snowball ledge"
    target_name = "Snowman"
    levels = (("Icy shelf", 425, 245, 0), ("High ridge", 545, 190, 0))

    def ready(self):
        self.slide = None
        super().ready()
        self.message.set("Aim for the snowman to knock it off the icy ledge.")

    def hit_target(self, old):
        x, y = self.ball
        # Test the body and head separately. Two circles touch when their centres are within
        # the sum of their radii.
        return (math.hypot(x-self.hx, y-self.hy) <= R+19 or
                math.hypot(x-self.hx, y-self.hy+30) <= R+13)

    def finish(self, made):
        if made and self.slide is None:
            # Save the instant of impact so the short fall animation can run before the level
            # ends.
            self.slide = self.frames * DT
            self.state = "sliding"
            self.message.set("Hit! Watch the snowman slide off the ledge.")
            self.tick()
        else:
            super().finish(made)

    def tick(self):
        if self.state != "sliding":
            # Until impact, use the same gravity and flight calculations as a basketball shot.
            super().tick()
            return
        self.frames = int((time.monotonic()-self.started)/DT)
        self.draw()
        if self.frames*DT-self.slide >= 1.2:
            self.finish(True)
        else:
            self.timer = self.page.after(16, self.tick)

    def draw_target(self, c):
        edge = self.hx+20
        floor = self.hy+19
        c.create_rectangle(self.hx-85,floor,edge,400,fill="#668ca1",outline="",tags="scene")
        for offset in (10, 43, 74):
            cx = self.hx-85+offset
            c.create_line(cx,floor+3,cx+6,floor+16,cx+2,floor+29,fill="#a3bcc7",tags="scene")
        c.create_line(self.hx-85,floor,edge,floor,fill="white",width=5,tags="scene")
        t = max(0,self.frames*DT-self.slide) if self.slide is not None else 0
        # The snowman slides 20 pixels to the edge at 95 pixels/s. Its scripted drop starts
        # after that.
        x = self.hx+95*t
        y = self.hy+0.5*GRAVITY*max(0,t-20/95)**2
        for offset, radius in ((0,19),(-30,13)):
            c.ball(x, y+offset, radius, "snow")
        c.create_oval(x+2,y-36,x+5,y-33,fill="#183143",tags="scene")
        c.create_polygon(x+6,y-31,x+20,y-28,x+6,y-26,fill="#ff9a50",tags="scene")

    def draw_ball(self, c, x, y):
        if self.slide is None:
            c.ball(x, y, R, "snow")

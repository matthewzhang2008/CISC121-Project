# CISC121-Project
Description:
Final project for CISC 121. This is a physics lab/simulator for children so that they can better learn and understand physics. It works with kinematics and dynamics, and has game modes as well for people to play. The demo video has been attached inside for viewing. 

How to run the code: 
Go to the collision_lab.py file on whatever IDE you're using, and click play. This should start up the GUI and all the attached assets to the code. Then, press the guide button in the main menu, this will explain in more detail how to run the lab simulator. 

Lessons Learned: 
Think simple, create, then expand. Initially with this project, I was ready to make a 3d simulator that was going to be very complicated with a large amount of math because I love physics, but as I got into actual development after designing the GUI, I realized that I am not able to complete my objective in the time given to me. Although I have previous experience working with physics in games and GUI in general, that's in Java. What took me a while to understand was how Tkinter and ttk fit together. Take the Launch button. I used ttk to create the button and give it the same style as the other buttons, but I still had to tell it what to do when someone clicked it. Even the parentheses mattered here. Writing command=self.launch gives the button a function to call later. Writing command=self.launch() would try to launch the pods while the screen was still being built. The animation made more sense once I understood that same idea. I could move the pods a little, draw them on the Tkinter canvas, then use after() to schedule the next update. That gives the window time to pick up a click on Pause between updates.

Design references:
- [PhET Collision Lab](https://phet.colorado.edu/en/simulations/collision-lab) inspired comparing collisions with different elasticities.
- [The Physics Classroom Collision Carts](https://www.physicsclassroom.com/Physics-Interactives/Momentum-and-Collisions/Collision-Carts) informed the before-and-after measurement table.

Opportunities:
Like I've said earlier, I plan to expand this in steps from a 2d physics simulator containing only dynamics and kinematics (as well as conservation of momentum) to containing all of physics. Then, if possible, expand it into 3d and upload it as open source so that children from all over the world have a better visualization of physics (which is reallyyy important!). Past that, making it more accessible is also on the list, as people with disabilities or impairments might not be able to run the program as well as others. 

Wins: 
I'm most proud of learning Python and getting comfortable enough with its syntax to build something I'd usually make in Java. Figuring out collisions all over again was frustrating, especially when two objects hit each other at an angle. I had to think about how heavy each one was and which way it was moving to figure out where they would both go after the hit. Once I got the hang of it, I actually enjoyed changing the setup and seeing if I could predict what would happen.

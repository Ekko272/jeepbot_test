import pygame
import time

pygame.init()
pygame.joystick.init()

count = pygame.joystick.get_count()

print(f"Controllers detected: {count}")

if count == 0:
    print("No controller detected!")
    pygame.quit()
    exit()

controller = pygame.joystick.Joystick(0)
controller.init()

print("Controller:", controller.get_name())
print("Number of axes:", controller.get_numaxes())
print("Number of buttons:", controller.get_numbuttons())

try:
    while True:
        pygame.event.pump()

        axes = [
            round(controller.get_axis(i), 3)
            for i in range(controller.get_numaxes())
        ]

        buttons = [
            controller.get_button(i)
            for i in range(controller.get_numbuttons())
        ]

        print(f"Axes: {axes} | Buttons: {buttons}")

        time.sleep(0.2)

except KeyboardInterrupt:
    print("\nController test stopped.")

finally:
    pygame.quit()
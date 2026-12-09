import classes
import pygame
import random
import sys

CELL_SIZE = 40
GRID_HEIGHT = 25
GRID_WIDTH = 25

DARK_GRAY = (30, 30, 30)
GRAY = (120, 120, 120)
GREEN = (0, 200, 0)
YELLOW = (220, 220, 0)
RED = (200, 0, 0)
WHITE = (255, 255, 255)
BACKGROUND = (20, 75, 29)
BLUE = (85, 255, 255)

pygame.init()
screen = pygame.display.set_mode((GRID_WIDTH * CELL_SIZE, GRID_HEIGHT * CELL_SIZE))
pygame.display.set_caption("Traffic Simulator - Atari Edition")
pygame_clock = pygame.time.Clock()

vertical_lines = [5, 10, 15, 20]
horizontal_lines = [5, 10, 15, 20]
horizontal_directions = {}

semaphores_set = []
cars_set = []

clock = classes.Clock()
cars_controller = classes.CarsController()

def opposite_direction(direction):
    return "RIGHT" if direction == "LEFT" else "LEFT"

def generate_valid_position():
    while True:
        if random.choice([True, False]):
            x = random.choice(vertical_lines)
            y = random.randint(0, GRID_HEIGHT-1)
        else:
            y = random.choice(horizontal_lines)
            x = random.randint(0, GRID_WIDTH-1)
        if not (x in vertical_lines and y in horizontal_lines):
            return x, y

def generate_semaphores():
    for i in vertical_lines:
        for j in horizontal_lines:
            if j not in horizontal_directions: 
                horizontal_directions[j] = random.choice(["LEFT", "RIGHT"])
            possible_directions = ["UP", "DOWN", horizontal_directions[j]]
            semaphore = classes.Semaphore(coord_x=i, coord_y=j, possible_directions=possible_directions, clock=clock)
            semaphores_set.append(semaphore)

def generate_cars():
    for i in range(11):
        while True:
            x, y = generate_valid_position()
            if x in vertical_lines:
                direction = random.choice(["UP", "DOWN"])
            elif y in horizontal_lines:
                direction = horizontal_directions[y]
            test = cars_controller.check_coord(car_id=i, car_coord_x=x, car_coord_y=y, direction=direction)
            if test:
                break
        speed = random.choice([1, 2, 4])
        is_ambulance = i == 10
        car = classes.Car(car_id=i, speed=speed, coord_x=x, coord_y=y, MAX_H=(GRID_HEIGHT-1), MAX_W=(GRID_WIDTH-1), direction=direction, clock=clock, cars_controller=cars_controller, semaphores=semaphores_set, is_ambulance=is_ambulance)
        cars_set.append(car)

def draw_roads():
    for x in vertical_lines:
        pygame.draw.rect(screen, DARK_GRAY, (x * CELL_SIZE, 0, CELL_SIZE, GRID_HEIGHT * CELL_SIZE))

    for y in horizontal_lines:
        pygame.draw.rect(screen, DARK_GRAY, (0, y * CELL_SIZE, GRID_WIDTH * CELL_SIZE, CELL_SIZE))

def draw_semaphores():
    for s in semaphores_set:
        pygame.draw.rect(screen, GRAY, (s.coord_x * CELL_SIZE, s.coord_y * CELL_SIZE, CELL_SIZE, CELL_SIZE))
        draw_direction_triangle(s.coord_x * CELL_SIZE, s.coord_y * CELL_SIZE, s.direction)

def draw_direction_triangle(x, y, direction):
    cx = x + CELL_SIZE // 2
    cy = y + CELL_SIZE // 2
    offset = CELL_SIZE // 3

    if direction == "UP":
        points = [(cx, cy - offset), (cx - offset, cy + offset), (cx + offset, cy + offset)]
    elif direction == "DOWN":
        points = [(cx, cy + offset), (cx - offset, cy - offset), (cx + offset, cy - offset)]
    elif direction == "LEFT":
        points = [(cx + offset, cy), (cx - offset, cy - offset), (cx - offset, cy + offset)]
    elif direction == "RIGHT":
        points = [(cx - offset, cy), (cx + offset, cy - offset), (cx + offset, cy + offset)]

    pygame.draw.polygon(screen, BLUE, points)

def get_car_color(car):
    if car.is_ambulance:
        return WHITE
    if car.speed == 1:
        return GREEN
    if car.speed == 2:
        return YELLOW
    return RED

def draw_cars():
    thickness = CELL_SIZE // 2
    for car in cars_set:
        x = car.coord_x * CELL_SIZE
        y = car.coord_y * CELL_SIZE
        color = get_car_color(car)
        if car.direction == "UP":
            rect = pygame.Rect(x + CELL_SIZE - thickness, y, thickness, CELL_SIZE)
        elif car.direction == "DOWN":
            rect = pygame.Rect(x, y, thickness, CELL_SIZE)
        elif car.direction == "LEFT":
            rect = pygame.Rect(x, y, CELL_SIZE, thickness)
        elif car.direction == "RIGHT":
            rect = pygame.Rect(x, y + CELL_SIZE - thickness, CELL_SIZE, thickness)
        pygame.draw.rect(screen, color, rect)

if __name__ == "__main__":
    generate_semaphores()
    generate_cars()
    for semaphore in semaphores_set:
        semaphore.start()
    for car in cars_set:
        car.start()
    clock.start()

    running = True

    while running:
        pygame_clock.tick(30)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.event.post(pygame.event.Event(pygame.QUIT))

        screen.fill(BACKGROUND)

        draw_roads()
        draw_semaphores()
        draw_cars()

        pygame.display.flip()

    pygame.quit()
    sys.exit()

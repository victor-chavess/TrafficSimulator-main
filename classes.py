import threading
import time
import random

### Classe do relógio ###

class Clock(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.condition = threading.Condition()
    def run(self):
        # A cada intervalo de tempo, incrementa um tick em todos os objetos.
        while True:
            time.sleep(0.4)
            with self.condition:
                self.condition.notify_all()

### Classe dos semáforos ###

class Semaphore(threading.Thread):
    def __init__(self, coord_x, coord_y, possible_directions, clock):
        super().__init__(daemon=True)
        self.coord_x = coord_x
        self.coord_y = coord_y
        self.possible_directions = possible_directions
        self.direction = self.possible_directions[0]
        self.clock = clock
        self.lock = threading.Lock()
        self.condition = threading.Condition(self.lock)
        self.count_tick = 0
        self.index = 0
        self.busy = False
        self.current_car = None
        self.emergency = False

    def change_direction(self):
        # O semáforo libera passagem a cada direção por vez, a não ser que esteja em estado de emergência.
        with self.condition:
            if not self.emergency:
                self.index = (self.index + 1) % len(self.possible_directions)
                self.direction = self.possible_directions[self.index]
            self.condition.notify_all()

    def acquire(self, car):
        with self.condition:
            # Ambulâncias obrigam que o semáforo libere seu acesso imediatamente.
            if car.is_ambulance == True:
                # Ambulância ativa estado de emergência que desativa a troca de sinal.
                self.emergency = True
                self.direction = car.direction
                self.condition.notify_all()
            # Carros só acessam o cruzamento se for sua vez e se não há carros no cruzamento.
            while self.busy or self.direction != car.direction:
                self.condition.wait()
            self.busy = True
            self.current_car = car

    def release(self, car):
        # É necessário que os carros liberem o acesso ao cruzamento, para evitar colisões.
        with self.condition:
            if self.current_car == car:
                self.busy = False
                self.current_car = None
                # Caso o carro seja uma ambulância, desativa o estado de emergência. Sinal volta a funcionar normalmente.
                if self.emergency and car.is_ambulance:
                    self.emergency = False
                self.condition.notify_all()

    def run(self):
        while True:
            # Muda a direção a cada número especifíco de ticks.
            with self.clock.condition:
                self.clock.condition.wait()
            self.count_tick += 1
            if self.count_tick == 20:
                self.change_direction()
                self.count_tick = 0

### Classe do controlador ###

class CarsController():
    def __init__(self):
        self.cars = {}
        self.lock = threading.Lock()

    # Checa se posição e direção desejada está disponível, caso sim atualiza posição na tabela.
    def check_coord(self, car_id, car_coord_x, car_coord_y, direction):
        with self.lock:
            for car in self.cars.values():
                if car["car_coord_x"] == car_coord_x and car["car_coord_y"] == car_coord_y and car["direction"] == direction:
                    return False
            self.cars[car_id] = {
                "car_coord_x": car_coord_x,
                "car_coord_y": car_coord_y,
                "direction": direction
            }
            return True

### Classe dos carros ###
                
class Car(threading.Thread):
    def __init__(self, car_id, speed, coord_x, coord_y, MAX_H, MAX_W, direction, clock, cars_controller, semaphores, is_ambulance):
        super().__init__(daemon=True)
        self.car_id = car_id
        self.speed = speed
        self.coord_x = coord_x
        self.coord_y = coord_y
        self.MAX_H = MAX_H
        self.MAX_W = MAX_W
        self.direction = direction
        self.op_direction = self.opposite_direction(self.direction)
        self.clock = clock
        self.cars_controller = cars_controller
        self.semaphores = semaphores
        # Ambulâncias tem prioridade em cruzamentos, adiciona-se uma flag para alertar semáforos.
        self.is_ambulance = is_ambulance
        self.current_semaphore = None
        self.count_tick = 0
        
    def opposite_direction(self, direction):
        match direction:
            case "UP": return "DOWN"
            case "DOWN": return "UP"
            case "LEFT": return "RIGHT"
            case "RIGHT": return "LEFT"

    def move(self):
        new_coord_x = self.coord_x
        old_coord_x = self.coord_x
        new_coord_y = self.coord_y
        old_coord_y = self.coord_y
        match self.direction:
            case "UP": 
                if self.coord_y != self.MAX_H:
                    new_coord_y += 1 
                else:
                    new_coord_y = 0
            case "DOWN":
                if self.coord_y != 0:
                    new_coord_y -= 1 
                else:
                    new_coord_y = self.MAX_H
            case "LEFT":
                if self.coord_x != 0:
                    new_coord_x -= 1 
                else:
                    new_coord_x = self.MAX_W
            case "RIGHT":
                if self.coord_x != self.MAX_W:
                    new_coord_x += 1 
                else:
                    new_coord_x = 0
        # Checa se a direção que deseja ir é um cruzamento. Se sim, aguarda o semáforo.
        for semaphore in self.semaphores:
            if semaphore.coord_x == new_coord_x and semaphore.coord_y == new_coord_y:
                # Carro adquire o semáforo, bloqueando acesso de outros carros e evitando colisões.
                semaphore.acquire(self)
                self.current_semaphore = semaphore
                # Ao entrar em cruzamentos, carros podem escolher mudar de direção. Por regra geral, não é possível que o carro dê meia-volta.
                valid_options = [
                    option for option in semaphore.possible_directions if option != self.op_direction
                ]
                self.direction = random.choice(valid_options)
                self.op_direction = self.opposite_direction(self.direction)
                break
        # Checa se a direção que deseja ir contém um carro. Se sim, não se move.
        check = self.cars_controller.check_coord(self.car_id, new_coord_x, new_coord_y, self.direction)
        if not check:
            if self.current_semaphore is not None:
                self.current_semaphore.release(self)
                self.current_semaphore = None
            return

        self.coord_x = new_coord_x
        self.coord_y = new_coord_y

        # Ao sair do cruzamento os carros liberam o semáforo.
        if self.current_semaphore is not None:
            if self.current_semaphore.coord_x == old_coord_x and self.current_semaphore.coord_y == old_coord_y:
                self.current_semaphore.release(self)
                self.current_semaphore = None

    def run(self):
        while True:
            with self.clock.condition:
                self.clock.condition.wait()
            self.count_tick += 1
            # Carros tem diferentes velocidades, logo só se movem a cada número especifíco de ticks.
            if self.count_tick == self.speed:
                self.move()
                self.count_tick = 0
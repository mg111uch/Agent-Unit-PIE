class Paddle:
    def __init__(self, x, y, width, height, speed):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.speed = speed

    def move(self, direction):
        self.x += direction * self.speed
        self.x = max(0, min(800, self.x))
        return self.x

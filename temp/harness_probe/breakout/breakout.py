"""Breakout - renderer-free core + optional Pygame renderer.

SPEC items 1-10: window setup, paddle, ball, ball-paddle collision,
bricks, ball-brick collision+score, game states/UI, lives/difficulty,
AI setup (optional torch PolicyNet + heuristic/random), GameEnv training infra.
Core Game.step() is pure logic, shared by manual play, AI demo and GameEnv.
"""
import math, os, random

WIDTH, HEIGHT = 800, 600
PADDLE_W, PADDLE_H, PADDLE_SPEED = 100, 12, 7
PADDLE_Y = HEIGHT - 30
BALL_R = 8
BRICK_COLS, BRICK_W, BRICK_H = 10, 74, 20
BRICK_TOP, BRICK_GAP = 60, 4
MAX_ROWS = 8
STATE_DIM = 55  # ball x,y,vx,vy (4) + paddle x (1) + 50 brick flags

try:
    import torch
    import torch.nn as nn
    class PolicyNet(nn.Module):
        def __init__(self, state_dim=STATE_DIM, hidden=128, actions=3):
            super().__init__()
            self.net = nn.Sequential(nn.Linear(state_dim, hidden), nn.ReLU(),
                                     nn.Linear(hidden, hidden), nn.ReLU(),
                                     nn.Linear(hidden, actions))
        def forward(self, x): return self.net(x)
        def act(self, state):
            with torch.no_grad():
                return int(torch.argmax(self.net(torch.tensor(state, dtype=torch.float32))).item())
    def load_policy(path="policy_model.pth"):
        if not os.path.exists(path): return None
        m = PolicyNet(); m.load_state_dict(torch.load(path, map_location="cpu")); m.eval(); return m
except Exception:
    torch = None
    class PolicyNet:  # stub when torch absent; game still runs
        def __init__(self, *a, **k): pass
        def act(self, state): return 1
    def load_policy(path="policy_model.pth"): return None


class Paddle:
    def __init__(self, x=None, y=PADDLE_Y, width=PADDLE_W, height=PADDLE_H, speed=PADDLE_SPEED):
        self.width, self.height, self.speed, self.y = width, height, speed, y
        self.x = (WIDTH - width) / 2 if x is None else x
    @property
    def center_x(self): return self.x + self.width / 2
    def move(self, direction):
        self.x = max(0, min(WIDTH - self.width, self.x + direction * self.speed))
        return self.x
    def rect(self): return (self.x, self.y, self.width, self.height)


class Ball:
    def __init__(self, x=WIDTH/2, y=HEIGHT/2, vx=3.0, vy=-3.0, radius=BALL_R):
        self.x, self.y, self.vx, self.vy, self.radius = float(x), float(y), float(vx), float(vy), radius
    @property
    def speed(self): return math.hypot(self.vx, self.vy)
    def reset(self, speed=4.24):
        self.x, self.y = WIDTH/2, HEIGHT/2
        a = random.uniform(-math.pi/3, -math.pi/6)  # up-left/up-right-ish
        self.vx, self.vy = speed*math.cos(a+math.pi/2)*0.7, -abs(speed*0.7)
        # deterministic-ish simple launch upward
        self.vx, self.vy = speed*0.5, -speed*0.866
    def move(self):
        self.x += self.vx; self.y += self.vy
        if self.x - self.radius <= 0:
            self.x = self.radius; self.vx = abs(self.vx)
        elif self.x + self.radius >= WIDTH:
            self.x = WIDTH - self.radius; self.vx = -abs(self.vx)
        if self.y - self.radius <= 0:
            self.y = self.radius; self.vy = abs(self.vy)


class Brick:
    def __init__(self, x, y, width=BRICK_W, height=BRICK_H, color=(200,80,80), points=10):
        self.x, self.y, self.width, self.height, self.color, self.points = x, y, width, height, color, points
        self.alive = True
    def rect(self): return (self.x, self.y, self.width, self.height)
    def overlaps(self, ball):
        return (ball.x+ball.radius > self.x and ball.x-ball.radius < self.x+self.width
                and ball.y+ball.radius > self.y and ball.y-ball.radius < self.y+self.height)


class Game:
    """Pure-logic core. state: menu|playing|game_over|win ; mode: manual|ai"""
    def __init__(self, seed=None):
        if seed is not None: random.seed(seed)
        self.state = "menu"; self.mode = "manual"
        self.score = 0; self.lives = 3; self.level = 1
        self.paddle = Paddle(); self.ball = Ball()
        self.bricks = []; self._build_bricks(); self.ball.reset(self._ball_speed())
        self.reward = 0.0; self.done = False
    def _ball_speed(self): return 4.24 + (self.level-1)*0.5 + sum(1 for _ in ())  # difficulty
    def _build_bricks(self):
        rows = min(4 + self.level, MAX_ROWS)
        colors = [(220,70,70),(230,150,50),(240,220,70),(80,200,100),(70,140,230),(160,100,230),(230,100,180),(100,220,220)]
        self.bricks = []
        for r in range(rows):
            for c in range(BRICK_COLS):
                x = 5 + c*(BRICK_W+BRICK_GAP); y = BRICK_TOP + r*(BRICK_H+BRICK_GAP)
                self.bricks.append(Brick(x, y, color=colors[r % len(colors)], points=10*(rows-r)))
    def start(self, mode="manual"):
        self.mode = mode; self.state = "playing"; self.score = 0; self.lives = 3; self.level = 1
        self.paddle = Paddle(); self._build_bricks(); self.ball.reset(self._ball_speed()); self.done = False
    def restart(self): self.start(self.mode)
    def to_menu(self): self.state = "menu"
    def heuristic_action(self):
        d = self.ball.x - self.paddle.center_x
        return 1 if d > 5 else (-1 if d < -5 else 0)
    def get_state(self):
        flags = [1.0 if b.alive else 0.0 for b in self.bricks[:50]]
        flags += [0.0]*(50-len(flags))
        return [self.ball.x/WIDTH, self.ball.y/HEIGHT, self.ball.vx/10, self.ball.vy/10,
                self.paddle.x/WIDTH] + flags
    def step(self, action=0):
        """action -1/0/1 (or 0/1/2 for env compat handled in GameEnv). Returns reward."""
        reward = 0.0
        if self.state != "playing": return reward
        if self.mode == "ai" and action == 0 and False: pass
        self.paddle.move(int(action))
        self.ball.move(); b = self.ball; p = self.paddle
        # paddle collision with angle reflection, speed preserved
        if b.vy > 0 and p.x <= b.x <= p.x+p.width and p.y <= b.y+b.radius <= p.y+p.height+abs(b.vy)+2:
            rel = max(-1.0, min(1.0, (b.x - p.center_x) / (p.width/2)))
            ang = rel * (math.pi/3)  # max 60 deg
            sp = b.speed or self._ball_speed()
            b.vx, b.vy = sp*math.sin(ang), -abs(sp*math.cos(ang))
            b.y = p.y - b.radius; reward += 0.01
        # bricks
        for br in self.bricks:
            if br.alive and br.overlaps(b):
                br.alive = False; self.score += br.points; reward += 1.0
                # reflect based on smallest penetration axis approx: flip vy (dominant case)
                b.vy = -b.vy
                # difficulty: slight speedup
                sp = min(b.speed*1.02, 12); 
                if b.speed: b.vx, b.vy = b.vx/b.speed*sp, b.vy/b.speed*sp if False else (b.vx/(b.speed)*sp, b.vy/(math.hypot(b.vx,b.vy))*sp)
                break
        # lose life
        if b.y - b.radius > HEIGHT:
            self.lives -= 1; reward -= 1.0
            if self.lives <= 0:
                self.state = "game_over"; self.done = True
            else:
                b.reset(self._ball_speed())
        # win / next level
        if self.bricks and all(not br.alive for br in self.bricks):
            self.level += 1
            if self.level > 3:
                self.state = "win"; self.done = True
            else:
                self._build_bricks(); b.reset(self._ball_speed())
        self.reward = reward
        return reward
    def draw(self, renderer): renderer.draw(self)  # delegation for renderer split


class GameEnv:
    """RL wrapper: reset()->state(55), step(action 0=left,1=stay,2=right)->(state,reward,done,info)"""
    def __init__(self, seed=None):
        self.game = Game(seed=seed); self.game.start("manual")
    def reset(self):
        self.game.start("manual"); return self.game.get_state()
    def step(self, action):
        mapping = {0:-1, 1:0, 2:1, -1:-1}
        a = mapping.get(int(action), 0)
        r = self.game.step(a)
        done = self.game.done or self.game.state in ("game_over","win")
        return self.game.get_state(), float(r), bool(done), {"score": self.game.score, "lives": self.game.lives}


class PygameRenderer:
    def __init__(self):
        import pygame
        self.pygame = pygame; pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT)); pygame.display.set_caption("Breakout")
        self.font = pygame.font.SysFont(None, 36); self.clock = pygame.time.Clock()
    def draw(self, game):
        pg = self.pygame; pg.draw.rect(self.screen, (10,10,20), (0,0,WIDTH,HEIGHT))
        for br in game.bricks:
            if br.alive: pg.draw.rect(self.screen, br.color, br.rect())
        pg.draw.rect(self.screen, (240,240,240), game.paddle.rect())
        pg.draw.circle(self.screen, (255,255,255), (int(game.ball.x), int(game.ball.y)), game.ball.radius)
        txt = self.font.render(f"Score {game.score}  Lives {game.lives}  Level {game.level}", True, (255,255,255))
        self.screen.blit(txt, (10,10))
        if game.state == "menu":
            t = self.font.render("SPACE=manual  A=AI  Esc=quit", True, (255,255,0)); self.screen.blit(t,(180,300))
        elif game.state in ("game_over","win"):
            t = self.font.render(game.state.upper()+"  R=restart M=menu", True, (255,255,0)); self.screen.blit(t,(200,300))
        pg.display.flip(); self.clock.tick(60)


def handle_events(game, renderer):
    pg = renderer.pygame
    for e in pg.event.get():
        if e.type == pg.QUIT: return False
        if e.type == pg.KEYDOWN:
            if e.key == pg.K_ESCAPE: return False
            if e.key == pg.K_SPACE and game.state == "menu": game.start("manual")
            if e.key == pg.K_a and game.state == "menu": game.start("ai")
            if e.key == pg.K_r and game.state != "menu": game.restart()
            if e.key == pg.K_m: game.to_menu()
    return True


def advance(game, renderer, policy=None):
    keys = renderer.pygame.key.get_pressed()
    if game.mode == "ai":
        a = policy.act(game.get_state()) if policy else game.heuristic_action()
        a = {0:-1,1:0,2:1}.get(a, a) if policy else a
        game.step(a)
    else:
        a = (1 if keys[renderer.pygame.K_RIGHT] or keys[renderer.pygame.K_d] else 0) - (1 if keys[renderer.pygame.K_LEFT] or keys[renderer.pygame.K_a] else 0)
        game.step(a)
    renderer.draw(game)


def main():
    game = Game(); renderer = PygameRenderer(); policy = load_policy()
    while handle_events(game, renderer):
        if game.state == "playing": advance(game, renderer, policy)
        else: renderer.draw(game)


if __name__ == "__main__":
    main()

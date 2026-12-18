import os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(__file__))
from breakout import Game, GameEnv, Paddle, Ball, Brick, PolicyNet, STATE_DIM, WIDTH

def playing():
    g = Game(seed=0); g.start("manual"); return g

def test_paddle_clamp():
    p = Paddle(x=0); p.move(-1); assert p.x == 0
    p = Paddle(x=WIDTH-p.width); p.move(1); assert p.x == WIDTH-p.width

def test_ball_wall_bounce():
    b = Ball(x=5, y=100, vx=-3, vy=-2); b.move(); assert b.vx > 0 and b.x >= b.radius
    b = Ball(x=WIDTH-5, y=100, vx=3, vy=-2); b.move(); assert b.vx < 0
    b = Ball(x=100, y=5, vx=1, vy=-3); b.move(); assert b.vy > 0

def test_bricks_grid_and_state_dim():
    g = playing(); assert len(g.bricks) > 0 and all(br.alive for br in g.bricks)
    assert len(g.get_state()) == STATE_DIM == 55

def test_paddle_collision_angle_and_speed():
    g = playing(); g.ball.x = g.paddle.center_x; g.ball.y = g.paddle.y - 5; g.ball.vx, g.ball.vy = 0, 3
    sp = g.ball.speed; g.step(0); assert g.ball.vy < 0 and abs(g.ball.speed - sp) < 0.6

def test_brick_collision_score_reward():
    g = playing(); br = g.bricks[0]; g.ball.x, g.ball.y = br.x+br.width/2, br.y+br.height/2; g.ball.vx, g.ball.vy = 0, -3
    s = g.score; r = g.step(0); assert not br.alive and g.score > s and r > 0

def test_life_loss_and_game_over():
    g = playing(); lives = g.lives; g.ball.x, g.ball.y, g.ball.vy = 100, 610, 3; g.step(0); assert g.lives == lives-1
    g.lives = 1; g.ball.y = 610; g.ball.vy = 3; g.step(0); assert g.state == "game_over"

def test_win_next_level():
    g = playing()
    for br in g.bricks: br.alive = False
    br = g.bricks[0]; br.alive = True; g.ball.x, g.ball.y = br.x+10, br.y+10; g.ball.vx, g.ball.vy = 0, -2
    g.step(0); assert g.level == 2 and any(br.alive for br in g.bricks)

def test_menu_start_restart():
    g = Game(seed=1); assert g.state == "menu"; g.start("manual"); assert g.state == "playing"
    g.score = 99; g.restart(); assert g.score == 0 and g.lives == 3

def test_env_reset_step_terminates():
    env = GameEnv(seed=0); s = env.reset(); assert len(s) == 55
    done = False
    for i in range(5000):
        s, r, done, info = env.step(1)
        if done: break
    assert done

def test_heuristic_ai_progress():
    g = Game(seed=0); g.start("ai")
    for _ in range(20000):
        g.step(g.heuristic_action())
        if g.state != "playing": break
    assert g.score > 0

def test_policy_net_stub_or_torch():
    m = PolicyNet(); a = m.act([0.0]*STATE_DIM); assert a in (0,1,2)

def test_renderer_headless():
    import pygame
    from breakout import PygameRenderer
    r = PygameRenderer(); g = playing(); r.draw(g); pygame.quit()

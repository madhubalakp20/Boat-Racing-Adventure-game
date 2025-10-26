"""
boat_racing_adventure.py
Boat Racing Adventure - Pygame prototype

Controls:
- Left / Right arrows (or A / D): move boat horizontally
- Up arrow (or W): accelerate forward slightly
- Space: use collected boost (if available)
- R: restart after game over
- Esc or window close: quit
"""

import pygame
import random
from collections import deque

pygame.init()
WIDTH, HEIGHT = 900, 600
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Boat Racing Adventure")
CLOCK = pygame.time.Clock()

# Fonts
FONT = pygame.font.SysFont("consolas", 20)
BIG = pygame.font.SysFont("consolas", 46)

# Colors
WATER_DARK = (12, 80, 110)
WATER_LIGHT = (22, 120, 160)
BOAT_COLOR = (240, 240, 255)
BOAT_HULL = (10, 10, 30)
BUOY_COLOR = (255, 80, 80)
LOG_COLOR = (90, 60, 20)
PICKUP_COLOR = (250, 220, 90)
TEXT_COLOR = (240, 240, 240)
SPLASH_COLOR = (200, 230, 255)

# Game constants
LANE_MARGIN = 90
PLAYER_Y = HEIGHT - 140
PLAYER_SPEED_X = 420
BASE_SCROLL_SPEED = 220
SPEED_BOOST_AMOUNT = 120
SPAWN_INTERVAL = 0.9
OBSTACLE_MIN_SPEED = 0.95
OBSTACLE_MAX_SPEED = 1.35
OBSTACLE_TYPES = ['buoy', 'log']
BOOST_PICKUP_CHANCE = 0.08
INVULN_TIME = 1.0
MAX_LIVES = 3
PARTICLE_COUNT = 12


def clamp(v, a, b):
    return max(a, min(b, v))


def draw_text_center(surf, text, font, color, pos):
    r = font.render(text, True, color)
    rect = r.get_rect(center=pos)
    surf.blit(r, rect)


class Particle:
    def __init__(self, x, y):
        self.x = x + random.uniform(-12, 12)
        self.y = y + random.uniform(-6, 6)
        self.vx = random.uniform(-140, 140)
        self.vy = random.uniform(-220, -60)
        self.life = random.uniform(0.4, 0.9)
        self.age = 0

    def update(self, dt):
        self.age += dt
        self.vy += 800 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, surf):
        t = clamp(1 - self.age / self.life, 0, 1)
        if t <= 0:
            return
        r = int(3 * t + 1)
        s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        alpha = int(190 * t)
        s.fill((*SPLASH_COLOR, alpha))
        surf.blit(s, (self.x - r, self.y - r))


class Obstacle:
    def __init__(self, x, y, kind, speed_mult=1.0):
        self.x = x
        self.y = y
        self.kind = kind
        self.speed_mult = speed_mult
        if kind == 'buoy':
            self.w, self.h = 28, 36
        elif kind == 'log':
            self.w, self.h = 72, 30
        elif kind == 'pickup':
            self.w, self.h = 30, 30
        self.rect = pygame.Rect(self.x, self.y, self.w, self.h)

    def update(self, dt, scroll_speed):
        self.y += scroll_speed * self.speed_mult * dt
        self.rect.topleft = (self.x, self.y)

    def draw(self, surf):
        if self.kind == 'buoy':
            pygame.draw.ellipse(surf, BUOY_COLOR, self.rect)
            pygame.draw.rect(surf, (255, 255, 255),
                             (self.x + 6, self.y + 8, self.w - 12, 8))
        elif self.kind == 'log':
            pygame.draw.rect(surf, LOG_COLOR, self.rect, border_radius=6)
            for i in range(3):
                rx = int(self.x + 8 + i * 20)
                ry = int(self.y + 6)
                pygame.draw.circle(surf, (70, 45, 15), (rx, ry), 3)
        elif self.kind == 'pickup':
            rr = pygame.Rect(self.x, self.y, self.w, self.h)
            pygame.draw.rect(surf, PICKUP_COLOR, rr, border_radius=8)
            cx, cy = rr.center
            pygame.draw.rect(surf, (50, 50, 50), (cx - 2, cy - 10, 4, 20))
            pygame.draw.rect(surf, (50, 50, 50), (cx - 10, cy - 2, 20, 4))


class Player:
    W, H = 56, 42

    def __init__(self, x):
        self.x = x
        self.y = PLAYER_Y
        self.vx = 0
        self.rect = pygame.Rect(self.x, self.y, Player.W, Player.H)
        self.lives = MAX_LIVES
        self.invuln = 0.0
        self.boosts = 0
        self.score = 0
        self.distance = 0.0

    def update(self, dt, keys, scroll_speed):
        move = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move += 1
        self.vx = move * PLAYER_SPEED_X
        self.x += self.vx * dt

        left_bound = LANE_MARGIN + 8
        right_bound = WIDTH - LANE_MARGIN - Player.W - 8
        self.x = clamp(self.x, left_bound, right_bound)
        self.rect.topleft = (int(self.x), int(self.y))

        if self.invuln > 0:
            self.invuln -= dt

        self.distance += scroll_speed * dt * 0.1
        self.score += int(scroll_speed * dt * 0.02)

    def draw(self, surf):
        hull = pygame.Rect(self.x + 6, self.y + 18, Player.W - 12, 18)
        pygame.draw.rect(surf, BOAT_HULL, hull, border_radius=10)
        deck = pygame.Rect(self.x + 10, self.y + 6, Player.W - 20, 26)
        pygame.draw.rect(surf, BOAT_COLOR, deck, border_radius=8)
        pygame.draw.rect(surf, (30, 30, 40),
                         (self.x + 22, self.y + 10, 12, 8), border_radius=3)
        pygame.draw.polygon(surf, (220, 30, 80),
                            [(self.x + 4, self.y + 10), (self.x + 4, self.y + 4), (self.x + 18, self.y + 7)])
        if self.invuln > 0:
            alpha = int(160 * (self.invuln / INVULN_TIME))
            s = pygame.Surface((Player.W + 8, Player.H + 8), pygame.SRCALPHA)
            s.fill((255, 255, 255, alpha // 3))
            surf.blit(s, (self.x - 4, self.y - 4))


class WaterBg:
    def __init__(self):
        self.stripes = []
        stripe_count = 8
        for i in range(stripe_count):
            h = HEIGHT // stripe_count
            self.stripes.append({'h': h, 'speed': 40 + i * 18,
                                 'y': i * h, 'color': (WATER_DARK if i % 2 == 0 else WATER_LIGHT)})

    def update(self, dt, base_scroll):
        for s in self.stripes:
            s['y'] += base_scroll * (0.02 + s['speed'] / 800.0) * dt * 0.6
            if s['y'] >= HEIGHT:
                s['y'] -= HEIGHT

    def draw(self, surf):
        for s in self.stripes:
            y = int(s['y'])
            h = s['h']
            pygame.draw.rect(surf, s['color'], (0, y, WIDTH, h))
            pygame.draw.rect(surf, s['color'], (0, y - HEIGHT, WIDTH, h))


def main():
    player = Player(WIDTH // 2 - Player.W // 2)
    water = WaterBg()
    obstacles = []
    particles = deque()
    spawn_timer = 0.5
    run = True
    base_scroll = BASE_SCROLL_SPEED
    multiplier_time = 0.0
    score_multiplier = 1.0
    game_over = False

    while run:
        dt = CLOCK.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    run = False
                elif event.key == pygame.K_SPACE and not game_over:
                    if player.boosts > 0:
                        player.boosts -= 1
                        base_scroll += SPEED_BOOST_AMOUNT * 0.9
                        multiplier_time = 3.2
                        score_multiplier = 2.0
                elif event.key == pygame.K_r and game_over:
                    player = Player(WIDTH // 2 - Player.W // 2)
                    obstacles.clear()
                    particles.clear()
                    spawn_timer = 0.5
                    base_scroll = BASE_SCROLL_SPEED
                    multiplier_time = 0.0
                    score_multiplier = 1.0
                    game_over = False

        keys = pygame.key.get_pressed()

        if keys[pygame.K_UP] or keys[pygame.K_w]:
            base_scroll += 600 * dt
        else:
            base_scroll -= 140 * dt
        base_scroll = clamp(base_scroll, 140, 820)

        water.update(dt, base_scroll)

        spawn_timer -= dt
        if spawn_timer <= 0 and not game_over:
            spawn_timer = SPAWN_INTERVAL * random.uniform(0.72, 1.18)
            lane_x = random.uniform(LANE_MARGIN + 12,
                                    WIDTH - LANE_MARGIN - 72)
            is_pickup = random.random() < BOOST_PICKUP_CHANCE
            if is_pickup:
                o = Obstacle(lane_x, -40, 'pickup',
                             random.uniform(0.9, 1.2))
            else:
                kind = random.choice(OBSTACLE_TYPES)
                o = Obstacle(lane_x, -60, kind,
                             random.uniform(OBSTACLE_MIN_SPEED, OBSTACLE_MAX_SPEED))
            obstacles.append(o)

        for o in list(obstacles):
            o.update(dt, base_scroll)
            if o.y > HEIGHT + 80:
                obstacles.remove(o)
                player.score += int(8 * score_multiplier)

        if not game_over:
            player.update(dt, keys, base_scroll)

        if multiplier_time > 0:
            multiplier_time -= dt
            if multiplier_time <= 0:
                score_multiplier = 1.0

        if not game_over:
            for o in list(obstacles):
                if player.rect.colliderect(o.rect):
                    if o.kind == 'pickup':
                        player.boosts += 1
                        player.score += int(40 * score_multiplier)
                        for _ in range(10):
                            particles.append(
                                Particle(player.x + Player.W / 2, player.y + Player.H))
                        obstacles.remove(o)
                    else:
                        if player.invuln <= 0:
                            player.lives -= 1
                            player.invuln = INVULN_TIME
                            for _ in range(PARTICLE_COUNT):
                                particles.append(
                                    Particle(player.x + Player.W / 2, player.y + Player.H))
                            obstacles.remove(o)
                            base_scroll = max(140, base_scroll - 200)
                            if player.lives <= 0:
                                game_over = True
                                break

        for p in list(particles):
            p.update(dt)
            if p.age >= p.life:
                particles.remove(p)

        # -------- DRAWING ------------
        SCREEN.fill(WATER_DARK)
        water.draw(SCREEN)

        pygame.draw.rect(SCREEN, (30, 90, 60),
                         (0, 0, LANE_MARGIN, HEIGHT))
        pygame.draw.rect(SCREEN, (30, 90, 60),
                         (WIDTH - LANE_MARGIN, 0, LANE_MARGIN, HEIGHT))

        for i in range(0, HEIGHT, 40):
            pygame.draw.circle(SCREEN, (40, 120, 80), (12, i + 8), 6)
            pygame.draw.circle(SCREEN, (40, 120, 80),
                               (WIDTH - 12, i + 16), 6)

        seg_h = 28
        for y in range(-100, HEIGHT + 200, seg_h * 2):
            pygame.draw.rect(SCREEN, (255, 255, 255),
                             (WIDTH // 2 - 2,
                              y + int((pygame.time.get_ticks() / 8) % (seg_h * 2)),
                              4, seg_h), border_radius=2)

        for o in obstacles:
            o.draw(SCREEN)

        player.draw(SCREEN)
        for p in particles:
            p.draw(SCREEN)

        draw_text_center(SCREEN, f"Score: {int(player.score)}",
                         FONT, TEXT_COLOR, (110, 22))
        draw_text_center(SCREEN, f"Distance: {int(player.distance)} m",
                         FONT, TEXT_COLOR, (300, 22))
        draw_text_center(SCREEN, f"Speed: {int(base_scroll)}",
                         FONT, TEXT_COLOR, (520, 22))
        draw_text_center(SCREEN, f"Boosts: {player.boosts}",
                         FONT, TEXT_COLOR, (720, 22))

        for i in range(player.lives):
            pygame.draw.rect(SCREEN, (230, 70, 70),
                             (WIDTH - 160 + i * 36, 10, 28, 16), border_radius=4)

        if score_multiplier > 1.0:
            draw_text_center(SCREEN, f"x{score_multiplier:.1f}!",
                             BIG, (240, 220, 60), (WIDTH // 2, 60))

        ins_text = "Arrows/A,D: Move   Up/W: Push   Space: Use Boost   R: Restart"
        SCREEN.blit(FONT.render(ins_text, True, TEXT_COLOR),
                    (12, HEIGHT - 26))

        if game_over:
            s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            s.fill((6, 6, 6, 180))
            SCREEN.blit(s, (0, 0))
            draw_text_center(SCREEN, "GAME OVER", BIG,
                             (240, 100, 100), (WIDTH // 2, HEIGHT // 2 - 40))
            draw_text_center(SCREEN, f"Final Score: {int(player.score)}",
                             FONT, TEXT_COLOR, (WIDTH // 2, HEIGHT // 2 + 6))
            draw_text_center(SCREEN, f"Distance Travelled: {int(player.distance)} m",
                             FONT, TEXT_COLOR, (WIDTH // 2, HEIGHT // 2 + 36))
            draw_text_center(SCREEN, "Press R to restart or Esc to quit",
                             FONT, TEXT_COLOR, (WIDTH // 2, HEIGHT // 2 + 82))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()

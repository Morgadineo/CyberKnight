import math
import os
import random
import sys
import time
import pgzrun
from pgzero.builtins import *

if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    os.chdir(sys._MEIPASS)

WIDTH = 1200
HEIGHT = 800
TITLE = "CyberKnight"
FPS = 60

COUNT_DOWN = 3
DIRS = [1, 2, 3, 4]


## === Map === ###
map = load_tile_map('mapa')


## === Global States === ###
mode = "menu"
mouse_pos = (0, 0)
enemieskilled = 0
points = 0
timeleft = 60 * 60
motivodamorte = ""
rank_letter = None
player_damage_cooldown = 0.0


## == menu == ###
play_button = Rect(WIDTH // 2 - 110, HEIGHT // 2 - 35, 220, 70)


## === SHOP === ###
shop_using = False
iceswordget = False
buy_button = Rect(400, 100, 180, 55)


## === Musics === ###
music.play("alien")
music.set_volume(0.2)


## === INVENTÁRIO E ITENS === #
inventorymax = 10
inventory = {}
inventory_using = False

gemas = 10
level = 1
exp_actual = 0
expmax = 10
exp_multiplier = 2


## ==== enemies ==== ##
ENEMY_BASE_SPAWN_DISTANCE = (50, 200)
ENEMY_INITIAL_QUANTITY = 1000
ENEMY_SPAWN_SECOND = 1
ENEMY_IMAGES = ['lula', 'goblin']

enemy_spawn_rate = 0.001
enemy_spawn_time = 0
enemies = []


def spawn_enemy():
    x, y = enemy_define_spawn_point()
    enemy_type = random.choice(ENEMY_IMAGES)

    enemy = None
    match enemy_type:
        case 'lula':
            enemy = enemy_spawn_lula(x, y)
        case 'goblin':
            enemy = enemy_spawn_goblin(x, y)

    if enemy is not None:
        enemy.hit_cooldown = 0.0
        enemies.append(enemy)


def enemy_spawn_goblin(x, y):
    enemy = Actor("enemies/goblin", (x, y))
    enemy.life = 10
    enemy.speed = random.randint(1, 2)
    return enemy


def enemy_spawn_lula(x, y):
    sprite = Sprite('enemies/lula', frame_width=26, frame_height=24, row=0, frames=2, fps=4)
    enemy = Actor(sprite, (x, y), scale=2)
    enemy.life = 20
    enemy.speed = 1
    return enemy


def enemy_define_spawn_point():
    direction = random.randint(1, 4)
    x = random.randint(-100, WIDTH + 100)
    y = random.randint(-100, HEIGHT + 100)
    distance = random.randint(ENEMY_BASE_SPAWN_DISTANCE[0], ENEMY_BASE_SPAWN_DISTANCE[1])

    if direction == 1:
        y = -distance
    elif direction == 2:
        x = WIDTH + distance
    elif direction == 3:
        y = HEIGHT + distance
    elif direction == 4:
        x = -distance

    return (x, y)


def enemy_movement(enemy):
    dx = player.x - enemy.x
    dy = player.y - enemy.y
    dist_sq = dx * dx + dy * dy

    if dist_sq <= enemy.speed * enemy.speed:
        return

    dist = math.sqrt(dist_sq)
    enemy.x += (dx / dist) * enemy.speed
    enemy.y += (dy / dist) * enemy.speed

    ## == Flipping == ###
    if dx < 0:
        enemy.flip_h = True
    else:
        enemy.flip_h = False


def apply_enemy_damage(enemy, amount, cooldown=0.0):
    if enemy.hit_cooldown <= 0:
        enemy.life -= amount
        enemy.hit_cooldown = cooldown


def enemy_update(enemy, dt):
    enemy.hit_cooldown = max(0.0, getattr(enemy, "hit_cooldown", 0.0) - dt)
    enemy.draw()
    enemy_movement(enemy)

    if player.right_hand_is_attacking and (enemy.colliderect(player.right_hand) or enemy.colliderect(player)):
        apply_enemy_damage(enemy, player.right_hand.damage, cooldown=0.12)
    elif enemy.colliderect(player):
        apply_enemy_damage(enemy, 2, cooldown=0.4)


def enemies_update(dt):
    global gemas, exp_actual, enemy_spawn_time, enemy_spawn_rate
    global inventorymax, inventory, enemieskilled, points

    enemy_spawn_time += dt + enemy_spawn_rate
    enemy_spawn_rate += 0.0001

    if enemy_spawn_time >= ENEMY_SPAWN_SECOND:
        spawn_enemy()
        enemy_spawn_time = 0

    for enemy in enemies[:]:
        enemy_update(enemy, dt)
        if enemy.life <= 0:
            enemies.remove(enemy)
            enemieskilled += 1
            points += 10
            gemas += random.randint(1, 10)
            exp_actual += 1

            itemchance = random.randint(1, 100)
            if itemchance <= 25 and inventorymax > len(inventory):
                inventory["Helmet"] = 2


## ==== Player ==== ##
PLAYER_INITIAL_POS = (WIDTH / 2, HEIGHT / 2)
PLAYER_LEFT_HAND_OFF_SET = (0, 20)
PLAYER_RIGHT_HAND_OFF_SET = (30, -30)
PLAYER_SPEED = 5

walking = False
player = Actor("player", PLAYER_INITIAL_POS)
player_mov_x = 0
player_mov_y = 0
player.speed = PLAYER_SPEED
player.life = 100
player.lifemax = 100

player.left_hand = None
player.right_hand = None
player.right_hand_is_attacking = False
player.right_hand_attacking_time = 0
defend = False


## ==== Armas ==== ##
shield = Actor("shield")

sword_images = ['sword/sword_' + str(i) for i in range(1, 6)]
sword = Actor(sword_images[0], scale=2)
sword.base_image = sword.image
sword.attack_animation = Sprite(sword_images, fps=8, loop=False)
sword.ATTACK_TIME = 1
sword.damage = 20


def sword_attack(enemy):
    enemy.life -= sword.damage


sword.attack = sword_attack

dagger_images = ['dagger/dagger_' + str(i) for i in range(1, 8)]
dagger = Actor(dagger_images[0], scale=1)
dagger.base_image = dagger.image
dagger.attack_animation = Sprite(dagger_images, fps=8, loop=False)
dagger.ATTACK_TIME = 0.3
dagger.damage = 1


def dagger_attack(enemy):
    enemy.life -= dagger.damage


dagger.attack = dagger_attack

player.left_hand = shield
player.right_hand = sword


## ==== SONS ===== ##
steps = []
nextsteptime = 0
stepdelay = 0.8


## ==== Rating ==== ##
def rating():
    global mode
    if mode == "gameover":
        if enemieskilled >= 200:
            return "S"
        elif enemieskilled >= 100:
            return "A"
        elif enemieskilled >= 75:
            return "B"
        elif enemieskilled >= 50:
            return "C"
        elif enemieskilled >= 25:
            return "D"
        else:
            return "F"


def update_rank():
    global rank_letter
    rank_letter = rating()


## ==== Funções ==== ##
def player_attack():
    player.right_hand_is_attacking = True
    player.right_hand.sprite = player.right_hand.attack_animation

    dano = 50 if sword.image == "icesword" else 20
    for enemy in enemies:
        if enemy.colliderect(sword) or enemy.colliderect(player.right_hand) or enemy.colliderect(player):
            enemy.life -= dano
            enemy.hit_cooldown = 0.12

    try:
        sounds.sword.set_volume(0.4)
        sounds.sword.play()
    except Exception:
        pass


def player_update_hands_position():
    angle_rad = math.radians(player.angle)
    dir_x = math.cos(angle_rad)
    dir_y = -math.sin(angle_rad)
    perp_x = -dir_y
    perp_y = dir_x

    player.left_hand.pos = (
        player.x + dir_x * PLAYER_LEFT_HAND_OFF_SET[0] - perp_x * PLAYER_LEFT_HAND_OFF_SET[1],
        player.y + dir_y * PLAYER_LEFT_HAND_OFF_SET[0] - perp_y * PLAYER_LEFT_HAND_OFF_SET[1]
    )
    player.left_hand.angle = player.angle

    player.right_hand.pos = (
        player.x + dir_x * PLAYER_RIGHT_HAND_OFF_SET[0] - perp_x * PLAYER_RIGHT_HAND_OFF_SET[1],
        player.y + dir_y * PLAYER_RIGHT_HAND_OFF_SET[0] - perp_y * PLAYER_RIGHT_HAND_OFF_SET[1]
    )
    player.right_hand.angle = player.angle


def player_movement():
    global inventory_using, nextsteptime, stepdelay, walking
    if not inventory_using:
        if keyboard.w:
            player.y -= player.speed
            walking = True
        elif keyboard.s:
            player.y += player.speed
            walking = True
        if keyboard.a:
            player.x -= player.speed
            walking = True
        elif keyboard.d:
            player.x += player.speed
            walking = True

        if not keyboard.w and not keyboard.s and not keyboard.a and not keyboard.d:
            walking = False
        player.angle = player.angle_to(mouse_pos)

    if walking:
        if time.time() - nextsteptime >= stepdelay:
            try:
                sounds.tapetinhopisando.set_volume(0.4)
                sounds.tapetinhopisando.play()
            except Exception:
                pass
            nextsteptime = time.time()


def levelup():
    global exp_multiplier, expmax, exp_actual, level
    if exp_actual >= expmax:
        level += 1
        exp_actual -= expmax
        expmax = expmax * exp_multiplier


def player_attack_update():
    if player.right_hand_is_attacking and player.right_hand.animation_finished:
        player.right_hand.image = player.right_hand.base_image
        player.right_hand_is_attacking = False


def player_update():
    player.angle = player.angle_to(mouse_pos)
    player_movement()
    player_update_hands_position()
    player_attack_update()


def check_player_contact_damage(dt):
    global defend, player_damage_cooldown
    player_damage_cooldown = max(0.0, player_damage_cooldown - dt)
    if player.collidelist(enemies) != -1:
        if not defend and player_damage_cooldown <= 0.0:
            player.life -= 10
            player_damage_cooldown = 0.35


def check_gameover():
    global mode, motivodamorte, timeleft
    if timeleft <= 0:
        motivodamorte = "time's up"
        mode = "gameover"
        update_rank()
    elif player.life <= 0:
        motivodamorte = "Life under zero"
        player.life = 0
        mode = "gameover"
        update_rank()


## ==== Pgzero ==== ##
def draw():
    global exp_actual, gemas, expmax, level, mode, enemieskilled, points, motivodamorte

    if mode == "menu":
        screen.fill((20, 24, 38))
        screen.draw.text(TITLE, center=(WIDTH // 2, 140), fontsize=64, color="cyan")
        screen.draw.filled_rect(play_button, (0, 180, 120))
        screen.draw.rect(play_button, "white")
        screen.draw.text("PLAY", center=play_button.center, fontsize=38, color="white")

    elif mode == "game":
        map.draw()
        map.follow(player, enemies)
        player.draw()
        player.left_hand.draw()
        player.right_hand.draw()

        for enemy in enemies:
            enemy.draw()

        if not inventory_using:
            screen.draw.text("Enemies killed: " + str(enemieskilled) + "/1k", (20, 50), fontsize=40, color="black")
            screen.draw.text("Time left: " + str(timeleft // 60), (20, 100), fontsize=40, color="black")

            redlife = Rect(20, HEIGHT - 100, player.lifemax * 1.5, 20)
            lifebar = Rect(20, HEIGHT - 100, max(0, player.life) * 1.5, 20)
            screen.draw.filled_rect(redlife, "red")
            screen.draw.filled_rect(lifebar, "green")
            screen.draw.text("Life: " + str(player.life), (20, HEIGHT - 100), fontsize=30, color="black")
            screen.draw.text("Points: " + str(points), (20, HEIGHT - 140), fontsize=30, color="white")

        if inventory_using:
            inventorybg = Rect(WIDTH // 2, HEIGHT // 2, WIDTH, HEIGHT)
            inventorybg.center = WIDTH // 2, HEIGHT // 2
            screen.draw.filled_rect(inventorybg, "black")
            screen.draw.text("Level: " + str(level), (20, 20), fontsize=30, color="yellow")
            screen.draw.text("XP: " + str(exp_actual) + " / " + str(expmax), (200, 20), fontsize=30, color="cyan")
            screen.draw.text("Gems: " + str(gemas), (20, 50), fontsize=30, color="green")

        elif shop_using:
            shopbg = Rect(WIDTH // 2, HEIGHT // 2, WIDTH, HEIGHT)
            shopbg.center = WIDTH // 2, HEIGHT // 2
            screen.draw.filled_rect(shopbg, (45, 45, 55))
            screen.draw.text("SHOP", (50, 40), fontsize=42, color="yellow")
            screen.draw.text("Ice Sword: 5 Gems", (50, 110), fontsize=30, color="cyan")

            cor_botao = (40, 140, 220) if gemas >= 5 and not iceswordget else (90, 90, 100)
            texto_botao = "BOUGHT" if iceswordget else "BUY"
            screen.draw.filled_rect(buy_button, cor_botao)
            screen.draw.rect(buy_button, "white")
            screen.draw.text(texto_botao, center=buy_button.center, fontsize=28, color="white")

    elif mode == "gameover":
        screen.fill("white")
        screen.draw.text(f"{TITLE} - Game Over", (WIDTH // 2 - 260, 100), fontsize=60, color="red")
        screen.draw.text("You lost because: " + str(motivodamorte), (WIDTH // 2 - 200, 200), fontsize=40, color="black")
        screen.draw.text("Enemies killed: " + str(enemieskilled), (WIDTH // 2 - 200, 240), fontsize=40, color="black")
        screen.draw.text("Points gained: " + str(points), (WIDTH // 2 - 200, 280), fontsize=40, color="black")
        if rank_letter:
            rank_box = Rect(WIDTH // 2 - 50, HEIGHT // 2 + 40, 100, 100)
            screen.draw.filled_rect(rank_box, (30, 30, 45))
            screen.draw.rect(rank_box, "black")
            screen.draw.text(rank_letter, center=rank_box.center, fontsize=54, color="yellow")


def on_key_down(key):
    global inventory_using, shop_using, mode
    if mode == "game":
        if key == keys.TAB:
            shop_using = False
            inventory_using = not inventory_using
        elif key == keys.C:
            inventory_using = False
            shop_using = not shop_using


def update(dt):
    global mode, player, timeleft, motivodamorte
    if mode == "game":
        levelup()
        timeleft -= 1
        player_update()
        enemies_update(dt)
        check_player_contact_damage(dt)
        check_gameover()


def on_mouse_move(pos):
    global mouse_pos
    mouse_pos = pos


def on_mouse_down(pos, button):
    global mode, defend, gemas, iceswordget

    if mode == "menu":
        if button == mouse.LEFT and play_button.collidepoint(pos):
            mode = "game"

    elif mode == "game":
        if button == mouse.LEFT:
            shield.image = "shield"
            defend = False
            player_attack()
            if shop_using and buy_button.collidepoint(pos):
                if gemas >= 5 and not iceswordget:
                    gemas -= 5
                    iceswordget = True
                    sword.image = "icesword"

        elif button == mouse.RIGHT:
            defend = True
            shield.image = "shielddefend"


pgzrun.go()

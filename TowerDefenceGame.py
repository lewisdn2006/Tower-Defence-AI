# Import necessary libraries
import os
import pygame as pg  # Import the Pygame library for game development
import sys  # Import the sys module for system-specific parameters and functions
from collections import deque  # Import the deque class from the collections module
import math  # Import the math module for mathematical operations
import random  # Import the random module for random number generation
import csv  # Import the csv module for reading and writing CSV files

# Import game state writer for AI training communication
try:
    from game_state_writer import write_game_state
    AI_STATE_WRITER_AVAILABLE = True
except ImportError:
    AI_STATE_WRITER_AVAILABLE = False
    print("Game state writer not available - AI training communication disabled")

# Global game state variables (accessible for AI training)
game_running = False
lives = 10
current_wave = 0
currency = 500
towers = []
enemies = []
current_wave_index = 0
new_wave_health = 1000000
wave = 0
enemies_remaining = 0
selected_tower = None
selected_money_tower = None
money_towers = []
money_texts = []
enemy_queue = deque()
spawn_time = 500
last_spawn_time = 0
health_addition = 100
current_targeting = "first"
total_money_spent = 0
total_damage_dealt = 0
total_upgrades = 0
total_towers_placed = 0
autoplay = False
AI_TRAINING_MODE = False

# Define colors using RGB values (these can be constants)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0, 128)
GREY = (169, 169, 169)
DARKISHGREY = (150, 150, 150, 5)
TEAL = (0, 200, 200)
PURPLE = (255, 0, 255)
DARKRED = (100, 0, 0)
YELLOW = (255, 255, 0)
BLUE = (0, 0, 255)
BROWN = (150, 75, 0)
DARKBLUE = (0, 0, 100)
ORANGE = (255, 100, 100)
LIGHTBLUE = (100, 100, 255)
WHITE = (255, 255, 255)
DARKGREY = (100, 100, 100)
GOLD = (212, 175, 55)

# Define targeting options using a dictionary
TARGETING_OPTIONS = {
    "close": "Close",
    "first": "First",
    "strong": "Strong",
    "weak": "Weak"
}

# Dictionary of tower types mapped to key names and attributes
TOWER_TYPES = {
    "1": {
        "name": "1",
        "color": GREEN,
        "range": 150,
        "damage": 8,
        "attack_cooldown": 2500,
        "price": 50,
        "projectile_type": "normal"
    },
    "2": {
        "name": "2",
        "color": PURPLE,
        "range": 200,
        "damage": 2,
        "attack_cooldown": 500,
        "price": 150,
        "projectile_type": "normal"
    },
    "3": {
        "name": "3",
        "color": BLUE,
        "range": 600,
        "damage": 60,
        "attack_cooldown": 4000,
        "price": 70,
        "projectile_type": "normal"
    },
    "4": {
        "name": "4",
        "color": YELLOW,
        "range": 400,
        "damage": 10,
        "attack_cooldown": 450,
        "price": 1000,
        "projectile_type": "normal"
    },
    "5": {
        "name": "5",
        "color": BROWN,
        "range": 100,
        "damage": 2,
        "attack_cooldown": 200,
        "price": 300,
        "projectile_type": "normal"
    },
    "6": {
        "name": "6",
        "color": GREY,
        "range": 1000,
        "damage": 100,
        "attack_cooldown": 100,
        "price": 100000,
        "projectile_type": "normal"
    },
    "m": {
        "name": "m",
        "color": GOLD,
        "range": None,
        "damage": None,
        "attack_cooldown": None,
        "price": 1000,
        "money_tower": True,
        "generation_rate": 20,
        "num_generations": 10
    },
    "7": {
        "name": "7",
        "color": (0, 255, 255),  # Cyan, not used by other towers
        "range": 250,
        "damage": 100,
        "attack_cooldown": 1200,
        "price": 5000,
        "projectile_type": "cannonball"
    }
}

def initialize_game():
    """Initialize pygame and create game window"""
    global width, height, screen, clock, game_width, game_height
    global game_screen_initialised, gameover_screen_initialised
    global upgrade_10x, current_wave_index, new_wave_health, wave, enemies_remaining
    global selected_tower, selected_money_tower, towers, money_towers, money_texts
    global enemies, enemy_queue, spawn_time, last_spawn_time, lives, currency
    global current_wave, health_addition, current_targeting, total_money_spent
    global total_damage_dealt, total_upgrades, total_towers_placed, autoplay
    global sidebar, map_chosen, FONT, rect_width, rect_height, gap, start_x, start_y
    global map_rects, map_1, map_1_preview, map_2, map_2_preview, map_3, map_3_preview
    global map_, background_image, tower_width, tower_height, tower_range_color
    global health_bar_height, game_running, main, leaderboard, level_select_game
    global level_select_leaderboard, name, game, gameover, tower_placement_mode
    global tower_to_place_type, tower_to_place_color, tower_to_place_price
    global tower_to_place_range, tower_to_place_damage, tower_to_place_cooldown
    global tower_to_place_projectile, sidebar_tower_buttons, path
    global AI_TRAINING_MODE
    
    # Check if we're in AI training mode
    AI_TRAINING_MODE = hasattr(sys.modules['__main__'], 'AI_TRAINING_MODE')
    
    # Set SDL window position before initializing pygame
    os.environ['SDL_VIDEO_WINDOW_POS'] = "10,10"  # (x, y) position on your screen
    
    # Print a message to indicate that the game has started
    print("Game opened")
    
    # Initialize Pygame
    pg.init()

    # Set up the display window
    width, height = 1500, 900  # Define the width and height of the game window
    screen = pg.display.set_mode((width, height))  # Create the game window with the specified width and height
    pg.display.set_caption('Tower Defence Game')  # Set the title of the game window
    clock = pg.time.Clock()  # Create a Clock object to track time in the game
    game_width, game_height = 1500, 750
    game_screen_initialised = False  # Flag to check if the game screen has been initialized
    gameover_screen_initialised = False

    # 10x upgrade button variable
    upgrade_10x = False

    # Variables for the waves
    current_wave_index = 0  # Index of the current wave
    new_wave_health = 1000000  # Health of the new wave of enemies
    wave = 0  # Wave number
    enemies_remaining = 0  # Number of enemies remaining in the current wave

    # Start with the selected towers set to none
    selected_tower = None  # Variable to store the selected tower
    selected_money_tower = None  # Variable to store the selected money tower

    # Lists to store placed towers, money towers, and money texts
    towers = []  # List to store placed towers
    money_towers = []  # List to store money towers
    money_texts = []  # List to store money texts

    # List to store active enemies
    enemies = []  # List to store active enemies

    # Queue to manage enemy wave spawning
    enemy_queue = deque()  # Create a deque (double-ended queue) to manage enemy wave spawning
    spawn_time = 500  # Time delay between enemy spawns in milliseconds
    last_spawn_time = pg.time.get_ticks()  # Get the current time in milliseconds

    # Define lives
    lives = 10  # Number of lives the player starts with

    # Constants
    currency = 500  # Starting amount of currency for the player
    current_wave = 0  # Current wave number
    health_addition = 100  # Amount of health added to each new wave

    # Add a variable to keep track of the current targeting option
    current_targeting = "first"  # Default targeting option

    # Define total variables to track game statistics
    total_money_spent = 0  # Total money spent by the player
    total_damage_dealt = 0  # Total damage dealt to enemies
    total_upgrades = 0  # Total number of tower upgrades
    total_towers_placed = 0  # Total number of towers placed by the player

    # Autoplay variable
    autoplay = False  # Variable to enable or disable autoplay mode

    # Load sidebar image
    sidebar = pg.image.load('NEA_Sidebar.png')  # Load the sidebar image

    # Create map_chosen variable
    map_chosen = "map1"  # Default map chosen by the player

    # Define rectangles for map selection
    FONT = pg.font.SysFont(None, 36)  # Define the font for map selection text
    rect_width = 200  # Width of each map selection rectangle
    rect_height = 150  # Height of each map selection rectangle
    gap = 50  # Gap between map selection rectangles
    start_x = (width - (3 * rect_width + 2 * gap)) // 2  # Calculate starting X position for map selection rectangles
    start_y = (height - (2 * rect_height + gap)) // 2  # Calculate starting Y position for map selection rectangles
    map_rects = []  # List to store map selection rectangles
    for i in range(2):
        for j in range(3):
            # Create a rectangle for each map selection option and add it to the map_rects list
            rect = pg.Rect(start_x + (rect_width + gap) * j, start_y + (rect_height + gap) * i, rect_width, rect_height)
            map_rects.append(rect)

    # Load map images and map previews
    map_1 = pg.image.load('map1.png')
    map_1_preview = pg.image.load('map1preview.png')
    map_2 = pg.image.load('map2.png')
    map_2_preview = pg.image.load('map2preview.png')
    map_3 = pg.image.load('map3.png')
    map_3_preview = pg.image.load('map3preview.png')

    # Set the default map and background image
    map_ = map_1
    background_image = pg.image.load("map1.png").convert_alpha()

    # Tower properties
    tower_width, tower_height = 40, 40  # Width and height of tower sprites
    tower_range_color = (169, 169, 169, 10)  # Grey with alpha for transparency
    health_bar_height = 10  # Height of the health bar

    # Set the correct main loop boolean variables
    game_running = True
    main = True
    leaderboard = False
    level_select_game = False
    level_select_leaderboard = False
    name = False
    game = False
    gameover = False
    
    #print("Game variables initialized successfully")
    #print(f"game_running: {game_running}")
    #print(f"main: {main}")

    # --- Tower Placement Mode State ---
    tower_placement_mode = False  # True if player is placing a tower
    tower_to_place_type = None    # Stores the type of tower being placed
    tower_to_place_color = None   # Color of tower being placed
    tower_to_place_price = 100    # Default price, can be set per tower type
    tower_to_place_range = 100    # Default range, can be set per tower type
    tower_to_place_damage = 10    # Default damage, can be set per tower type
    tower_to_place_cooldown = 1000 # Default cooldown
    tower_to_place_projectile = "normal" 

    # Example sidebar rectangles for tower selection (customize as needed)
    sidebar_tower_buttons = []
    button_width = 60
    button_height = 60
    button_gap = 20
    max_per_row = 3
    start_x = 1020
    start_y = 100
    row = 0
    col = 0
    for idx, (key, tower) in enumerate(TOWER_TYPES.items()):
        x = start_x + col * (button_width + button_gap)
        y = start_y + row * (button_height + button_gap)
        rect = pg.Rect(x, y, button_width, button_height)
        sidebar_tower_buttons.append({
            "rect": rect,
            "type": key,
            "color": tower["color"],
            "price": tower["price"],
            "range": tower.get("range"),
            "damage": tower.get("damage"),
            "cooldown": tower.get("attack_cooldown"),
            "money_tower": tower.get("money_tower", False),
            "generation_rate": tower.get("generation_rate"),
            "num_generations": tower.get("num_generations"),
            "projectile_type": tower.get("projectile_type", "normal")
        })
        col += 1
        if col >= max_per_row:
            col = 0
            row += 1
    
    # Initialize path as an empty list (will be set based on map selection)
    path = []

# Define targeting options using a dictionary
TARGETING_OPTIONS = {
    "close": "Close",
    "first": "First",
    "strong": "Strong",
    "weak": "Weak"
}





# Define enemy types using a dictionary
ENEMY_TYPES = {
    "RED": {"color": RED, "base_health": 50, "base_worth": 25, "speed": 2, "damage": 1},
    "DARKRED": {"color": DARKRED, "base_health": 150, "base_worth": 75, "speed": 2, "damage": 4},
    "DARKBLUE": {"color": DARKBLUE, "base_health": 5000, "base_worth": 2500, "speed": 1, "damage": 20},
    "ORANGE": {"color": ORANGE, "base_health": 500, "base_worth": 250, "speed": 2, "damage": 4},
    "LIGHTBLUE": {"color": LIGHTBLUE, "base_health": 600, "base_worth": 300, "speed": 3, "damage": 5},
    "WHITE": {"color": WHITE, "base_health": 2000, "base_worth": 1000, "speed": 1, "damage": 100},
    "PURPLE": {"color": PURPLE, "base_health": 1000, "base_worth": 500, "speed": 2, "damage": 10},
}

# Define waves
waves = [
    {"enemies": [{"type": "RED", "count": 5}, {"type": "DARKRED", "count": 3}], "enemy_total": 8}, #1 - 1100
    {"enemies": [{"type": "RED", "count": 10}, {"type": "DARKRED", "count": 5}], "enemy_total": 15}, #2 - 2000
    {"enemies": [{"type": "RED", "count": 15}, {"type": "DARKRED", "count": 10}], "enemy_total": 25}, #3 - 3500
    {"enemies": [{"type": "DARKRED", "count": 10}, {"type": "ORANGE", "count": 5}], "enemy_total": 15}, #4 - 14500
    {"enemies": [{"type": "RED", "count": 20}, {"type": "ORANGE", "count": 10}], "enemy_total": 30}, #5 - 27000
    {"enemies": [{"type": "DARKRED", "count": 10}, {"type": "LIGHTBLUE", "count": 5}], "enemy_total": 15}, #6 - 17000
    {"enemies": [{"type": "DARKRED", "count": 15}, {"type": "LIGHTBLUE", "count": 10}], "enemy_total": 25}, #7 - 33000
    {"enemies": [{"type": "ORANGE", "count": 10}, {"type": "WHITE", "count": 1}], "enemy_total": 11}, #8 - 35000
    {"enemies": [{"type": "RED", "count": 30}, {"type": "DARKRED", "count": 20}], "enemy_total": 50}, #9 - 7000
    {"enemies": [{"type": "LIGHTBLUE", "count": 20}, {"type": "DARKBLUE", "count": 1}], "enemy_total": 21}, #10 - 110000
    {"enemies": [{"type": "DARKBLUE", "count": 10}], "enemy_total": 10}, #11 - 500000
    {"enemies": [{"type": "WHITE", "count": 1}, {"type": "PURPLE", "count": 10}], "enemy_total": 11}, #12 - 79690
    {"enemies": [{"type": "ORANGE", "count": 15}, {"type": "PURPLE", "count": 10}], "enemy_total": 25}, #13 - 107190
    {"enemies": [{"type": "DARKRED", "count": 30}, {"type": "LIGHTBLUE", "count": 20}], "enemy_total": 50}, #14 - 66000
    {"enemies": [{"type": "LIGHTBLUE", "count": 25}, {"type": "DARKBLUE", "count": 25}], "enemy_total": 50}, #15 - 1325000
    {"enemies": [{"type": "RED", "count": 40}, {"type": "ORANGE", "count": 20}], "enemy_total": 60}, #16 - 54000
    {"enemies": [{"type": "LIGHTBLUE", "count": 30}, {"type": "DARKBLUE", "count": 20}], "enemy_total": 50}, #17 - 1090000
    {"enemies": [{"type": "DARKRED", "count": 50}], "enemy_total": 50}, #18 - 10000
    {"enemies": [{"type": "DARKRED", "count": 40}, {"type": "LIGHTBLUE", "count": 30}], "enemy_total": 70}, #19 - 98000
    {"enemies": [{"type": "LIGHTBLUE", "count": 40}, {"type": "DARKBLUE", "count": 30}], "enemy_total": 70}, #20 - 1620000
    {"enemies": [{"type": "RED", "count": 50}, {"type": "ORANGE", "count": 25}], "enemy_total": 75}, #21 - 67500
    {"enemies": [{"type": "DARKRED", "count": 50}, {"type": "ORANGE", "count": 30}], "enemy_total": 80}, #22 - 85000
    {"enemies": [{"type": "RED", "count": 50}, {"type": "DARKRED", "count": 50}, {"type": "ORANGE", "count": 50}], "enemy_total": 150}, #23 - 140000
]

# Define projectile types at the top so it's available everywhere
PROJECTILE_TYPES = {
    "normal": {
        "size": 10,
        "color": (205, 255, 0),
        "damage": None,  # Use tower's damage
        "speed": 0.5,
        "pierce": 2  
    },
    "cannonball": {
        "size": 15,
        "color": (255, 0, 0),
        "damage": 100,
        "speed": 0.75,
        "pierce": 50
    }
}


### CLASSES AND METHODS


class Enemy:
    def __init__(self, x, y, width, height, color, path, base_health=10, base_worth=50, speed=1, damage=1):
        # Initialize the enemy object with its properties
        self.rect = pg.Rect(x, y, width, height)  # Create a rectangle representing the enemy's position and size
        self.color = color  # Set the color of the enemy
        self.path = path  # Set the path that the enemy will follow
        self.target_index = 0  # Initialize the index of the current target point in the path
        self.health = base_health  # Set the initial health of the enemy
        self.max_health = base_health  # Set the maximum health of the enemy
        self.is_targeted = False  # Flag to indicate if the enemy is targeted by a tower
        self.worth = base_worth  # Set the worth of the enemy (how much money the player earns for defeating it)
        self.speed = speed  # Set the speed of the enemy
        self.damage = damage  # Set the damage dealt by the enemy when it reaches the end of the path

    def take_damage(self, damage):
        # Method to reduce the enemy's health when it takes damage
        #print("Before:", self.health)  # Uncomment to print the enemy's health before taking damage
        self.health -= damage  # Reduce the enemy's health by the amount of damage
        if self.health <= 0:  # Check if the enemy's health has reached zero or below
            self.health = 0  # Set the enemy's health to zero (to prevent negative health)
            if self.target_index < len(self.path) - 1:  # Check if the enemy has not reached the end of the path
                self.target_index += 1  # Move the target index to the next point in the path
        #print("After:", self.health)  # Uncomment to print the enemy's health after taking damage

      
class Tower:
    def __init__(self, x, y, width, height, color, range_radius, damage=1, attack_cooldown=1000, price=100, projectile_type="normal"):
        self.rect = pg.Rect(x, y, width, height)
        self.color = color
        self.range_radius = range_radius
        self.range_color = GREY
        self.enemy_in_range = False
        self.attack_timer = pg.time.get_ticks()
        self.damage = damage
        self.attack_cooldown = attack_cooldown
        self.last_attack_time = 0
        self.price = price
        self.selected = False
        self.upgrade_count = {"damage": 0, "range": 0, "speed": 0}
        self.upgrade_cost = {"damage": 250, "range": 250, "speed": 250}
        self.targeting = "first"
        self.prestige_count = 0
        self.projectiles = []  # List to store projectiles
        self.projectile_type = projectile_type
        # --- Tower statistics ---
        self.total_money_spent = price  # Total money spent on this tower (including upgrades)
        self.current_damage = damage    # Current damage per shot
        self.current_speed = 1000.0 / attack_cooldown if attack_cooldown > 0 else 0  # Shots per second
        self.total_upgrades = 0         # Total number of upgrades applied
        self.total_damage_dealt = 0     # Total damage dealt by this tower

    def update_range_color(self, all_enemies):
        targeted_enemy = self.target_enemy(all_enemies.copy())
        self.range_color = (0, 0, 0, 125)
        self.enemy_in_range = False

        if targeted_enemy:
            self.range_color = TEAL
            self.enemy_in_range = True
            self.attack(targeted_enemy)

    def attack(self, targeted_enemy):
        current_time = pg.time.get_ticks()
        if targeted_enemy and self.enemy_in_range and current_time - self.last_attack_time > self.attack_cooldown:
            self.last_attack_time = current_time
            proj_info = PROJECTILE_TYPES.get(self.projectile_type, PROJECTILE_TYPES["normal"])
            size = proj_info["size"]
            color = proj_info["color"]
            damage = proj_info["damage"] if proj_info["damage"] is not None else self.damage
            speed = proj_info["speed"]
            pierce = proj_info["pierce"] if proj_info["pierce"] is not None else 1
            projectile = Projectile(
                self.rect.centerx - size // 2, self.rect.centery - size // 2,
                targeted_enemy.rect.centerx, targeted_enemy.rect.centery,
                damage, speed, color, pierce, size=size
            )
            self.projectiles.append(projectile)

    def update_projectiles(self, dt, enemies):
        global total_damage_dealt
        projectiles_to_remove = []
        for projectile in self.projectiles:
            projectile.update(dt)
            for enemy in enemies:
                # Only hit enemies not already hit by this projectile
                if projectile.rect.colliderect(enemy.rect) and enemy not in projectile.hit_enemies:
                    # Calculate actual damage done (not more than enemy's current health)
                    actual_damage = min(projectile.damage, enemy.health)
                    total_damage_dealt += actual_damage
                    self.total_damage_dealt += actual_damage
                    enemy.take_damage(projectile.damage)
                    projectile.hit_enemies.add(enemy)
                    projectile.pierce -= 1
                    if projectile.pierce <= 0:
                        projectiles_to_remove.append(projectile)
                    break
            if not screen.get_rect().contains(projectile.rect):
                projectiles_to_remove.append(projectile)

        for projectile in projectiles_to_remove:
            if projectile in self.projectiles:
                self.projectiles.remove(projectile)

    def draw_projectiles(self, screen):
        for projectile in self.projectiles:
            projectile.draw(screen)
      
    def target_enemy(self, all_enemies):
        # Method to select an enemy for targeting based on the tower's targeting option
        targeted_enemy = None
        max_target_index = -1  # Initialize the maximum target index to -1
        max_health = -1  # Initialize the maximum health to -1
        min_health = float('inf')  # Initialize the minimum health to infinity
        min_distance = float('inf')  # Initialize the minimum distance to infinity
        closest_enemy = None  # Initialize the closest enemy to None

        for enemy in all_enemies:
            # Calculate distance between tower and enemy
            distance = math.sqrt((enemy.rect.centerx - self.rect.centerx)**2 + (enemy.rect.centery - self.rect.centery)**2)
            
            # Check if enemy is within tower's range
            if distance <= self.range_radius:
                if self.targeting == "close":
                    # If targeting option is "close", select the closest enemy
                    if distance < min_distance:
                        min_distance = distance
                        closest_enemy = enemy
                elif self.targeting == "first":
                    # If targeting option is "first", select the enemy with the highest target index
                    if enemy.target_index > max_target_index:
                        targeted_enemy = enemy
                        max_target_index = enemy.target_index
                elif self.targeting == "strong":
                    # If targeting option is "strong", select the enemy with the highest health
                    if enemy.health > max_health:
                        max_health = enemy.health
                        targeted_enemy = enemy
                elif self.targeting == "weak":
                    # If targeting option is "weak", select the enemy with the lowest health
                    if enemy.health < min_health:
                        min_health = enemy.health
                        targeted_enemy = enemy

        # Return the closest enemy if targeting mode is "close"
        if self.targeting == "close" and closest_enemy:
            targeted_enemy = closest_enemy
            
        return targeted_enemy

    def draw(self, screen):
        # Method to draw the tower on the screen
        pg.draw.rect(screen, self.color, self.rect)  # Draw the tower rectangle
        self.update_range_color(enemies.copy())  # Update the color of the tower's attack range based on nearby enemies

    def draw_selected(self, screen):
        # Method to draw the tower when it is selected by the player
        if self.selected:
            # Draw the attack range circle with transparency
            draw_ring_with_transparency(screen, (255, 255, 255), (int(self.rect.x + self.rect.width / 2),
                                                       int(self.rect.y + self.rect.height / 2)), self.range_radius - 2, self.range_radius, 2)
            
            pg.draw.rect(screen, self.color, self.rect)  # Draw the tower rectangle
            pg.draw.rect(screen, (255, 255, 255), self.rect, 2)  # Draw the border of the tower rectangle

            # Draw targeting buttons
            close_button.draw(screen, self)
            first_button.draw(screen, self)
            strong_button.draw(screen, self)
            weak_button.draw(screen, self) 

            upgrade_10x_button.draw(screen, self, upgrade_10x)
            damage_button.draw(screen, self, upgrade_10x)
            range_button.draw(screen, self, upgrade_10x)
            speed_button.draw(screen, self, upgrade_10x)

            sell_button.draw(screen, tower)  # Draw button for selling tower
                             
    def upgrade_damage(self):
        # Method to upgrade the damage of the tower
        global currency  # Access the global currency variable
        global total_money_spent  # Access the global total money spent variable
        global total_upgrades  # Access the global total upgrades variable
        if currency >= self.upgrade_cost["damage"]:
            # Check if player has enough currency to upgrade damage
            self.damage += 10  # Increase tower's damage
            currency -= self.upgrade_cost["damage"]  # Deduct upgrade cost from player's currency
            total_money_spent += self.upgrade_cost["damage"]  # Update total money spent
            self.total_money_spent += self.upgrade_cost["damage"]  # Track money spent on this tower
            self.upgrade_count["damage"] += 1  # Increment damage upgrade count
            total_upgrades += 1  # Increment total upgrades count
            self.total_upgrades += 1  # Track upgrades for this tower
            self.current_damage = self.damage  # Update current damage stat
            # Update upgrade cost for the next level
            self.upgrade_cost["damage"] = round(self.upgrade_cost["damage"] * 1.1)  # Increase upgrade cost by 10%

        if self.upgrade_count["damage"] + self.upgrade_count["range"] + self.upgrade_count["speed"] >= 200:
            self.prestige()  # If total upgrades reach 200, trigger prestige upgrade

    def upgrade_range(self):
        # Method to upgrade the range of the tower
        global currency  # Access the global currency variable
        global total_money_spent  # Access the global total money spent variable
        global total_upgrades  # Access the global total upgrades variable
        if currency >= self.upgrade_cost["range"]:
            # Check if player has enough currency to upgrade range
            self.range_radius += 20  # Increase tower's range radius
            currency -= self.upgrade_cost["range"]  # Deduct upgrade cost from player's currency
            total_money_spent += self.upgrade_cost["range"]  # Update total money spent
            self.total_money_spent += self.upgrade_cost["range"]  # Track money spent on this tower
            self.upgrade_count["range"] += 1  # Increment range upgrade count
            total_upgrades += 1  # Increment total upgrades count
            self.total_upgrades += 1  # Track upgrades for this tower
            # No stat for range
            # Update upgrade cost for the next level
            self.upgrade_cost["range"] = round(self.upgrade_cost["range"] * 1.1)  # Increase upgrade cost by 10%

        if self.upgrade_count["damage"] + self.upgrade_count["range"] + self.upgrade_count["speed"] >= 200:
            self.prestige()  # If total upgrades reach 200, trigger prestige upgrade

    def upgrade_speed(self):
        # Method to upgrade the attack speed of the tower
        global currency  # Access the global currency variable
        global total_money_spent  # Access the global total money spent variable
        global total_upgrades  # Access the global total upgrades variable
        if currency >= self.upgrade_cost["speed"]:
            # Check if player has enough currency to upgrade attack speed
            self.attack_cooldown *= 0.95  # Decrease tower's attack cooldown (increase attack speed)
            currency -= self.upgrade_cost["speed"]  # Deduct upgrade cost from player's currency
            total_money_spent += self.upgrade_cost["speed"]  # Update total money spent
            self.total_money_spent += self.upgrade_cost["speed"]  # Track money spent on this tower
            self.upgrade_count["speed"] += 1  # Increment speed upgrade count
            total_upgrades += 1  # Increment total upgrades count
            self.total_upgrades += 1  # Track upgrades for this tower
            self.current_speed = 1000.0 / self.attack_cooldown if self.attack_cooldown > 0 else 0  # Update shots per second
            # Update upgrade cost for the next level
            self.upgrade_cost["speed"] = round(self.upgrade_cost["speed"] * 1.1)  # Increase upgrade cost by 10%

        if self.upgrade_count["damage"] + self.upgrade_count["range"] + self.upgrade_count["speed"] >= 200:
            self.prestige()  # If total upgrades reach 200, trigger prestige upgrade

    def prestige(self):
        # Method to trigger prestige upgrade for the tower
        self.prestige_count += 1  # Increment prestige count
        
        # Reset upgrade counts and upgrade costs
        self.upgrade_count["damage"] = 0
        self.upgrade_count["range"] = 0
        self.upgrade_count["speed"] = 0
        
        self.upgrade_cost["damage"] = 250 * (2**self.prestige_count)
        self.upgrade_cost["range"] = 250 * (2**self.prestige_count)
        self.upgrade_cost["speed"] = 250 * (2**self.prestige_count)
        
        # Increase tower's damage and decrease attack cooldown (increase attack speed)
        self.damage *= 10
        self.attack_cooldown *= 0.5

        # Update statistics after prestige
        self.current_damage = self.damage
        self.current_speed = 1000.0 / self.attack_cooldown if self.attack_cooldown > 0 else 0


    def change_targeting(self, new_targeting):
        # Method to change the targeting strategy of the tower
        self.targeting = new_targeting  # Set the new targeting strategy
  
### Projectile class      
class Projectile:
    def __init__(self, spawn_x, spawn_y, dest_x, dest_y, damage, speed, color, pierce, size=10):
        self.x = spawn_x
        self.y = spawn_y
        self.dest_x = dest_x
        self.dest_y = dest_y
        self.damage = damage
        self.speed = speed
        self.color = color
        # Calculate direction
        dx = dest_x - spawn_x
        dy = dest_y - spawn_y
        distance = math.hypot(dx, dy)
        if distance == 0:
            self.dir_x = 0
            self.dir_y = 0
        else:
            self.dir_x = dx / distance
            self.dir_y = dy / distance
        self.rect = pg.Rect(self.x, self.y, size, size)  # Rect for collision detection and drawing
        self.pierce = pierce
        self.hit_enemies = set()  # Track enemies already hit

    def update(self, dt):
        self.x += self.dir_x * self.speed * dt
        self.y += self.dir_y * self.speed * dt
        self.rect.topleft = (self.x, self.y)

    def draw(self, screen):
        pg.draw.rect(screen, self.color, self.rect)


class MoneyTower:
    def __init__(self, x, y, width, height, color, generation_rate=100, num_generations=10, price=500):
        # Initialize MoneyTower object
        self.rect = pg.Rect(x, y, width, height)  # Create a rectangle representing the tower's location and size
        self.color = color  # Set tower's color
        self.generation_rate = generation_rate  # Set money generation rate per second
        self.num_generations = num_generations  # Number of money generations per round
        self.generations_left = num_generations  # Generations left this round
        self.generation_times = []  # Times (in ms) at which to generate money this round
        self.generation_index = 0  # Which generation is next
        self.price = price  # Set tower's price
        self.last_generation_time = pg.time.get_ticks()  # Record the last time money was generated
        self.selected = False  # Flag to indicate if tower is selected for upgrade
        # Initialize upgrade counts and costs
        self.upgrade_count = {
            "money": 0,  # Money generation upgrade count
            "number": 0  # Number of generations upgrade count
        }
        self.upgrade_cost = {
            "money": 250,  # Money generation upgrade cost
            "number": 250  # Number of generations upgrade cost
        }
        # --- MoneyTower statistics ---
        self.total_money_spent = price  # Total money spent on this money tower (including upgrades)
        self.money_per_drop = generation_rate  # Money earned per drop
        self.drops_per_round = num_generations # Number of drops per round
        self.total_money_generated = 0   # Total money generated by this tower
        self.rounds_until_payoff = math.ceil(max(0, (self.total_money_spent - self.total_money_generated) / (self.drops_per_round * self.money_per_drop)))  # Rounds until payoff statistic

    def update_rounds_until_payoff(self):
        import math
        payoff = self.drops_per_round * self.money_per_drop
        if payoff > 0:
            self.rounds_until_payoff = math.ceil(max(0, (self.total_money_spent - self.total_money_generated) / payoff))
        else:
            self.rounds_until_payoff = 0

    def setup_generations(self, round_start_time, round_end_time):
        # Call this at the start of each round to set up generation times
        self.generations_left = self.num_generations
        self.generation_index = 0
        if self.num_generations <= 0:
            self.generation_times = []
            return
        interval = (round_end_time - round_start_time) / self.num_generations
        self.generation_times = [round_start_time + int(i * interval) for i in range(self.num_generations)]

    def update(self):
        # Generate money only at scheduled times
        if self.generation_index >= len(self.generation_times):
            return 0
        current_time = pg.time.get_ticks()
        if current_time >= self.generation_times[self.generation_index]:
            self.generation_index += 1
            self.generations_left -= 1
            self.total_money_generated += self.generation_rate  # Track total money generated
            self.update_rounds_until_payoff()
            return self.generation_rate
        return 0

    def draw(self, screen):
        # Method to draw the money tower on the screen
        pg.draw.rect(screen, self.color, self.rect)  # Draw the tower rectangle on the screen
        if self.selected:
            pg.draw.rect(screen, PURPLE, self.rect, 4)

    def draw_selected(self, screen):
        # Method to draw upgrade buttons when the tower is selected
        upgrade_10x_button.draw(screen, self, upgrade_10x)
        more_money_button.draw(screen, self, upgrade_10x)  # Draw button for increasing money generation
        number_button.draw(screen, self, upgrade_10x)  # Draw button for increasing number of generations
        # Draw cost and upgrade count for number_button
        upgrade_font = pg.font.Font(None, 24)
        upgrade_text = upgrade_font.render(f"Upgrades: {self.upgrade_count['number']}", True, (255, 255, 255))
        upgrade_text_rect = upgrade_text.get_rect(center=(number_button.rect.center[0], number_button.rect.bottom + 10))
        screen.blit(upgrade_text, upgrade_text_rect)
        cost_font = pg.font.Font(None, 20)
        if upgrade_10x:
            base_cost = self.upgrade_cost['number']
            total_cost = 0
            for i in range(10):
                total_cost += round(base_cost * (1.1 ** i))
            cost_text = cost_font.render(f"Cost: {total_cost}", True, (255, 255, 255))
        else:
            cost_text = cost_font.render(f"Cost: {self.upgrade_cost['number']}", True, (255, 255, 255))
        cost_text_rect = cost_text.get_rect(center=(number_button.rect.center[0], number_button.rect.bottom + 30))
        screen.blit(cost_text, cost_text_rect)
        sell_button.draw(screen, self)  # Draw button for selling money tower


    def upgrade_money(self, upgrade_10x=False):
        times = 10 if upgrade_10x else 1
        global currency, total_money_spent, total_upgrades
        for _ in range(times):
            if currency >= self.upgrade_cost["money"]:
                self.generation_rate += 5
                currency -= self.upgrade_cost["money"]
                total_money_spent += self.upgrade_cost["money"]
                self.total_money_spent += self.upgrade_cost["money"]  # Track money spent on this tower
                self.upgrade_count["money"] += 1
                total_upgrades += 1
                self.money_per_drop = self.generation_rate  # Update stat
                self.upgrade_cost["money"] = round(self.upgrade_cost["money"] * 1.05)
                self.update_rounds_until_payoff()
            else:
                break

    def upgrade_number(self, upgrade_10x=False):
        times = 10 if upgrade_10x else 1
        global currency, total_money_spent, total_upgrades
        for _ in range(times):
            if currency >= self.upgrade_cost["number"]:
                self.num_generations += 1
                currency -= self.upgrade_cost["number"]
                total_money_spent += self.upgrade_cost["number"]
                self.total_money_spent += self.upgrade_cost["number"]  # Track money spent on this tower
                self.upgrade_count["number"] += 1
                total_upgrades += 1
                self.drops_per_round = self.num_generations  # Update stat
                self.upgrade_cost["number"] = round(self.upgrade_cost["number"] * 1.05)
                self.update_rounds_until_payoff()
            else:
                break
            
            
class MoneyText:
    def __init__(self, amount, x, y):
        # Initialize MoneyText object
        self.amount = amount  # Amount of money displayed by the text
        self.x = x  # X-coordinate of the text
        self.y = y  # Y-coordinate of the text
        self.font = pg.font.Font(None, 24)  # Font for rendering the text
        # Create the text image with the amount rendered on it
        self.image = self.font.render(f"+{self.amount}", True, (255, 255, 255))
        # Get the rectangle bounding the text image and center it at (x, y)
        self.rect = self.image.get_rect(center=(self.x, self.y))
        self.alpha = 255  # Initial alpha value for transparency
        self.timer = 0  # Timer to control the duration of the text

    def update(self, dt):
        # Update method to handle the text animation
        self.timer += dt  # Increment the timer by the time since the last update
        self.rect.y -= 1  # Move the text upwards
        if self.timer >= 1000:  # Check if one second has passed
            self.alpha -= 5  # Decrease alpha value to make the text fade out
            if self.alpha <= 0:  # Check if alpha value has reached or gone below 0
                return True  # Signal to remove the text from the screen
        return False  # Return False to keep the text on the screen

    def draw(self, screen):
        # Method to draw the text on the screen
        self.image.set_alpha(self.alpha)  # Set the alpha value for transparency
        screen.blit(self.image, self.rect)  # Blit the text image onto the screen at the specified position

    
class Button:
    def __init__(self, x, y, width, height, color, text, action, upgrade_type):
        # Initialize Button object
        self.rect = pg.Rect(x, y, width, height)  # Define the rectangular area of the button
        self.color = color  # Color of the button
        self.text = text  # Text displayed on the button
        self.action = action  # Action associated with the button (e.g., "upgrade")
        self.upgrade_type = upgrade_type  # Type of upgrade associated with the button

    def draw(self, screen, tower=None, upgrade_10x=False):
        button_color = self.color
        if self.action == "toggle_10x" and upgrade_10x:
            button_color = GREEN
        elif self.action == "toggle_10x":
            button_color = DARKGREY
        pg.draw.rect(screen, button_color, self.rect)
        # Font size
        if self.text == "Auto":
            font = pg.font.Font(None, 20)
        elif self.text == "10x":
            font = pg.font.Font(None, 28)
        else:
            font = pg.font.Font(None, 36)
        # Prefix 10x if needed
        display_text = self.text
        if upgrade_10x and self.action == "upgrade":
            display_text = "10x " + self.text
        text = font.render(display_text, True, (255, 255, 255))
        text_rect = text.get_rect(center=self.rect.center)
        screen.blit(text, text_rect)
        # Show cost for 10 upgrades if 10x is on
        if tower and (self.action == "upgrade" or self.action == "more_money" or self.action == "faster_money"):
            upgrade_font = pg.font.Font(None, 24)
            upgrade_text = upgrade_font.render(f"Upgrades: {tower.upgrade_count[self.upgrade_type]}", True, (255, 255, 255))
            upgrade_text_rect = upgrade_text.get_rect(center=(self.rect.center[0], self.rect.bottom + 10))
            screen.blit(upgrade_text, upgrade_text_rect)
            cost_font = pg.font.Font(None, 20)
            if upgrade_10x:
                base_cost = tower.upgrade_cost[self.upgrade_type]
                total_cost = 0
                for i in range(10):
                    total_cost += round(base_cost * (1.1 ** i))
                cost_text = cost_font.render(f"Cost: {total_cost}", True, (255, 255, 255))
            else:
                cost_text = cost_font.render(f"Cost: {tower.upgrade_cost[self.upgrade_type]}", True, (255, 255, 255))
            cost_text_rect = cost_text.get_rect(center=(self.rect.center[0], self.rect.bottom + 30))
            screen.blit(cost_text, cost_text_rect)

    def upgrade(self, tower, upgrade_10x=False):
        if self.upgrade_type == "damage":
            for _ in range(10 if upgrade_10x else 1):
                tower.upgrade_damage()
        elif self.upgrade_type == "range":
            for _ in range(10 if upgrade_10x else 1):
                tower.upgrade_range()
        elif self.upgrade_type == "speed":
            for _ in range(10 if upgrade_10x else 1):
                tower.upgrade_speed()

    # Create upgrade buttons


# Update all button x values to match new game_width
damage_button = Button(1045, 50, 160, 40, GREEN, "Damage", "upgrade", "damage")
range_button = Button(1045, 150, 160, 40, PURPLE, "Range", "upgrade", "range")
speed_button = Button(1045, 250, 160, 40, BLUE, "Speed", "upgrade", "speed")

# Create targeting buttons
close_button = Button(1045, 400, 160, 40, TEAL, "Close", "close", "close")
first_button = Button(1045, 450, 160, 40, TEAL, "First", "first", "first")
strong_button = Button(1045, 500, 160, 40, TEAL, "Strong", "strong", "strong")
weak_button = Button(1045, 550, 160, 40, TEAL, "Weak", "weak", "weak")

# Create sell button
sell_button = Button(1045, 600, 160, 40, RED, "Sell", "sell", "sell")

# Create autoplay button
auto_button = Button(950, 700, 40, 40, DARKGREY, "Auto", "auto", "auto")

# Create more money button
more_money_button = Button(1045, 50, 160, 40, GOLD, "Cash Per Drop", "more_money", "money")

# Create faster money button
number_button = Button(1045, 200, 160, 40, GOLD, "Number of Drops", "money_number", "number")

# Create 10x button
upgrade_10x_button = Button(1045, 335, 160, 30, DARKGREY, "10x", "toggle_10x", "10x")

# Create exit tower placement button (appears only when tower_placement_mode is active)
exit_placement_button = Button(1020, 500, 210, 100, RED, "Exit", "exit_placement", "exit")

### Funtions and procedures

def autoplayfunc(button):
    global autoplay
    if autoplay == True:
        # If autoplay is currently enabled, disable it
        return False
    elif autoplay == False:
        # If autoplay is currently disabled, enable it
        return True
    

def display_wave():
    # Function to display the current wave number on the screen
    font = pg.font.Font(None, 36)
    text = font.render(f"Wave: {current_wave}", True, (255, 255, 255))  # Render text with wave number
    screen.blit(text, (game_width - 150, 10))  # Display text on the screen


def display_currency():
    # Function to display the current currency amount on the screen
    font = pg.font.Font(None, 36)
    text = font.render(f"Currency: {currency}", True, (255, 255, 255))  # Render text with currency amount
    screen.blit(text, (10, 10))  # Display text on the screen

    
def can_place_tower(x, y):
    # Function to check if a tower can be placed at the specified coordinates
    new_tower_rect = pg.Rect(x - tower_width / 2, y - tower_height / 2, tower_width, tower_height)
    for existing_tower in towers+money_towers:
        if new_tower_rect.colliderect(existing_tower.rect):
            return False
        
    # Check if the coordinates are within the playable area
    if x > game_width - 570 and y > game_height - 70:
        return False
    if x > game_width - 520 or x < 20 or y < 20 or y > game_height - 20:
        return False
    return True


def deduct_life(damage):
    # Function to deduct life points from the player
    global lives
    lives -= damage
    

def display_lives():
    # Function to display the remaining life points on the screen
    font = pg.font.Font(None, 36)
    text = font.render(f"Lives: {lives}", True, WHITE)  # Render text with remaining life points
    screen.blit(text, (10, 50))  # Display text on the screen


def sell_tower(tower, typet):
    # Function to sell a tower and add currency to the player's balance
    global currency
    # Give back half of the total money spent on the tower (including upgrades)
    if hasattr(tower, 'total_money_spent'):
        currency += int(tower.total_money_spent // 2)
    else:
        currency += tower.price // 2
    if typet == "money_tower":
        money_towers.remove(tower)  # Remove the money tower from the list of money towers
        selected_money_tower = None  # Deselect the tower if it was selected
    elif typet == "tower":
        towers.remove(tower)  # Remove the tower from the list of towers
        selected_tower = None  # Deselect the tower if it was selected


def generate_new_wave(new_wave_health):
    # Function to generate a new wave of enemies with increasing difficulty
    global spawn_time
    global health_addition
    global enemies_remaining
    
    health_remaining = new_wave_health  # Set the initial health remaining for the wave
    
    # Loop until there's no health remaining to spawn enemies
    while health_remaining > 0:
        # Select a random enemy type
        enemy_type = random.choice(list(ENEMY_TYPES.keys()))
        enemy_properties = ENEMY_TYPES.get(enemy_type, {})  # Get properties of the selected enemy type
        
        # Check if the selected enemy's health is less than or equal to the health remaining
        if enemy_properties and enemy_properties["base_health"] <= health_remaining:
            # Create an enemy instance and add it to the enemy queue
            color = enemy_properties.get("color", RED)
            base_health = enemy_properties.get("base_health", 100) + health_addition
            base_worth = enemy_properties.get("base_worth", 50)
            speed = enemy_properties.get("speed", 1)
            damage = enemy_properties.get("damage", 1)
            enemy = Enemy(path[0][0], path[0][1], 20, 20, color, list(path), base_health=base_health, base_worth=base_worth, speed=speed, damage=damage)
            enemy_queue.append(enemy)
            enemies_remaining += 1  # Increment the count of enemies remaining
            
            # Deduct the enemy's health from the health remaining
            health_remaining -= enemy_properties.get("base_health", 100)
    
    # Increase the health addition for the next wave and adjust spawn time
    health_addition *= 2
    new_wave_health += 100000    
    if spawn_time > 50:
        spawn_time -= 1  # Reduce the spawn time to increase the speed of enemy spawning


def next_wave():
    # Function to initiate the next wave of enemies
    global wave, current_wave_index, ENEMY_TYPES, enemies_remaining, current_wave
    
    # At the start of each wave, set up money tower generations
    round_start_time = pg.time.get_ticks()
    # Calculate number of enemies in this wave
    if current_wave_index < len(waves):
        wave_def = waves[current_wave_index]
        num_enemies = sum(enemy_info["count"] for enemy_info in wave_def["enemies"])
        if num_enemies > 0:
            round_end_time = round_start_time + spawn_time * (num_enemies - 1)
        else:
            round_end_time = round_start_time + 10000
            print("No enemies defined for this wave, using default round end time of 10 seconds.")
        for money_tower in money_towers:
            money_tower.setup_generations(round_start_time, round_end_time)
    else:
        # For generated waves, first generate the wave to fill enemy_queue, then count
        prev_enemy_count = len(enemy_queue)
        generate_new_wave(new_wave_health)
        new_enemy_count = len(enemy_queue)
        num_enemies = new_enemy_count - prev_enemy_count
        if num_enemies > 0:
            round_end_time = round_start_time + spawn_time * (num_enemies - 1)
        else:
            round_end_time = round_start_time + 10000
            print("No enemies defined for this wave, using default round end time of 10 seconds.")
        for money_tower in money_towers:
            money_tower.setup_generations(round_start_time, round_end_time)
        current_wave_index += 1
        current_wave += 1
        return  # Skip the rest of the function for generated waves

    # Check if there are more waves defined
    if current_wave_index < len(waves):
        # Get the wave definition
        wave = waves[current_wave_index]
        
        # Spawn enemies based on the wave definition
        for enemy_info in wave["enemies"]:
            enemy_type = enemy_info["type"]
            enemy_count = enemy_info["count"]
            enemy_properties = ENEMY_TYPES.get(enemy_type, {})
            
            # If the enemy type is defined, spawn enemies
            if enemy_properties:
                color = enemy_properties.get("color", RED)
                base_health = enemy_properties.get("base_health", 100)
                base_worth = enemy_properties.get("base_worth", 50)
                speed = enemy_properties.get("speed", 1)
                damage = enemy_properties.get("damage", 1)
                enemies_to_spawn = [Enemy(path[0][0], path[0][1], 20, 20, color, list(path), base_health=base_health, base_worth=base_worth, speed=speed, damage=damage) for _ in range(enemy_count)]
                enemy_queue.extend(enemies_to_spawn)
                enemies_remaining += enemy_count  # Increment the count of enemies remaining
        
        # Move to the next wave
        current_wave_index += 1
        current_wave += 1
        
    # If there are no more waves defined, generate a new wave
    elif current_wave_index >= len(waves):
        generate_new_wave(new_wave_health)  # Generate a new wave of enemies
        current_wave_index += 1
        current_wave += 1


def save_stats_to_csv(name, current_wave_index, total_money_spent, total_damage_dealt, total_towers_placed, total_upgrades, map_):
    # Function to save game statistics to a CSV file
    with open('stats.csv', mode='a', newline='') as file:
        writer = csv.writer(file)
        # Write statistics to the CSV file
        writer.writerow([name, current_wave_index, total_money_spent, total_damage_dealt, total_towers_placed, total_upgrades, map_])


def draw_text(text, font, color, surface, x, y):
    # Function to draw text on the screen
    text_obj = font.render(text, True, color)
    text_rect = text_obj.get_rect(center=(x, y))
    surface.blit(text_obj, text_rect)

# Function to display the leaderboard
def display_leaderboard(leaderboard_data, last_clicked):
    # Fill the screen with black color
    screen.fill(BLACK)
    
    # Display "Back" button
    font_back = pg.font.Font(None, 30)
    pg.draw.rect(screen, GREEN, back_button_rect)
    draw_text("Back", font_back, BLACK, screen, 100, 75)
    
    # Display leaderboard title
    font_title = pg.font.Font(None, 72)
    draw_text("Leaderboard", font_title, WHITE, screen, SCREEN_WIDTH // 2, 150)

    # Display column headers and buttons
    font_header = pg.font.Font(None, 30)
    columns = ['Name', 'Wave Reached', 'Total Money Spent', 'Total Damage Dealt', 'Towers Placed', 'Total Upgrades']
    button_rects = []
    for i, column in enumerate(columns):
        # Highlight the column that was last clicked
        color = GREEN if i == (last_clicked + 1) % len(columns) else WHITE
        draw_text(column, font_header, color, screen, 150 + i * 225, 300)
        if column != 'Name':  # Skip creating a button for the 'Name' column
            button_rects.append(pg.Rect(50 + i * 225, 200, 200, 50))
            pg.draw.rect(screen, WHITE, button_rects[i-1], 2)

    # Display leaderboard data
    font_data = pg.font.Font(None, 36)
    data_y = 400
    for entry in leaderboard_data:
        # Display each entry's data
        draw_text(entry['Name'], font_data, WHITE, screen, 150, data_y)
        draw_text(entry['Wave Reached'], font_data, WHITE, screen, 375, data_y)
        draw_text(entry['Total Money Spent'], font_data, WHITE, screen, 600, data_y)
        draw_text(entry['Total Damage Dealt'], font_data, WHITE, screen, 825, data_y)
        draw_text(entry['Towers Placed'], font_data, WHITE, screen, 1050, data_y)
        draw_text(entry['Total Upgrades'], font_data, WHITE, screen, 1275, data_y)
        data_y += 60

    pg.display.flip()

# Function to load leaderboard data from CSV
def load_leaderboard_data(filename, map_chosen):
    leaderboard_data = []
    with open(filename, newline='') as file:
        reader = csv.DictReader(file)
        for row in reader:
            # Filter out entries based on chosen map
            if row['Map'] == map_chosen:
                leaderboard_data.append(row)
    return leaderboard_data

# Function to draw a ring shape with transparency
def draw_ring_with_transparency(surface, color, center, inner_radius, outer_radius, thickness):
    # Create a temporary surface with per-pixel alpha
    temp_surface = pg.Surface(surface.get_size(), pg.SRCALPHA)

    # Draw the outer circle
    pg.draw.circle(temp_surface, color, center, outer_radius, thickness)

    # Draw the inner circle with transparency
    pg.draw.circle(temp_surface, (0, 0, 0, 100), center, inner_radius)

    # Blit the temporary surface onto the main surface
    surface.blit(temp_surface, (0, 0))


def reset_game_state():
    global current_wave_index, new_wave_health, wave, enemies_remaining
    global selected_tower, selected_money_tower
    global towers, money_towers, money_texts, enemies, enemy_queue
    global spawn_time, last_spawn_time
    global lives, currency, current_wave, health_addition
    global current_targeting
    global total_money_spent, total_damage_dealt, total_upgrades, total_towers_placed
    global autoplay, tower_placement_mode

    current_wave_index = 0
    new_wave_health = 1000000
    wave = 0
    enemies_remaining = 0
    selected_tower = None
    selected_money_tower = None
    towers = []
    money_towers = []
    money_texts = []
    enemies = []
    enemy_queue = deque()
    spawn_time = 500
    try:
        last_spawn_time = pg.time.get_ticks()
    except:
        last_spawn_time = 0  # If pygame not initialized yet
    lives = 10
    currency = 500
    current_wave = 0
    health_addition = 100
    current_targeting = "first"
    total_money_spent = 0
    total_damage_dealt = 0
    total_upgrades = 0
    total_towers_placed = 0
    autoplay = False
    tower_placement_mode = False
    
# Display stats for selected tower or money tower in the rightmost 250px
def display_selected_stats(selected_tower, selected_money_tower):
    stats_x = game_width - 250
    stats_y = 50
    stats_width = 240
    # Draw background panel
    pg.draw.rect(screen, (30, 30, 30), (stats_x, 0, 250, game_height))
    font_title = pg.font.Font(None, 36)
    font = pg.font.Font(None, 28)
    y = stats_y
    if selected_tower:
        draw_text("Tower Stats", font_title, WHITE, screen, stats_x + stats_width // 2, y)
        y += 40
        # Stat: Total Money Spent
        draw_text("Total Money Spent", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 28
        draw_text(f"{selected_tower.total_money_spent}", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 35
        # Stat: Current Damage
        draw_text("Current Damage", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 28
        draw_text(f"{selected_tower.current_damage}", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 35
        # Stat: Shots/sec
        draw_text("Shots/sec", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 28
        draw_text(f"{selected_tower.current_speed:.2f}", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 35
        # Stat: Total Upgrades
        draw_text("Total Upgrades", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 28
        draw_text(f"{selected_tower.total_upgrades}", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 35
        # Stat: Total Damage Dealt
        draw_text("Total Damage Dealt", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 28
        draw_text(f"{selected_tower.total_damage_dealt}", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 35
    elif selected_money_tower:
        draw_text("Money Tower Stats", font_title, WHITE, screen, stats_x + stats_width // 2, y)
        y += 40
        # Stat: Total Money Spent
        draw_text("Total Money Spent", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 28
        draw_text(f"{selected_money_tower.total_money_spent}", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 35
        # Stat: Money/Drop
        draw_text("Money/Drop", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 28
        draw_text(f"{selected_money_tower.money_per_drop}", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 35
        # Stat: Drops/Round
        draw_text("Drops/Round", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 28
        draw_text(f"{selected_money_tower.drops_per_round}", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 35
        # Stat: Total Money Generated
        draw_text("Total Money Generated", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 28
        draw_text(f"{selected_money_tower.total_money_generated}", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 35
        # Stat: Rounds Until Payoff
        draw_text("Rounds Until Payoff", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 28
        draw_text(f"{selected_money_tower.rounds_until_payoff}", font, WHITE, screen, stats_x + stats_width // 2, y)
        y += 35
    





#     ##   ##   #   # #   #   #     ###   ###  ####                                 
#     # # # #  # #  # ##  #   #    #   # #   # #   #                              
#     #  #  #  ###  # # # #   #    #   # #   # ####                      
#     #     # #   # # #  ##   #    #   # #   # #                 
#     #     # #   # # #   #   ####  ###   ###  #                   




#if __name__ == "__main__":
    #initialize_game()
    
    ### MAIN GAME LOOP
    #print("About to enter main game loop")
    #print(f"game_running status: {game_running}")
if __name__ == "__main__":
    initialize_game()
    
    ### MAIN GAME LOOP
    #print("About to enter main game loop")
    #print(f"game_running status: {game_running}")
    while game_running:
            
            
        ### MAIN MENU SCREEN
        if main == True:
            #print(f"MAIN LOOP: Entering MAIN MENU (main={main}, game={game}, gameover={gameover})")
            # Reset game state variables
            reset_game_state()            
            # Set main screen dimensions
            screen_MAIN = pg.display.set_mode((width, height))
            pg.display.set_caption("Main Menu")

            # Fonts
            font = pg.font.SysFont(None, 40)

            running = True

            while running:
                # Event handling
                for event in pg.event.get():
                    if event.type == pg.QUIT:
                        # Quit game if close button clicked
                        pg.quit()
                        sys.exit()
                    elif event.type == pg.MOUSEBUTTONDOWN:
                        mouse_pos = event.pos
                        if width/2-100 <= mouse_pos[0] <= width/2+100 and height/2-50 <= mouse_pos[1] <= height/2:
                            # Transition to level select screen if "Play Game" button clicked
                            main = False
                            name = False
                            level_select_game = True
                            game = False
                            running = False
                        elif width/2-100 <= mouse_pos[0] <= width/2+100 and height/2+50 <= mouse_pos[1] <= height/2+100:
                            # Transition to leaderboard screen if "Leaderboard" button clicked
                            main = False
                            level_select_leaderboard = True
                            leaderboard = False
                            running = False

                # Drawing
                screen_MAIN.fill(BLACK)
                draw_text("Main Menu", font, WHITE, screen_MAIN, width // 2, height // 2 - 100)

                # Draw buttons
                main_menu_button = pg.Rect(width/2-100, height/2-50, 200, 50)
                leaderboard_button = pg.Rect(width/2-100, height/2+50, 200, 50)
                pg.draw.rect(screen_MAIN, WHITE, main_menu_button)
                pg.draw.rect(screen_MAIN, WHITE, leaderboard_button)
                draw_text("Play Game", font, BLACK, screen_MAIN, width // 2, height/2-25)
                draw_text("Leaderboard", font, BLACK, screen_MAIN, width // 2, height/2+75)

                pg.display.update()
                
            ### LEADERBOARD SCREEN
        elif leaderboard == True:
            # Set screen dimensions
            SCREEN_WIDTH = 1500
            SCREEN_HEIGHT = 900
            screen = pg.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
            pg.display.set_caption("Leaderboard")

            # Define "Back" button rectangle
            back_button_rect = pg.Rect(50, 50, 100, 50)

            # Load leaderboard data from CSV file
            leaderboard_data = load_leaderboard_data('stats.csv', map_chosen)
            last_clicked = 0  # Index of the last clicked button
            display_leaderboard(leaderboard_data, last_clicked)

            # Define button rectangles for column headers
            columns = ['Name', 'Wave Reached', 'Total Money Spent', 'Total Damage Dealt', 'Towers Placed', 'Total Upgrades']
            button_rects = [pg.Rect(50 + i * 225, 200, 200, 50) for i in range(1, len(columns))]

            running = True
            
            while running:
                for event in pg.event.get():
                    if event.type == pg.QUIT:
                        # Quit the program if the window is closed
                        running = False
                        pg.quit()
                        sys.exit()
                    elif event.type == pg.MOUSEBUTTONDOWN:
                        # Handle mouse click events
                        mouse_pos = pg.mouse.get_pos()
                        if back_button_rect.collidepoint(mouse_pos):
                            # Transition back to the main menu screen if "Back" button is clicked
                            leaderboard = False
                            running = False
                            main = True
                        for i, rect in enumerate(button_rects):
                            if rect.collidepoint(mouse_pos):
                                # If a column header button is clicked, sort the leaderboard data based on that column
                                last_clicked = i  # Update the last clicked button index
                                column = columns[(last_clicked + 1) % len(columns)]
                                leaderboard_data.sort(key=lambda x: int(x[column]), reverse=True)
                                # Display the updated leaderboard
                                display_leaderboard(leaderboard_data[:5], last_clicked)
    
        ### LEVEL SELECT SCREEN FOR GAME
        elif level_select_game == True:
            
            # Set the window title
            pg.display.set_caption("Level Select")
            
            # Handle Pygame events
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    # Quit the program if the window is closed
                    game_running = False
                    pg.quit()
                    sys.exit()
                elif event.type == pg.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        # Check which map rectangle was clicked
                        for i, rect in enumerate(map_rects):
                            if rect.collidepoint(event.pos):
                                # Set the chosen map and transition to the name input screen
                                map_chosen = f"map{i + 1}"
                                running = False
                                level_select_game = False
                                name = True
                                # Define map and path based on the chosen map
                                if map_chosen == "map1":
                                    map_ = map_1
                                    path = [
                                        (0, 362),
                                        (238, 362),
                                        (238, 38),
                                        (388, 38),
                                        (388, 713),
                                        (538, 713),
                                        (538, 38),
                                        (688, 38),
                                        (688, 713),
                                        (838, 713),
                                        (838, 362),
                                        (1000, 362)
                                    ]                            
                                elif map_chosen == "map2":
                                    map_ = map_2
                                    path = [
                                        (0, 365),
                                        (213, 365),
                                        (213, 715),
                                        (413, 715),
                                        (413, 40),
                                        (613, 40),
                                        (613, 715),
                                        (813, 715),
                                        (813, 40),
                                        (963, 40),
                                        (963, 215),
                                        (62, 215),
                                        (62, 613),
                                        (1000, 613)
                                    ]                            
                                elif map_chosen == "map3":
                                    map_ = map_3
                                    path = [
                                        (0, 363),
                                        (138, 363),
                                        (138, 590),
                                        (713, 578),
                                        (688, 390),
                                        (538, 390),
                                        (538, 590),
                                        (865, 578),
                                        (840, 265),
                                        (411, 265),
                                        (411, 590),
                                        (963, 578),
                                        (938, 113),
                                        (238, 113),
                                        (238, 750)
                                    ]

            # Clear the screen
            screen.fill(BLACK)
            
            # Render text for level select at the top
            text = FONT.render("Level Select", True, WHITE)
            text_rect = text.get_rect(center=(width // 2, 50))
            screen.blit(text, text_rect)
            
            # Draw map selection rectangles
            for i, rect in enumerate(map_rects):
                pg.draw.rect(screen, GREY, rect)
                text = FONT.render("Map", True, BLACK)
                text_rect = text.get_rect(center=rect.center)
                screen.blit(text, text_rect)
                
                # Overlay map preview images on the first three buttons
                if i == 0:
                    screen.blit(map_1_preview, (rect.x, rect.y))
                elif i == 1:
                    screen.blit(map_2_preview, (rect.x, rect.y))
                elif i == 2:
                    screen.blit(map_3_preview, (rect.x, rect.y))
            
            # Update the display
            pg.display.flip()
            
            ### LEVEL SELECT SCREEN FOR LEADERBOARD
        elif level_select_leaderboard == True:
            
            # Set the window title
            pg.display.set_caption("Level Select")

            # Handle Pygame events
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    # Quit the program if the window is closed
                    game_running = False
                    pg.quit()
                    sys.exit()
                elif event.type == pg.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        # Check which map rectangle was clicked
                        for i, rect in enumerate(map_rects):
                            if rect.collidepoint(event.pos):
                                # Set the chosen map and transition to the leaderboard screen
                                map_chosen = f"map{i + 1}"
                                running = False
                                level_select_leaderboard = False
                                leaderboard = True

            # Clear the screen
            screen.fill(BLACK)
            
            # Render text for level select at the top
            text = FONT.render("Level Select", True, WHITE)
            text_rect = text.get_rect(center=(width // 2, 50))
            screen.blit(text, text_rect)
            
            # Draw map selection rectangles
            for i, rect in enumerate(map_rects):
                pg.draw.rect(screen, GREY, rect)
                text = FONT.render("Map", True, BLACK)
                text_rect = text.get_rect(center=rect.center)
                screen.blit(text, text_rect)
                
                # Overlay map preview images on the first three buttons
                if i == 0:
                    screen.blit(map_1_preview, (rect.x, rect.y))
                elif i == 1:
                    screen.blit(map_2_preview, (rect.x, rect.y))
                elif i == 2:
                    screen.blit(map_3_preview, (rect.x, rect.y))    

            

            # Update the display
            pg.display.flip()

            ### NAME ENTERING SCREEN
        elif name == True:
            # Check if we're in AI training mode
            if globals().get('AI_TRAINING_MODE', False):
                # Skip name input during AI training
                user_input = "AI"
                name = False
                game = True
                start_time = pg.time.get_ticks()
            else:
                # Normal name input for human players
                # Set screen dimensions and window title
                screen = pg.display.set_mode((width, height))
                pg.display.set_caption("Enter Your Name")

                # Define colors
                BLACK = (0, 0, 0)
                WHITE = (255, 255, 255)

                # Define font
                font = pg.font.Font(None, 36)

                # Initialize variables for user input
                user_input = ""
                input_active = True

                # Main loop for handling user input
                while input_active:
                    for event in pg.event.get():
                        if event.type == pg.QUIT:
                            # Quit the program if the window is closed
                            pg.quit()
                            sys.exit()
                        elif event.type == pg.KEYDOWN:
                            if event.key == pg.K_RETURN:
                                # End name input and transition to the game
                                input_active = False
                                name = False
                                game = True
                                start_time = pg.time.get_ticks()
                            elif event.key == pg.K_BACKSPACE:
                                # Delete the last character if backspace is pressed
                                user_input = user_input[:-1]
                            else:
                                # Append the typed character to the user input string
                                user_input += event.unicode
                    
                    # Clear the screen
                    screen.fill(BLACK)
                    
                    # Render text prompting for name entry
                    draw_text("Enter Your Name:", font, WHITE, screen, width // 2, height // 2 - 50)
                    
                    # Draw the input box
                    pg.draw.rect(screen, WHITE, (width // 2 - 150 - (len(user_input)*5), height // 2, 300+(len(user_input)*10), 40))
                    
                    # Render the user input text
                    draw_text(user_input, font, BLACK, screen, width // 2, height // 2 +20)
                    
                    # Update the display
                    pg.display.flip()

                # Store the entered name
                name = user_input
            
            ### MAIN GAME SCREEN
        elif game == True:
            #print(f"MAIN LOOP: In GAME section (main={main}, game={game}, gameover={gameover}, lives={lives})")
            # Set the screen to a smaller size for the game
            if not game_screen_initialised:
                screen = pg.display.set_mode((game_width, game_height))
                pg.display.set_caption("Tower Defense Game")
                game_screen_initialised = True

            # Limit frame rate to 30 FPS
            clock.tick(30)
            
            # Calculate time passed since last frame (delta time)
            current_time = pg.time.get_ticks()
            dt = (current_time - start_time)
            start_time = current_time
            
            # Clear the screen
            screen.fill(BLACK)
            
            # Draw the map background
            screen.blit(map_, (0, 0))
            
            # Event handling (key presses, mouse clicks, etc.)
            for event in pg.event.get():
                # Check if the user wants to quit the game
                if event.type == pg.QUIT:
                    game_running = False
                    pg.quit()
                    sys.exit()

                # Check for mouse being clicked
                elif event.type == pg.MOUSEBUTTONDOWN:
                    # Check if the left mouse button is pressed
                    if event.button == 1:
                        # If in tower placement mode, try to place tower at cursor
                        if tower_placement_mode:
                            # First check if the exit placement button was clicked
                            if exit_placement_button.rect.collidepoint(event.pos):
                                tower_placement_mode = False
                                break  # Exit placement mode and prevent other click logic
                                
                            mouse_x, mouse_y = pg.mouse.get_pos()
                            if can_place_tower(mouse_x, mouse_y):
                                # Place the selected tower type
                                total_towers_placed += 1
                                if tower_to_place_type == "m":
                                    if currency >= tower_to_place_price:
                                        currency -= tower_to_place_price
                                        total_money_spent += tower_to_place_price
                                        money_towers.append(MoneyTower(
                                            mouse_x - tower_width // 2, mouse_y - tower_height // 2,
                                            tower_width, tower_height,
                                            tower_to_place_color,
                                            generation_rate=tower_to_place_generation_rate,
                                            num_generations=tower_to_place_num_generations,
                                            price=tower_to_place_price
                                        ))
                                        tower_placement_mode = False
                                else:
                                    if currency >= tower_to_place_price:
                                        currency -= tower_to_place_price
                                        total_money_spent += tower_to_place_price
                                        towers.append(Tower(
                                            mouse_x - tower_width // 2, mouse_y - tower_height // 2,
                                            tower_width, tower_height,
                                            tower_to_place_color,
                                            tower_to_place_range,
                                            damage=tower_to_place_damage,
                                            attack_cooldown=tower_to_place_cooldown,
                                            price=tower_to_place_price,
                                            projectile_type=tower_to_place_projectile
                                        ))
                                        tower_placement_mode = False
                            break  # Prevent other click logic when placing tower
                        # Check if the mouse is pressed in the first 1000 x 750 area
                        if event.pos[0] < game_width-500 and event.pos[1] < game_height:
                            selected_tower = None
                            selected_money_tower = None
                            # Deselect all towers
                            for tower in towers:
                                tower.selected = False
                            # Check if a tower is clicked and handle button presses
                            for tower in towers:
                                if tower.rect.collidepoint(event.pos):
                                    tower.selected = True
                                    selected_tower = tower
                                    
                            # Check if the autoplay button is clicked
                            if auto_button.rect.collidepoint(event.pos):
                                autoplay = autoplayfunc(auto_button)
                                
                            # Check if a money tower is selected and handle upgrade button presses
                            for money_tower in money_towers:
                                money_tower.selected = False
                            for money_tower in money_towers:
                                if money_tower.rect.collidepoint(event.pos):
                                    money_tower.selected = True
                                    selected_money_tower = money_tower
                                    
                        # Check if a sidebar tower button was clicked
                        for button in sidebar_tower_buttons:
                            if button["rect"].collidepoint(event.pos) and not selected_money_tower and not selected_tower:
                                if button["price"] <= currency:
                                    tower_placement_mode = True
                                    tower_to_place_type = button["type"]
                                    tower_to_place_color = button["color"]
                                    tower_to_place_price = button["price"]
                                    tower_to_place_range = button["range"]
                                    tower_to_place_damage = button["damage"]
                                    tower_to_place_cooldown = button["cooldown"]
                                    tower_to_place_projectile = button.get("projectile_type", "normal")
                                    # For money towers, set extra variables
                                    if button.get("money_tower", False):
                                        tower_to_place_generation_rate = button["generation_rate"]
                                        tower_to_place_num_generations = button["num_generations"]
                                else:
                                    insufficient_funds_timer = pg.time.get_ticks()
                                

                        for money_tower in money_towers:
                            if money_tower.selected:
                                if upgrade_10x_button.rect.collidepoint(event.pos):
                                    upgrade_10x = not upgrade_10x
                                # Check if upgrade buttons are clicked
                                if more_money_button.rect.collidepoint(event.pos):
                                    money_tower.upgrade_money(upgrade_10x)  # Upgrade money generation rate
                                elif number_button.rect.collidepoint(event.pos):
                                    money_tower.upgrade_number(upgrade_10x)  # Upgrade number of money generations
                                # Check if the sell button is clicked
                                for button in [sell_button]:
                                    if button.rect.collidepoint(event.pos):
                                        sell_tower(money_tower, "money_tower")
                                        selected_tower = None
                                        selected_money_tower = None
                                            
                        # If a tower is selected, handle upgrade and targeting button presses
                        for tower in towers:
                            if tower.selected:
                                if upgrade_10x_button.rect.collidepoint(event.pos):
                                    upgrade_10x = not upgrade_10x

                                for button in [damage_button, range_button, speed_button]:
                                    if button.rect.collidepoint(event.pos):
                                        button.upgrade(tower, upgrade_10x)
                                        
                                # Handle targeting button presses
                                for button in [close_button, first_button, strong_button, weak_button]:
                                    if button.rect.collidepoint(event.pos):
                                        selected_tower.change_targeting(button.action)
                                # Handle tower sell button press
                                for button in [sell_button]:
                                    if button.rect.collidepoint(event.pos):
                                        sell_tower(tower, "tower")
                                        selected_tower = None

                                            
                # Check for any key presses                            
                elif event.type == pg.KEYDOWN:
                    # Space starts next wave
                    if event.key == pg.K_SPACE:
                        if enemies_remaining == 0:
                            next_wave()
                    # Escape exits placement mode
                    elif event.key == pg.K_ESCAPE:
                        if tower_placement_mode:
                            tower_placement_mode = False
                            tower_to_place_type = None
                            tower_to_place_color = None
                            tower_to_place_price = 100
                            tower_to_place_range = 100
                            tower_to_place_damage = 10
                            tower_to_place_cooldown = 1000
                            tower_to_place_projectile = "normal"
                    # Cheat key
                    elif event.key == pg.K_x:
                        currency *= 200
                    # Only allow tower placement for keys in TOWER_TYPES (number keys and 'm')
                    else:
                        key_pressed = event.unicode.lower()
                        if key_pressed in TOWER_TYPES:
                            tower_info = TOWER_TYPES[key_pressed]
                            if currency >= tower_info["price"]:
                                # Enter tower placement mode for this tower
                                tower_placement_mode = True
                                tower_to_place_type = key_pressed
                                tower_to_place_color = tower_info["color"]
                                tower_to_place_price = tower_info["price"]
                                tower_to_place_range = tower_info.get("range", 100)
                                tower_to_place_damage = tower_info.get("damage", 10)
                                tower_to_place_cooldown = tower_info.get("attack_cooldown", 1000)
                                tower_to_place_projectile = tower_info.get("projectile_type", "normal")
                                # For money towers, set extra variables
                                if tower_info.get("money_tower", False):
                                    tower_to_place_generation_rate = tower_info["generation_rate"]
                                    tower_to_place_num_generations = tower_info["num_generations"]
                            else:
                                # Show insufficient funds message
                                insufficient_funds_timer = pg.time.get_ticks()

            # Update money towers
            for money_tower in money_towers:
                if enemies_remaining > 0:
                    # Update money generation for each money tower if enemies are remaining
                    money_generated = money_tower.update()
                    currency += money_generated  # Add the generated money to the currency
                    if money_generated > 0:
                        # Create money text objects for displaying money generated
                        money_texts.append(MoneyText(money_generated, money_tower.rect.centerx, money_tower.rect.centery))

            # Highlight selected money tower and draw buttons for upgrading or selling
            for money_tower in money_towers:
                money_tower.draw(screen)
                if money_tower.selected:
                    money_tower.draw_selected(screen)  # Draw selected money tower

            # Draw towers and their projectiles
            for tower in towers:
                tower.draw(screen)
                tower.draw_projectiles(screen)

            # Colour the targeting buttons appropriately based on the selected tower's targeting
            for button in [close_button, first_button, strong_button, weak_button]:
                if selected_tower and button.action == selected_tower.targeting:
                    button.color = DARKBLUE
                else:
                    button.color = TEAL

            # Automatically start the next wave if autoplay is enabled and no enemies are remaining
            if autoplay and enemies_remaining == 0:
                next_wave()

            # Update projectiles for each tower
            for tower in towers:
                tower.update_projectiles(dt, enemies)

            # Draw selected tower's range and selection buttons for upgrading or selling
            for tower in towers:
                if tower.selected:
                    tower.draw_selected(screen)  # Draw selected tower

            # Display stats panel if a tower or money tower is selected
            if selected_tower or selected_money_tower:
                display_selected_stats(selected_tower, selected_money_tower)
            else:
                # Display sidebar if no tower or money tower is selected
                #screen.blit(sidebar, (1000, 0))  # Display sidebar on the screen

                # Draw tower selection buttons from sidebar_tower_buttons
                for button in sidebar_tower_buttons:
                    pg.draw.rect(screen, button["color"], button["rect"])
                    # Draw price text
                    font = pg.font.Font(None, 24)
                    price_text = font.render(str(button["price"]), True, (255, 255, 255))
                    price_rect = price_text.get_rect(center=(button["rect"].centerx, button["rect"].bottom - 12))
                    screen.blit(price_text, price_rect)
                    # Draw tower type (key) text
                    type_text = font.render(str(button["type"]), True, (0, 0, 0))
                    type_rect = type_text.get_rect(center=(button["rect"].centerx, button["rect"].top + 12))
                    screen.blit(type_text, type_rect)

            # If tower placement mode is active, darken screen and show red text
            if tower_placement_mode:
                overlay = pg.Surface((game_width, game_height), pg.SRCALPHA)
                overlay.fill((0, 0, 0, 120))  # semi-transparent black
                screen.blit(overlay, (0, 0))
                font = pg.font.Font(None, 60)
                placing_text = font.render("Placing Tower", True, (255, 0, 0))
                text_rect = placing_text.get_rect(center=(game_width // 3, 40))
                screen.blit(placing_text, text_rect)

                # Draw the exit placement button
                exit_placement_button.draw(screen)

                # Draw tower preview under cursor
                mouse_x, mouse_y = pg.mouse.get_pos()
                preview_rect = pg.Rect(mouse_x - tower_width // 2, mouse_y - tower_height // 2, tower_width, tower_height)
                # Determine if tower can be placed
                can_place = can_place_tower(mouse_x, mouse_y)
                outline_color = (0, 255, 0) if can_place else (255, 0, 0)
                # Draw tower body (use color of tower to place)
                if tower_to_place_color:
                    pg.draw.rect(screen, tower_to_place_color, preview_rect)
                # Draw outline
                pg.draw.rect(screen, outline_color, preview_rect, 3)

            auto_button.draw(screen)  # Draw autoplay button
            
            # Move and draw enemies
            for enemy in enemies:
                if enemy.target_index < len(enemy.path):
                    # Calculate movement towards the next waypoint
                    target_x, target_y = enemy.path[enemy.target_index]
                    dx = target_x - enemy.rect.x
                    dy = target_y - enemy.rect.y
                    dist = enemy.speed

                    # Normalize the direction vector
                    vector_length = max(abs(dx), abs(dy), 1)  # Ensure the divisor is not zero
                    dx /= vector_length
                    dy /= vector_length

                    # Update the position based on the normalized direction
                    enemy.rect.x += (dx * dist)
                    enemy.rect.y += (dy * dist)

                    # Draw enemy with health bar
                    pg.draw.rect(screen, enemy.color, enemy.rect)

                    # Draw health bar above the enemy
                    max_health = enemy.max_health 
                    health_bar_width = enemy.rect.width * (enemy.health / max_health)  # Adjust based on max health
                    health_bar_height = 5
                    pg.draw.rect(screen, (0, 255, 0), (enemy.rect.x, enemy.rect.y - health_bar_height, health_bar_width, health_bar_height))

                    # Check if the enemy has reached the current waypoint
                    if pg.Rect(target_x - 2, target_y - 2, 4, 4).colliderect(enemy.rect):
                        enemy.target_index += 1  # Move to the next waypoint

                    # Check if the enemy has reached the end of the path
                    if enemy.target_index == len(enemy.path):
                        # Deduct life if enemy reaches the end
                        deduct_life(enemy.damage)
                        enemies.remove(enemy)  # Remove the enemy from the list
                        enemies_remaining -= 1  # Decrement enemies remaining count

                    # Check if the enemy's health is zero
                    elif enemy.health <= 0:
                        enemies.remove(enemy)  # Remove the enemy from the list
                        currency += enemy.worth  # Add enemy worth to currency
                        enemies_remaining -= 1  # Decrement enemies remaining count

                    # Check if the enemy is in range of towers before applying damage
                    for tower in towers:
                        tower_center = pg.Vector2(tower.rect.x + tower.rect.width / 2, tower.rect.y + tower.rect.height / 2)
                        enemy_center = pg.Vector2(enemy.rect.x + enemy.rect.width / 2, enemy.rect.y + enemy.rect.height / 2)

                        distance = tower_center.distance_to(enemy_center)

                        #if distance <= tower.range_radius:  (redundant)
                        #    tower.attack(enemy)  # Execute tower attack logic if enemy is in range

            # Determine the targeted enemy for each tower
            for tower in towers:
                targeted_enemy = tower.target_enemy(enemies.copy())

            # Draw money texts and remove faded out ones
            for money_text in money_texts:
                if money_text.update(dt):  # Update and check if money text has faded out
                    money_texts.remove(money_text)  # Remove the money text if it has faded out
                else:
                    money_text.draw(screen)  # Draw the money text if it's still visible


    #             # Draw a white line between tower and targeted enemy
    #             if targeted_enemy:
    #                 # Draw white line between tower and targeted enemy
    #                 pg.draw.line(screen, (255, 255, 255), (tower.rect.x + tower.rect.width / 2, tower.rect.y + tower.rect.height / 2),
    #                              (targeted_enemy.rect.x + targeted_enemy.rect.width / 2, targeted_enemy.rect.y + targeted_enemy.rect.height / 2), 2)

            # Spawn an enemy from the queue with a time delay
            current_time = pg.time.get_ticks()
            if enemy_queue and current_time - last_spawn_time > spawn_time:
                enemies.append(enemy_queue.popleft())
                last_spawn_time = current_time


            # Draw waypoints (for visualization purposes)
            #for waypoint in path:
            #    pg.draw.circle(screen, (0, 0, 255), waypoint, 5)



            # Update autoplay button color
            if autoplay:
                auto_button.color = GREEN
            else:
                auto_button.color = DARKGREY

            # Display currency, wave, and lives
            display_currency()
            display_wave()
            display_lives()

            if 'insufficient_funds_timer' in locals() and pg.time.get_ticks() - insufficient_funds_timer < 2000:
                font = pg.font.Font(None, 30)
                funds_text = font.render("Insufficient Funds", True, (255, 0, 0))
                funds_rect = funds_text.get_rect(center=(game_width // 3, 40))
                screen.blit(funds_text, funds_rect)

            # Update the display
            pg.display.flip()
            
            # Write game state for AI training communication
            if AI_STATE_WRITER_AVAILABLE:
                lives, gameover = write_game_state(
                    currency=currency,
                    lives=lives,
                    current_wave=current_wave,
                    tower_count=len(towers),
                    tower_placement_mode=tower_placement_mode,
                    gameover=gameover,
                    enemy_count=len(enemies),
                    towers_list=towers
                )

            # Check for game over condition
            if lives <= 0:
                #print(f"GAME OVER TRIGGERED: lives={lives}, setting gameover=True, game=False, main=False")
                gameover = True
                game = False
                main = False
                game_screen_initialised = False  # Reset game screen initialization flag
                # Save player stats to CSV file
                save_stats_to_csv(name, current_wave_index, total_money_spent, total_damage_dealt, total_towers_placed, total_upgrades, map_chosen)
        
            ### GAMEOVER SCREEN
        elif gameover == True:
            #print(f"GAMEOVER SCREEN ENTERED: gameover={gameover}, game={game}, main={main}")

            if not gameover_screen_initialised:
                #print("GAMEOVER SCREEN: Displaying gameover screen...")
                screen = pg.display.set_mode((width, height))
                gameover_screen_initialised = True


            screen.fill(BLACK)  # Fill the screen with black color

            # Display game over message
            font = pg.font.Font(None, 64)
            game_over_text = font.render("Game Over", True, WHITE)
            game_over_rect = game_over_text.get_rect(center=(width // 2, height // 2 - 240))
            screen.blit(game_over_text, game_over_rect)

            # Display stats
            font = pg.font.Font(None, 36)
            
            stat_text = font.render(f"Wave Reached: {current_wave_index}", True, WHITE)
            screen.blit(stat_text, (width // 2 - 125, height // 2 - 160))
            
            stat_text = font.render(f"Total Money Spent: {total_money_spent}", True, WHITE)
            screen.blit(stat_text, (width // 2 - 125, height // 2 - 120))

            stat_text = font.render(f"Total Damage Dealt: {total_damage_dealt}", True, WHITE)
            screen.blit(stat_text, (width // 2 - 125, height // 2 - 80))

            stat_text = font.render(f"Towers Placed: {total_towers_placed}", True, WHITE)
            screen.blit(stat_text, (width // 2 - 125, height // 2 - 40))

            stat_text = font.render(f"Total Upgrades: {total_upgrades}", True, WHITE)
            screen.blit(stat_text, (width // 2 - 125, height // 2))
            
            
            main_menu_button = pg.Rect(600, 600, 300, 50)
            pg.draw.rect(screen, WHITE, main_menu_button)
            draw_text("Main Menu", font, BLACK, screen, 750, 625)

            # Event handling
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    pg.quit()
                    sys.exit()
                elif event.type == pg.MOUSEBUTTONDOWN:
                    mouse_pos = pg.mouse.get_pos()
                    if main_menu_button.collidepoint(mouse_pos):
                        main = True
                        game = False
                        gameover = False
                        lives = 10
                        gameover_screen_initialised = False  # Reset the flag

            # Update the display
            pg.display.flip()


if __name__ == "__main__":
    initialize_game()





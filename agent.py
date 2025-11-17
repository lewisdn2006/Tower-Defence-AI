import os
import json
import time
import random
import tempfile
import pyautogui
import torch
import numpy as np
from collections import deque
from utils import get_game_state

game_state_file = os.path.join(tempfile.gettempdir(), "tower_defense_state.json")

def get_live_game_state():
    """Get live game state from the shared file"""
    try:
        with open(game_state_file, 'r') as f:
            return json.load(f)
    except:
        return {
            'currency': 500,
            'lives': 100,
            'current_wave': 0,
            'tower_count': 0,
            'tower_placement_mode': False,
            'gameover': False
        }

class RLAgent:
    TOWER_CONFIGS = {
        1: {"name": "green", "coords": (1326, 177), "cost": 50},
        2: {"name": "purple", "coords": (1426, 177), "cost": 150},
        3: {"name": "blue", "coords": (1526, 177), "cost": 70},
        4: {"name": "yellow", "coords": (1326, 277), "cost": 1000},
        5: {"name": "brown", "coords": (1426, 277), "cost": 300},
        6: {"name": "grey", "coords": (1526, 277), "cost": 100000}
    }
    
    def __init__(self, model, action_space, epsilon=1.0, epsilon_decay=0.995, epsilon_min=0.1, gamma=0.99):
        self.model = model
        self.action_space = action_space
        self.epsilon = epsilon
        self.epsilon_decay = epsilon_decay
        self.epsilon_min = epsilon_min
        self.gamma = gamma
        self.memory = deque(maxlen=2000)
        self.batch_size = 32
        
        self.last_attempted_position = None
        self.consecutive_failures_at_position = 0
        self.failed_positions = {}
        
        self.game_window_offset_x = 13
        self.game_window_offset_y = 13
        self.scale_factor_x = 1.25
        self.scale_factor_y = 1.249

    def transform_game_to_screen_coords(self, game_x, game_y):
        """Transform in-game coordinates to actual screen coordinates"""
        scaled_x = game_x * self.scale_factor_x
        scaled_y = game_y * self.scale_factor_y
        screen_x = scaled_x + self.game_window_offset_x
        screen_y = scaled_y + self.game_window_offset_y
        return int(screen_x), int(screen_y)
    
    def transform_screen_to_game_coords(self, screen_x, screen_y):
        """Transform screen coordinates to in-game coordinates"""
        offset_x = screen_x - self.game_window_offset_x
        offset_y = screen_y - self.game_window_offset_y
        game_x = offset_x / self.scale_factor_x
        game_y = offset_y / self.scale_factor_y
        return int(game_x), int(game_y)

    def _normalize_coordinates(self, x, y):
        """Centralized coordinate normalization"""
        x_norm = max(-0.99, min(0.99, x))
        y_norm = max(-0.99, min(0.99, y))
        return x_norm, y_norm

    def _scale_to_screen_range(self, x_norm, y_norm):
        """Centralized coordinate scaling to screen range"""
        x_range = 1250
        y_range = 937
        x = int(13 + (x_norm + 1) * 0.5 * x_range)
        y = int(13 + (y_norm + 1) * 0.5 * y_range)
        x = max(13, min(1263, x))
        y = max(13, min(950, y))
        return x, y

    def _scale_to_normalized_range(self, x, y):
        """Convert screen coordinates back to normalized form"""
        x_range = 1250
        y_range = 937
        x_norm = ((x - 13) / x_range) * 2 - 1
        y_norm = ((y - 13) / y_range) * 2 - 1
        return self._normalize_coordinates(x_norm, y_norm)

    def place_tower(self, tower_action, live_state=None, target_x=None, target_y=None):
        """Generic tower placement method"""
        if tower_action not in self.TOWER_CONFIGS:
            return 10  # Invalid tower type
        
        config = self.TOWER_CONFIGS[tower_action]
        return self.place_tower_with_collision_avoidance(
            config["name"], config["coords"], live_state, target_x, target_y
        )

    def analyze_tower_performance(self, live_state):
        """Analyze existing towers to make better placement decisions"""
        towers_data = live_state.get('towers', [])
        if not towers_data:
            return {}
        
        analysis = {
            'total_towers': len(towers_data),
            'total_damage_dealt': sum(tower.get('total_damage_dealt', 0) for tower in towers_data),
            'average_efficiency': 0,
            'coverage_areas': [],
            'weak_spots': []
        }
        
        # Calculate average efficiency
        total_efficiency = 0
        for tower in towers_data:
            damage = tower.get('total_damage_dealt', 0)
            cost = tower.get('total_money_spent', 1)
            efficiency = damage / cost if cost > 0 else 0
            total_efficiency += efficiency
        
        if len(towers_data) > 0:
            analysis['average_efficiency'] = total_efficiency / len(towers_data)
        
        # Identify coverage areas
        for tower in towers_data:
            coverage = {
                'center': (tower['x'], tower['y']),
                'radius': tower.get('range', 100),
                'performance': tower.get('total_damage_dealt', 0),
                'efficiency': tower.get('total_damage_dealt', 0) / max(1, tower.get('total_money_spent', 1))
            }
            analysis['coverage_areas'].append(coverage)
        
        return analysis

    def find_optimal_placement_spot(self, live_state, tower_type):
        """Find the best spot to place a tower based on existing tower analysis"""
        tower_analysis = self.analyze_tower_performance(live_state)
        
        # Define some candidate positions (you can expand this)
        candidate_spots = [
            (x, y)
            for x in range(100, 1151, 50)
            for y in range(100, 851, 50)
        ]
        
        best_spot = None
        best_score = -float('inf')
        
        for x, y in candidate_spots:
            score = 0
            
            # Check distance to existing towers
            min_distance_to_existing = float('inf')
            for coverage in tower_analysis.get('coverage_areas', []):
                center_x, center_y = coverage['center']
                distance = ((x - center_x)**2 + (y - center_y)**2)**0.5
                min_distance_to_existing = min(min_distance_to_existing, distance)
            
            # Prefer spots that are not too close to existing towers
            if min_distance_to_existing > 80:  # Good distance from existing towers
                score += 10
            elif min_distance_to_existing > 50:  # Okay distance
                score += 5
            else:  # Too close
                score -= 10
            
            # Add some randomness to prevent always choosing the same spot
            score += random.uniform(-2, 2)
            
            if score > best_score:
                best_score = score
                best_spot = (x, y)
        
        return best_spot if best_spot else (random.randint(300, 900), random.randint(300, 700))

    def exit_tower_placement_mode(self):
        """Exit tower placement mode by clicking the exit button"""
        try:
            exit_button_x = 1425
            exit_button_y = 700
            pyautogui.moveTo(exit_button_x, exit_button_y, duration=0.1)
            time.sleep(0.1)
            pyautogui.mouseDown(exit_button_x, exit_button_y)
            time.sleep(0.1)
            pyautogui.mouseUp(exit_button_x, exit_button_y)
            time.sleep(0.3)
        except Exception as e:
            print(f"Error clicking exit placement button: {e}")
            pyautogui.press('escape')
            time.sleep(0.3)

    def ensure_exit_placement_mode(self):
        """Ensure we exit tower placement mode after a failed placement attempt"""
        try:
            current_state = get_live_game_state()
            if current_state.get('tower_placement_mode', False):
                print("AI: Failed placement detected, exiting tower placement mode")
                self.exit_tower_placement_mode()
                time.sleep(0.5)
        except Exception as e:
            print(f"Error checking/exiting placement mode: {e}")

    def _random_action(self):
        """Generate random action and coordinates"""
        action = random.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
        x = random.randint(13, 1263)
        y = random.randint(13, 950)
        live_state = get_live_game_state()
        existing_towers = live_state.get('towers', []) if live_state else []
        x, y = self.validate_coordinates(x, y, existing_towers)
        return action, x, y

    def _neural_network_action(self, state):
        """Generate action using neural network"""
        state = torch.FloatTensor(state).unsqueeze(0)
        with torch.no_grad():
            outputs = self.model(state)
            action_values = outputs[0][:10]
            action = torch.argmax(action_values).item()
            x_norm = outputs[0][10].item()
            y_norm = outputs[0][11].item()
            x_norm, y_norm = self._normalize_coordinates(x_norm, y_norm)
            x, y = self._scale_to_screen_range(x_norm, y_norm)
            x, y = self._handle_coordinate_repetition(x, y)
            live_state = get_live_game_state()
            existing_towers = live_state.get('towers', []) if live_state else []
            x, y = self.validate_coordinates(x, y, existing_towers)
            return action, x, y

    def _handle_coordinate_repetition(self, x, y):
        """Add randomness if coordinates repeat too often"""
        if not hasattr(self, 'consecutive_same_coords'):
            self.consecutive_same_coords = 0
            self.last_coords = None
        
        if self.last_coords == (x, y):
            self.consecutive_same_coords += 1
            if self.consecutive_same_coords > 2:
                x += random.randint(-30, 30)
                y += random.randint(-30, 30)
                x = max(13, min(1263, x))
                y = max(13, min(950, y))
        else:
            self.consecutive_same_coords = 0
        
        self.last_coords = (x, y)
        return x, y

    def select_action(self, state):
        if np.random.rand() <= self.epsilon:
            return self._random_action()
        
        return self._neural_network_action(state)

    def generate_new_coordinates(self, state, existing_towers):
        """Generate new coordinates using the AI model with basic collision checking"""
        state_tensor = torch.FloatTensor(state).unsqueeze(0)
        with torch.no_grad():
            outputs = self.model(state_tensor)
            x_norm = outputs[0][10].item()
            y_norm = outputs[0][11].item()
            x_norm, y_norm = self._normalize_coordinates(x_norm, y_norm)
            x, y = self._scale_to_screen_range(x_norm, y_norm)
            if 1199 <= x <= 1251 and 886 <= y <= 939:
                x = max(13, min(1263, x - 100))
            return x, y

    def validate_coordinates(self, x, y, existing_towers=None):
        """Validate that coordinates are safe and not in restricted areas"""
        autoplay_left, autoplay_top = 1199, 886
        autoplay_right, autoplay_bottom = 1251, 939
        
        if (autoplay_left <= x <= autoplay_right and 
            autoplay_top <= y <= autoplay_bottom):
            if x >= autoplay_left:
                x = autoplay_left - 50
            y = min(y, autoplay_top - 50)
        
        x = max(13, min(x, 1263))
        y = max(13, min(y, 950))
        return x, y

    def remember(self, state, action_data, reward, next_state, done):
        self.memory.append((state, action_data, reward, next_state, done))

    def replay(self, batch_size=None):
        if batch_size is None:
            batch_size = self.batch_size
        if len(self.memory) < batch_size:
            return
        
        minibatch = random.sample(self.memory, batch_size)
        states = []
        targets = []
        
        for state, action_data, reward, next_state, done in minibatch:
            action, x, y = action_data
            state_tensor = torch.FloatTensor(state).unsqueeze(0)
            target = reward
            
            if not done:
                next_state_tensor = torch.FloatTensor(next_state).unsqueeze(0)
                with torch.no_grad():
                    next_outputs = self.model(next_state_tensor)
                    next_action_values = next_outputs[0][:7]
                target += self.gamma * torch.max(next_action_values).item()
            
            with torch.no_grad():
                current_outputs = self.model(state_tensor).clone()
            
            current_outputs[0][action] = target
            x_norm, y_norm = self._scale_to_normalized_range(x, y)
            current_outputs[0][7] = x_norm
            current_outputs[0][8] = y_norm
            
            states.append(state_tensor)
            targets.append(current_outputs)
        
        if states:
            states_batch = torch.cat(states, dim=0)
            targets_batch = torch.cat(targets, dim=0)
            self.model.optimizer.zero_grad()
            predictions = self.model(states_batch)
            loss = self.model.loss_function(predictions, targets_batch)
            loss.backward()
            self.model.optimizer.step()

    def update_epsilon(self):
        if self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay

    def _should_avoid_placement(self, x, y, tower_analysis):
        """Check if placement should be avoided due to crowding"""
        if tower_analysis.get('total_towers', 0) == 0:
            return False
        
        for coverage in tower_analysis.get('coverage_areas', []):
            center_x, center_y = coverage['center']
            distance = ((x - center_x)**2 + (y - center_y)**2)**0.5
            if distance < 40:
                return True
        return False

    def _should_use_optimal_placement(self, tower_analysis):
        """Determine if optimal placement should be used"""
        return (len(tower_analysis.get('coverage_areas', [])) > 0 and 
                random.random() < 0.3)

    def _handle_tower_placement(self, action, x, y, live_state, currency, current_position):
        """Handle tower placement logic"""
        config = self.TOWER_CONFIGS[action]
        tower_cost = config["cost"]
        
        if currency < tower_cost:
            return 0  # No penalty for insufficient funds
        
        # Check for collisions and get new coordinates if needed
        existing_towers = live_state.get('towers', []) if live_state else []
        if self.check_tower_collision(x, y, existing_towers):
            state = get_game_state()
            x, y = self.generate_new_coordinates(state, existing_towers)
        
        failed_attempts = self.place_tower(action, live_state, x, y)
        
        if failed_attempts >= 10:  # 10 is max_attempts for failed placement
            self.ensure_exit_placement_mode()
            return self._handle_placement_failure(current_position, failed_attempts)
        elif failed_attempts > 0:
            return self._handle_placement_failure(current_position, failed_attempts)
        else:
            self._reset_failure_tracking()  # Reset on successful placement
            return 0

    def _get_optimal_coordinates(self, x, y, live_state, tower_analysis):
        """Get optimal coordinates if conditions are met"""
        if self._should_use_optimal_placement(tower_analysis):
            optimal_spot = self.find_optimal_placement_spot(live_state, 1)  # Use action 1 as default
            if optimal_spot:
                return optimal_spot
        return x, y

    def act(self, action_data, live_state=None):
        # action_data is now (action, x, y) tuple
        action, x, y = action_data
        
        # Track current position for consecutive failure analysis
        current_position = (x, y)
        
        # Early exits
        if not live_state or live_state.get('gameover', False):
            print("AI: Game is over, no actions will be taken")
            return 0
        
        # Analyze existing towers before making decisions
        tower_analysis = self.analyze_tower_performance(live_state)
        currency = live_state.get('currency', 0)
        
        # Check if we should avoid placing towers too close to existing ones
        if action > 0 and self._should_avoid_placement(x, y, tower_analysis):
            return self._handle_placement_failure(current_position, 8)  # Penalty for crowded placement
        
        # Check for tower collision using precise 1x tower dimension spacing
        if action > 0 and live_state:
            existing_towers = live_state.get('towers', [])
            if self.check_tower_collision(x, y, existing_towers):
                #print(f"AI: Tower collision detected at ({x}, {y}) - too close to existing tower (within 40px center-to-center)")
                return self._handle_placement_failure(current_position, 12)  # Higher penalty for collision
        
        # Use optimal placement sometimes for tower actions
        if action > 0:
            x, y = self._get_optimal_coordinates(x, y, live_state, tower_analysis)
            current_position = (x, y)  # Update position tracking
        
        # Handle different action types
        if action == 0:  # Do nothing
            self._reset_failure_tracking()
            return 0
        
        elif 1 <= action <= 6:  # Tower placement actions
            return self._handle_tower_placement(action, x, y, live_state, currency, current_position)
        
        elif action == 7:  # Upgrade tower damage
            return self.upgrade_tower_damage(live_state, x, y)
        
        elif action == 8:  # Upgrade tower range
            return self.upgrade_tower_range(live_state, x, y)
        
        elif action == 9:  # Upgrade tower speed
            return self.upgrade_tower_speed(live_state, x, y)
        
        return 0  # Default case

    def _handle_placement_failure(self, position, original_failed_attempts):
        """Handle tracking of consecutive failures at the same position"""
        # Check if this is the same position as last attempt
        if self.last_attempted_position == position:
            self.consecutive_failures_at_position += 1
        else:
            # New position, reset consecutive counter but track this position
            self.consecutive_failures_at_position = 1
            self.last_attempted_position = position
        
        # Update the failed positions dictionary
        if position not in self.failed_positions:
            self.failed_positions[position] = 0
        self.failed_positions[position] += 1
        
        # Return the consecutive failures count instead of original failed attempts
        #print(f"AI: Consecutive failures at position {position}: {self.consecutive_failures_at_position}")
        return self.consecutive_failures_at_position
    
    def _reset_failure_tracking(self):
        """Reset failure tracking on successful actions"""
        self.last_attempted_position = None
        self.consecutive_failures_at_position = 0
        # Don't clear failed_positions dictionary - keep memory of problematic spots
    
    def reset_episode_tracking(self):
        """Reset all tracking for a new episode"""
        self.last_attempted_position = None
        self.consecutive_failures_at_position = 0
        self.failed_positions.clear()  # Clear all failed position memory for fresh start
    
    def place_tower_with_collision_avoidance(self, tower_type, tower_button_coords, live_state=None, target_x=None, target_y=None):
        """
        Generic tower placement method with enhanced collision avoidance
        
        Args:
            tower_type: String name of tower type (for logging)
            tower_button_coords: (x, y) coordinates of the tower button
            live_state: Current game state
            target_x, target_y: AI-chosen coordinates (or None for random)
        
        Returns:
            Number of failed attempts for reward calculation
        """
        try:
            gameover = live_state.get('gameover', False) if live_state else False
            
            # Skip if game is over
            if gameover:
                print(f"AI: Game is over, skipping {tower_type} tower placement")
                return 0
            
            #print(f"AI Action: Placing {tower_type} tower")
            
            # Click tower button to enter placement mode - these are already screen coordinates in sidebar
            button_x, button_y = tower_button_coords
            pyautogui.moveTo(button_x, button_y, duration=0.1)
            time.sleep(0.1)
            pyautogui.mouseDown(button_x, button_y)
            time.sleep(0.1)
            pyautogui.mouseUp(button_x, button_y)
            time.sleep(0.2)
            
            # Get initial tower count
            debug_state = get_live_game_state()
            initial_tower_count = debug_state.get('tower_count', 0) if debug_state else 0
            
            max_attempts = 15
            attempt = 0
            placement_successful = False
            used_coordinates = set()  # Track coordinates we've tried to avoid repeats
            
            while attempt < max_attempts and not placement_successful:
                attempt += 1
                
                # Check if game is over
                if live_state and live_state.get('gameover', False):
                    print("Game ended during tower placement, stopping...")
                    break
                
                # Get fresh state data
                fresh_state = get_live_game_state()
                current_placement_mode = fresh_state.get('tower_placement_mode', False) if fresh_state else False
                
                # Re-enter placement mode if needed
                if not current_placement_mode:
                    pyautogui.moveTo(button_x, button_y, duration=0.1)
                    time.sleep(0.1)
                    pyautogui.mouseDown(button_x, button_y)
                    time.sleep(0.1)
                    pyautogui.mouseUp(button_x, button_y)
                    time.sleep(0.3)
                
                # Generate coordinates with enhanced diversification
                existing_towers = fresh_state.get('towers', []) if fresh_state else []
                
                # Coordinate generation with progressive diversification
                if target_x is not None and target_y is not None and attempt == 1:
                    # Use AI-chosen coordinates for first attempt
                    x, y = target_x, target_y
                else:
                    # Generate new coordinates with increasing diversification
                    max_coord_attempts = 10
                    coord_attempt = 0
                    found_unique_coords = False
                    
                    while coord_attempt < max_coord_attempts and not found_unique_coords:
                        if attempt <= 5:
                            # For early attempts, use AI model with increasing randomness
                            state = get_game_state()
                            state_tensor = torch.FloatTensor(state).unsqueeze(0)
                            with torch.no_grad():
                                outputs = self.model(state_tensor)
                                x_norm = outputs[0][7].item()
                                y_norm = outputs[0][8].item()
                                
                                # Add significant randomness based on attempt number
                                randomness = 0.2 + (attempt * 0.15)  # 20% to 95% randomness
                                x_norm += random.uniform(-randomness, randomness)
                                y_norm += random.uniform(-randomness, randomness)
                                
                                # Clamp and scale
                                x_norm = max(-0.99, min(0.99, x_norm))
                                y_norm = max(-0.99, min(0.99, y_norm))
                                
                                x = int(13 + (x_norm + 1) * 0.5 * 1263)
                                y = int(13 + (y_norm + 1) * 0.5 * 950)
                        else:
                            # For later attempts, use completely random coordinates
                            x = random.randint(13, 1263)
                            y = random.randint(13, 950)
                        
                        # Add spatial offset based on attempt to ensure diversity
                        spatial_offset = attempt * 30
                        x += random.randint(-spatial_offset, spatial_offset)
                        y += random.randint(-spatial_offset, spatial_offset)
                        
                        # Bounds checking
                        x = max(13, min(1263, x))
                        y = max(13, min(950, y))
                        
                        # Avoid autoplay button
                        if x > 1200 and y > 887:
                            x = min(x, 1180)
                            y = min(y, 850)
                        
                        # Check if we've used these coordinates before
                        coord_key = (x, y)
                        if coord_key not in used_coordinates:
                            # Check for collision with existing towers
                            has_collision = False
                            for tower in existing_towers:
                                distance_x = abs(x - tower['x'])
                                distance_y = abs(y - tower['y'])
                                if distance_x < 40 and distance_y < 40:
                                    has_collision = True
                                    break
                            
                            if not has_collision:
                                used_coordinates.add(coord_key)
                                found_unique_coords = True
                                #print(f"{tower_type} tower attempt {attempt}: Using collision-free coordinates ({x}, {y})")
                                break
                            #else:
                                #print(f"Coordinates ({x}, {y}) collide with existing tower, attempt {coord_attempt + 1}")
                        
                        coord_attempt += 1
                    
                    # If we couldn't find good coordinates, use random fallback
                    if not found_unique_coords:
                        x = random.randint(13, 1263)
                        y = random.randint(13, 950)
                        used_coordinates.add((x, y))
                        #print(f"{tower_type} tower attempt {attempt}: Using fallback coordinates ({x}, {y})")
                
                # Place the tower
                pyautogui.moveTo(x, y, duration=0.2)
                time.sleep(0.1)
                pyautogui.click(x, y, duration=0.1)
                time.sleep(0.2)
                
                # Check placement success
                updated_state = get_live_game_state()
                current_placement_mode = updated_state.get('tower_placement_mode', False)
                current_tower_count = updated_state.get('tower_count', 0)
                
                if not current_placement_mode or current_tower_count > initial_tower_count:
                    placement_successful = True
                    #print(f"{tower_type} tower placement successful at ({x}, {y}) on attempt {attempt}")
                    break
                #else:
                    #print(f"{tower_type} tower placement failed at ({x}, {y}) on attempt {attempt}, staying in placement mode...")
            

            # Return the number of failed attempts for reward calculation
            failed_attempts = attempt - 1 if placement_successful else max_attempts
            return failed_attempts
            
        except Exception as e:
            print(f"Error placing {tower_type} tower: {e}")
            return max_attempts  # Return max attempts as failure

    def check_tower_collision(self, new_x, new_y, existing_towers, tower_width=40, tower_height=40):
        """
        Check if placing a tower at (new_x, new_y) would collide with existing towers
        Since coordinates are center-based, we need 1x tower dimensions as minimum spacing
        
        Args:
            new_x, new_y: Proposed tower position (center coordinates)
            existing_towers: List of existing tower data with 'x' and 'y' positions
            tower_width, tower_height: Tower dimensions (default 40x40 from game)
            
        Returns:
            bool: True if collision detected, False if position is safe
        """
        if not existing_towers:
            return False  # No existing towers, no collision possible
        
        # Since coordinates are center-based, minimum distance is 1x tower dimensions
        min_distance_x = tower_width   # 40 pixels minimum horizontal spacing (center to center)
        min_distance_y = tower_height  # 40 pixels minimum vertical spacing (center to center)
        
        for existing_tower in existing_towers:
            existing_x = existing_tower.get('x', 0)
            existing_y = existing_tower.get('y', 0)

            # Convert new coordinates to ingame coordinates
            new_x, new_y = self.transform_screen_to_game_coords(new_x, new_y)

            # Calculate distance between tower centers
            distance_x = abs(new_x - existing_x)
            distance_y = abs(new_y - existing_y)
            
            # Check if proposed position is too close to existing tower
            if distance_x < min_distance_x and distance_y < min_distance_y:
                return True  # Collision detected
        
        return False  # No collision detected

    def upgrade_tower_damage(self, live_state=None, target_x=None, target_y=None):
        """Upgrade a tower's damage at the specified coordinates"""
        try:
            if not live_state:
                print("AI: No live state provided for tower upgrade")
                return 1
            
            # Get current currency
            current_currency = live_state.get('currency', 0)
            
            # Get towers from live state
            towers = live_state.get('towers', [])
            if not towers:
                #print("AI: No towers available to upgrade")
                return 1
            
            # Find the best tower to upgrade based on AI coordinates or performance
            target_tower = self.select_tower_to_upgrade(towers, target_x, target_y, live_state)
            if not target_tower:
                #print("AI: No suitable tower found for damage upgrade")
                return 1
            
            # Check if we have enough money for the upgrade
            upgrade_cost = target_tower.get('upgrade_costs', {}).get('damage', 250)
            if current_currency < upgrade_cost:
                #print(f"AI: Not enough money for damage upgrade (need {upgrade_cost}, have {current_currency})")
                return 1
            
            #print(f"AI Action: Upgrading tower damage at in-game ({target_tower['x']}, {target_tower['y']}) for {upgrade_cost} currency")
            
            # Store initial state for verification
            initial_currency = current_currency
            initial_upgrades = target_tower.get('total_upgrades', 0)
            
            # Transform in-game coordinates to screen coordinates for clicking
            screen_x, screen_y = self.transform_game_to_screen_coords(target_tower['x'], target_tower['y'])
            #print(f"AI: Transformed to screen coordinates ({screen_x}, {screen_y})")

            # Click on the tower to select it
            pyautogui.moveTo(screen_x, screen_y, duration=0.1)
            time.sleep(0.1)
            pyautogui.click(screen_x, screen_y)
            time.sleep(0.5)  # Wait longer for UI to update and show upgrade menu
            
            # Click the damage upgrade button at coordinates (1420, 100) - these are already screen coordinates
            pyautogui.moveTo(1420, 100, duration=0.1)
            time.sleep(0.1)
            pyautogui.click(1420, 100)
            time.sleep(0.3)  # Wait for upgrade to process
            
            # Deselect tower by clicking empty space - transform these coordinates too
            deselect_screen_x, deselect_screen_y = (1257, 918)  # Screen coordinates for empty space
            pyautogui.moveTo(deselect_screen_x, deselect_screen_y, duration=0.1)
            time.sleep(0.1)
            pyautogui.click(deselect_screen_x, deselect_screen_y)
            time.sleep(0.2)
            
            # Verify the upgrade worked by checking game state
            updated_state = get_live_game_state()
            
            # Find the same tower in the updated state
            updated_towers = updated_state.get('towers', [])
            upgraded_tower = None
            for tower in updated_towers:
                if abs(tower['x'] - target_tower['x']) < 10 and abs(tower['y'] - target_tower['y']) < 10:
                    upgraded_tower = tower
                    break
            
            # Check if upgrade was successful
            if upgraded_tower and upgraded_tower.get('total_upgrades', 0) > initial_upgrades:
                #print(f"AI: Successfully upgraded tower damage")
                return 0  # Success
            else:
                #print(f"AI: Tower damage upgrade failed - no upgrade count increase")
                return 1  # Failed
        
        except Exception as e:
            print(f"Error upgrading tower damage: {e}")
            return 1

    def upgrade_tower_range(self, live_state=None, target_x=None, target_y=None):
        """Upgrade a tower's range at the specified coordinates"""
        try:
            if not live_state:
                print("AI: No live state provided for tower upgrade")
                return 1
            
            # Get current currency
            current_currency = live_state.get('currency', 0)
            
            # Get towers from live state
            towers = live_state.get('towers', [])
            if not towers:
                #print("AI: No towers available to upgrade")
                return 1
            
            # Find the best tower to upgrade based on AI coordinates or performance
            target_tower = self.select_tower_to_upgrade(towers, target_x, target_y, live_state)
            if not target_tower:
                #print("AI: No suitable tower found for range upgrade")
                return 1
            
            # Check if we have enough money for the upgrade
            upgrade_cost = target_tower.get('upgrade_costs', {}).get('range', 250)
            if current_currency < upgrade_cost:
                #print(f"AI: Not enough money for range upgrade (need {upgrade_cost}, have {current_currency})")
                return 1

            #print(f"AI Action: Upgrading tower range at in-game ({target_tower['x']}, {target_tower['y']}) for {upgrade_cost} currency")

            # Store initial state for verification
            initial_currency = current_currency
            initial_upgrades = target_tower.get('total_upgrades', 0)
            
            # Transform in-game coordinates to screen coordinates for clicking
            screen_x, screen_y = self.transform_game_to_screen_coords(target_tower['x'], target_tower['y'])
            #print(f"AI: Transformed to screen coordinates ({screen_x}, {screen_y})")
            
            # Click on the tower to select it
            pyautogui.moveTo(screen_x, screen_y, duration=0.1)
            time.sleep(0.1)
            pyautogui.click(screen_x, screen_y)
            time.sleep(0.5)  # Wait longer for UI to update and show upgrade menu
            
            # Click the range upgrade button at coordinates (1420, 225) 
            pyautogui.moveTo(1420, 225, duration=0.1)
            time.sleep(0.1)
            pyautogui.click(1420, 225)
            time.sleep(0.3)  # Wait for upgrade to process
            
            # Deselect tower by clicking empty space - transform these coordinates too
            deselect_screen_x, deselect_screen_y = (1257, 918)  # Screen coordinates for empty space
            pyautogui.moveTo(deselect_screen_x, deselect_screen_y, duration=0.1)
            time.sleep(0.1)
            pyautogui.click(deselect_screen_x, deselect_screen_y)
            time.sleep(0.2)
            
            # Verify the upgrade worked by checking game state
            updated_state = get_live_game_state()
            
            # Find the same tower in the updated state
            updated_towers = updated_state.get('towers', [])
            upgraded_tower = None
            for tower in updated_towers:
                if abs(tower['x'] - target_tower['x']) < 10 and abs(tower['y'] - target_tower['y']) < 10:
                    upgraded_tower = tower
                    break
            
            # Check if upgrade was successful
            if upgraded_tower and upgraded_tower.get('total_upgrades', 0) > initial_upgrades:
                #print(f"AI: Successfully upgraded tower range")
                return 0  # Success
            else:
                #print(f"AI: Tower range upgrade failed - no upgrade count increase")
                return 1  # Failed
            
        except Exception as e:
            print(f"Error upgrading tower range: {e}")
            return 1

    def upgrade_tower_speed(self, live_state=None, target_x=None, target_y=None):
        """Upgrade a tower's speed at the specified coordinates"""
        try:
            if not live_state:
                print("AI: No live state provided for tower upgrade")
                return 1
            
            # Get current currency
            current_currency = live_state.get('currency', 0)
            
            # Get towers from live state
            towers = live_state.get('towers', [])
            if not towers:
                #print("AI: No towers available to upgrade")
                return 1
            
            # Find the best tower to upgrade based on AI coordinates or performance
            target_tower = self.select_tower_to_upgrade(towers, target_x, target_y, live_state)
            if not target_tower:
                #print("AI: No suitable tower found for speed upgrade")
                return 1
            
            # Check if we have enough money for the upgrade
            upgrade_cost = target_tower.get('upgrade_costs', {}).get('speed', 250)
            if current_currency < upgrade_cost:
                #print(f"AI: Not enough money for speed upgrade (need {upgrade_cost}, have {current_currency})")
                return 1
            
            #print(f"AI Action: Upgrading tower speed at in-game ({target_tower['x']}, {target_tower['y']}) for {upgrade_cost} currency")
            
            # Store initial state for verification
            initial_currency = current_currency
            initial_upgrades = target_tower.get('total_upgrades', 0)
            
            # Transform in-game coordinates to screen coordinates for clicking
            screen_x, screen_y = self.transform_game_to_screen_coords(target_tower['x'], target_tower['y'])
            #print(f"AI: Transformed to screen coordinates ({screen_x}, {screen_y})")
            
            # Click on the tower to select it
            pyautogui.moveTo(screen_x, screen_y, duration=0.1)
            time.sleep(0.1)
            pyautogui.click(screen_x, screen_y)
            time.sleep(0.5)  # Wait longer for UI to update and show upgrade menu
            
            # Click the speed upgrade button at coordinates (1420, 350) - these are already screen coordinates
            pyautogui.moveTo(1420, 350, duration=0.1)
            time.sleep(0.1)
            pyautogui.click(1420, 350)
            time.sleep(0.3)  # Wait for upgrade to process
            
            # Deselect tower by clicking empty space - transform these coordinates too
            deselect_screen_x, deselect_screen_y = (1257, 918)  # Screen coordinates for empty space
            pyautogui.moveTo(deselect_screen_x, deselect_screen_y, duration=0.1)
            time.sleep(0.1)
            pyautogui.click(deselect_screen_x, deselect_screen_y)
            time.sleep(0.2)
            
            # Verify the upgrade worked by checking game state
            updated_state = get_live_game_state()
            
            # Find the same tower in the updated state
            updated_towers = updated_state.get('towers', [])
            upgraded_tower = None
            for tower in updated_towers:
                if abs(tower['x'] - target_tower['x']) < 10 and abs(tower['y'] - target_tower['y']) < 10:
                    upgraded_tower = tower
                    break
            
            # Check if upgrade was successful
            if upgraded_tower and upgraded_tower.get('total_upgrades', 0) > initial_upgrades:
                #print(f"AI: Successfully upgraded tower speed")
                return 0  # Success
            else:
                #print(f"AI: Tower speed upgrade failed - no upgrade count increase")
                return 1  # Failed
            
        except Exception as e:
            print(f"Error upgrading tower speed: {e}")
            return 1

    def select_tower_to_upgrade(self, towers, target_x=None, target_y=None, live_state=None):
        """
        Select the best tower to upgrade based on AI coordinates and performance metrics
        
        Args:
            towers: List of tower data from live_state
            target_x, target_y: AI-suggested coordinates (can be None)
            live_state: Current game state for additional context
            
        Returns:
            Tower dictionary for the selected tower, or None if no suitable tower found
        """
        if not towers:
            return None
        
        currency = live_state.get('currency', 0) if live_state else 0
        
        # If AI provided specific coordinates, find the closest tower that we can afford to upgrade
        if target_x is not None and target_y is not None:
            min_distance = float('inf')
            closest_tower = None
            
            for tower in towers:
                # Check if we can afford at least one upgrade for this tower
                upgrade_costs = tower.get('upgrade_costs', {'damage': 250, 'range': 250, 'speed': 250})
                min_upgrade_cost = min(upgrade_costs.values())
                
                if currency < min_upgrade_cost:
                    continue  # Skip towers we can't afford to upgrade
                
                distance = ((tower['x'] - target_x)**2 + (tower['y'] - target_y)**2)**0.5
                if distance < min_distance:
                    min_distance = distance
                    closest_tower = tower
            
            # If we found a tower within reasonable distance (150 pixels), use it
            if closest_tower and min_distance <= 150:
                return closest_tower
        
        # If no AI coordinates or no close tower, select based on performance
        # Priority: towers with high damage dealt, low upgrade count, good efficiency
        best_tower = None
        best_score = -1
        
        for tower in towers:
            # Check if we can afford at least one upgrade for this tower
            upgrade_costs = tower.get('upgrade_costs', {'damage': 250, 'range': 250, 'speed': 250})
            min_upgrade_cost = min(upgrade_costs.values())
            
            if currency < min_upgrade_cost:
                continue  # Skip towers we can't afford to upgrade
            
            # Calculate score based on multiple factors
            damage_dealt = tower.get('total_damage_dealt', 0)
            total_upgrades = tower.get('total_upgrades', 0)
            money_spent = tower.get('total_money_spent', 1)
            efficiency = damage_dealt / money_spent  # damage per money spent
            
            # Favor towers with:
            # - High damage dealt (shows they're in good positions)
            # - Low upgrade count (more room for improvement)
            # - High efficiency (good return on investment)
            # - Affordable upgrades
            affordability_bonus = 1.0 if currency >= min_upgrade_cost * 2 else 0.5
            
            score = (damage_dealt / 1000.0) + (10.0 / max(1, total_upgrades + 1)) + (efficiency * 3.0) + affordability_bonus
            
            if score > best_score:
                best_score = score
                best_tower = tower
        
        return best_tower

    def reset(self):
        self.memory.clear()
        self.epsilon = 1.0  # Reset epsilon for exploration

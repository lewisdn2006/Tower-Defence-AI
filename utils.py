import numpy as np
import torch
import math
import time

# Global variables for wave timing
_wave_start_times = {}  # Dictionary to track when each wave started
_current_wave_tracking = 0  # Track which wave we're currently timing

def start_wave_timer(wave_number):
    """Start timing a new wave"""
    global _wave_start_times, _current_wave_tracking
    _wave_start_times[wave_number] = time.time()
    _current_wave_tracking = wave_number

def get_wave_completion_time(wave_number):
    """Get how long it took to complete a wave"""
    global _wave_start_times
    if wave_number in _wave_start_times:
        return time.time() - _wave_start_times[wave_number]
    return None

def reset_wave_timers():
    """Reset all wave timers (call at start of new episode)"""
    global _wave_start_times, _current_wave_tracking
    _wave_start_times.clear()
    _current_wave_tracking = 0

def save_model(model, filename):
    # Save a model to a file
    torch.save(model.state_dict(), filename)

def load_model(model, filename):
    # Load a model from a file
    model.load_state_dict(torch.load(filename))
    model.eval()  # Set the model to evaluation mode

def get_game_state():
    # Use dummy state since we can't import from TowerDefenceAI subprocess
    # The agent will rely on live_state for actual game data
    
    # Return a basic dummy state for compatibility
    state = [
        100,              # Default currency
        20,               # Default lives
        0,                # Default num_towers
        0,                # Default num_enemies
        1                 # Default current_wave
    ]
    return np.array(state)

def min_distance_to_path(tower_x, tower_y):
    """Calculate minimum distance from tower position to the enemy path"""
    # Map 2 path coordinates (approximate path points)
    path_points = [(0, 365), (213, 365), (213, 715), (413, 715), (413, 40), (613, 40), (613, 715), (813, 715),
                   (813, 40), (963, 40), (963, 215), (62, 215), (62, 613), (1000, 613)]

    return min(math.sqrt((tower_x - px)**2 + (tower_y - py)**2) for px, py in path_points)

def count_nearby_towers(tower_x, tower_y, towers_list, radius=150):
    """Count towers within a given radius of the specified position"""
    if not towers_list:
        return 0
    
    nearby_count = 0
    for tower in towers_list:
        # Get tower coordinates with fallback
        tx = tower.rect.centerx if hasattr(tower, 'rect') else tower.get('x', 0)
        ty = tower.rect.centery if hasattr(tower, 'rect') else tower.get('y', 0)
        
        distance = math.sqrt((tower_x - tx)**2 + (tower_y - ty)**2)
        if 0 < distance <= radius:  # Distance > 0 to exclude self
            nearby_count += 1
    
    return nearby_count

def calculate_frame_reward(live_state, previous_state):
    """Calculate frame-by-frame rewards based on state changes"""
    if not previous_state:
        return 0
    
    reward = 0
    
    # Currency management rewards (reduced scale)
    currency_change = live_state.get('currency', 0) - previous_state.get('currency', 0)
    if currency_change > 0:  # Gained money (killed enemies)
        reward += min(currency_change * 0.01, 2)  # Cap at +2 per frame
    
    # Wave progression rewards with timing bonus (balanced)
    if live_state.get('current_wave', 0) > previous_state.get('current_wave', 0):
        completed_wave = previous_state.get('current_wave', 0)
        wave_completion_time = get_wave_completion_time(completed_wave)
        
        base_wave_reward = 50  # Reduced from 500 to 50
        
        if wave_completion_time is not None:
            # Balanced time bonus: smaller range, less extreme penalties
            time_bonus = max(-20, min(20, 20 - int(wave_completion_time/10)))  # -20 to +20 range
            total_wave_reward = base_wave_reward + time_bonus
            
            print(f"Wave {completed_wave} completed in {wave_completion_time:.1f}s - Time bonus: {time_bonus}, Total wave reward: {total_wave_reward}")
        else:
            total_wave_reward = base_wave_reward
            print(f"Wave {completed_wave} completed - Base reward: {total_wave_reward}")
        
        reward += total_wave_reward
        
        # Start timing the next wave
        start_wave_timer(live_state.get('current_wave', 0))
    
    # Life preservation penalties (reduced)
    lives_lost = previous_state.get('lives', 100) - live_state.get('lives', 100)
    if lives_lost > 0:
        reward -= lives_lost * 5  # Reduced from 10 to 5
        #print("think lives lost:", lives_lost)
    
    # Tower placement rewards
    tower_count_change = live_state.get('tower_count', 0) - previous_state.get('tower_count', 0)
    if tower_count_change > 0:
        reward += 3  # Slightly reduced from 5 to 3
    
    # Balanced penalty for being stuck in tower placement mode
    current_placement = live_state.get('tower_placement_mode', False)
    previous_placement = previous_state.get('tower_placement_mode', False)
    
    # If we were in placement mode and still are, that's likely a failed attempt
    if current_placement and previous_placement:
        reward -= 5  # Reduced from 28 to 5
    
    # Small reward for exiting placement mode (successful placement)
    if previous_placement and not current_placement:
        reward += 2  # Slightly reduced from 3 to 2
    
    return reward

def calculate_position_reward(tower_x, tower_y, tower_type, towers_list=None):
    """Calculate rewards for strategic tower placement"""
    if towers_list is None:
        towers_list = []
    
    reward = 0
    
    # Reward placing towers near the path
    distance_to_path = min_distance_to_path(tower_x, tower_y)
    
    # Different tower types have different optimal distances
    tower_ranges = {
        1: 150,  # Green tower
        2: 200,  # Purple tower  
        3: 600,  # Blue tower (long range)
        4: 400,  # Yellow tower
        5: 50,   # Brown tower (short range)
        6: 1000, # Grey tower (very long range)
    }
    
    optimal_range = tower_ranges.get(tower_type, 150)
    
    # Reward if within effective range of path
    if distance_to_path <= optimal_range:
        # Better reward for being closer (but not too close)
        if distance_to_path >= 50:  # Don't place too close to path
            reward += 3  # Reduced from 5 to 3
        elif distance_to_path >= 30:
            reward += 2  # Reduced from 3 to 2
        else:
            reward -= 1  # Slight penalty for being too close
    else:
        reward -= 1  # Reduced penalty from 2 to 1
    
    # Reward tower synergy (different types working together)
    nearby_towers = count_nearby_towers(tower_x, tower_y, towers_list, radius=150)
    if nearby_towers > 0 and nearby_towers <= 3:  # Good coverage, not overcrowded
        reward += 1  # Reduced from 2 to 1
    elif nearby_towers > 5:  # Too crowded
        reward -= 2  # Reduced from 3 to 2
    
    # Penalty for overcrowding at different distances
    penalties = [
        (count_nearby_towers(tower_x, tower_y, towers_list, 20), 8),  # Extremely close
        (count_nearby_towers(tower_x, tower_y, towers_list, 50), 3),  # Very close
    ]
    
    for count, penalty in penalties:
        if count > 0:
            reward -= count * penalty
    
    # Special bonuses for strategic placement
    special_bonuses = {
        3: (600, 2),  # Blue tower (sniper) - good for long range
        5: (75, 2),   # Brown tower - good for close combat
    }
    
    if tower_type in special_bonuses:
        max_distance, bonus = special_bonuses[tower_type]
        if distance_to_path <= max_distance:
            reward += bonus
    elif tower_type == 2 and nearby_towers >= 1:  # Purple tower - good in groups
        reward += 1
    
    return reward

def calculate_survival_bonus(current_wave):
    """Calculate balanced survival bonuses for reaching higher waves"""
    wave_thresholds = [(20, 100), (15, 50), (10, 25), (5, 10), (3, 5)]
    return next((bonus for threshold, bonus in wave_thresholds if current_wave >= threshold), 0)

def calculate_tower_efficiency_reward(towers_data):
    """Calculate balanced rewards based on tower performance and positioning"""
    if not towers_data:
        return 0
    
    reward = 0
    total_towers = len(towers_data)
    
    # Reward efficient towers (reduced scale)
    for tower in towers_data:
        damage_dealt = tower.get('total_damage_dealt', 0)
        money_spent = tower.get('total_money_spent', 1)  # Avoid division by zero
        
        # Efficiency bonus: damage dealt per money spent (balanced)
        efficiency = damage_dealt / money_spent
        if efficiency > 50:
            reward += 3
        elif efficiency > 20:
            reward += 2
        elif efficiency > 10:
            reward += 1
        elif efficiency < 2:
            reward -= 2
    
    # Reward strategic positioning (towers covering different areas)
    if total_towers >= 2:
        positions = [(tower['x'], tower['y']) for tower in towers_data]
        avg_distance = 0
        count = 0
        
        for i in range(len(positions)):
            for j in range(i + 1, len(positions)):
                distance = ((positions[i][0] - positions[j][0])**2 + 
                           (positions[i][1] - positions[j][1])**2)**0.5
                avg_distance += distance
                count += 1
        
        if count > 0:
            avg_distance /= count
            if avg_distance > 200:  # Good spread
                reward += 2  # Reduced from 5
            elif avg_distance > 100:  # Decent spread
                reward += 1  # Reduced from 2
            elif avg_distance < 50:  # Too clustered
                reward -= 1  # Reduced from 3
    
    # Bonus for having multiple towers (encourages building defense)
    if total_towers >= 5:
        reward += 2
    elif total_towers >= 3:
        reward += 1
    
    return reward

def check_inefficient_upgrade(action, towers_list, target_x=None, target_y=None):
    """Check if an upgrade action would be inefficient on already maxed-out towers"""
    if not towers_list or action not in [7, 8, 9]:
        return 0, ""  # No penalty if no towers or not an upgrade action
    
    # Find the tower being upgraded (closest to target coordinates if provided)
    target_tower = None
    if target_x is not None and target_y is not None:
        min_distance = float('inf')
        for tower in towers_list:
            tx = tower.get('x', 0) if isinstance(tower, dict) else getattr(tower, 'x', 0)
            ty = tower.get('y', 0) if isinstance(tower, dict) else getattr(tower, 'y', 0)
            distance = ((tx - target_x)**2 + (ty - target_y)**2)**0.5
            if distance < min_distance:
                min_distance = distance
                target_tower = tower
    else:
        # If no coordinates provided, check the tower with highest stats (most likely to be maxed)
        target_tower = max(towers_list, 
                          key=lambda t: t.get('damage', 0) + t.get('range', 0) + (1000 - t.get('speed', 1000)) 
                          if isinstance(t, dict) else 
                          getattr(t, 'damage', 0) + getattr(t, 'range', 0) + (1000 - getattr(t, 'speed', 1000)))
    
    if not target_tower:
        return 0, ""
    
    # Get tower stats (handle both dict and object formats)
    if isinstance(target_tower, dict):
        damage = target_tower.get('damage', 0)
        range_val = target_tower.get('range', 0)
        speed = target_tower.get('speed', 1000)  # Lower is better for speed
    else:
        damage = getattr(target_tower, 'damage', 0)
        range_val = getattr(target_tower, 'range', 0) 
        speed = getattr(target_tower, 'speed', 5000)
    
    # Check for inefficient upgrades
    penalty = 0
    reason = ""
    
    if action == 7:  # Damage upgrade
        if damage >= 100:
            penalty = -12
            reason = f"Damage upgrade on tower with {damage} damage (>=100)"
    elif action == 8:  # Range upgrade  
        if range_val >= 400:
            penalty = -12
            reason = f"Range upgrade on tower with {range_val} range (>=400)"
    elif action == 9:  # Speed upgrade
        if speed <= 50:  # Lower speed is better
            penalty = -12
            reason = f"Speed upgrade on tower with {speed}ms speed (<=50ms)"
    
    return penalty, reason

def calculate_reward(waves_reached, lives_remaining, failed_attempts=0, live_state=None, previous_state=None, action_data=None, towers_list=None):
    """
    Enhanced reward calculation combining multiple reward systems:
    - Basic survival rewards (existing system)
    - Frame-by-frame progress rewards
    - Strategic positioning rewards  
    - Survival milestone bonuses
    - Wave completion speed rewards
    """
    global _current_wave_tracking
    
    # Initialize wave timing if this is the start of a new game/episode
    if live_state and not previous_state:
        reset_wave_timers()
        current_wave = live_state.get('current_wave', 1)
        if current_wave >= 1:
            start_wave_timer(current_wave)
    
    # If we're tracking a different wave than what's current, start timing the new wave
    elif live_state:
        current_wave = live_state.get('current_wave', 1)
        if current_wave != _current_wave_tracking and current_wave > 0:
            start_wave_timer(current_wave)
    
    reward = 0
    
    # 1. Basic survival rewards (balanced)
    wave_bonus = waves_reached * 5  # Reduced from 10 to 5
    life_penalty = (10 - lives_remaining) * 1 if lives_remaining <= 10 else 0  # Reduced from 2 to 1
    
    
    # 2. Frame-by-frame progress rewards
    if live_state and previous_state:
        frame_reward = calculate_frame_reward(live_state, previous_state)
        reward += frame_reward
    
    # 3. Strategic placement rewards
    if action_data and len(action_data) >= 3:
        action, x, y = action_data[0], action_data[1], action_data[2]
        if action > 0:  # Tower placement action (not "do nothing")
            position_reward = calculate_position_reward(x, y, action, towers_list)
            reward += position_reward
            
            # Balanced anti-stuck penalty: Discourage placing at exact same coordinates repeatedly
            if x == 100 and y == 100:
                reward -= 8  # Reduced from 25 to 8
            elif x == 150 and y == 150:
                reward -= 5  # Reduced from 20 to 5
            
            # Encourage coordinate diversity by penalizing edge placements
            if x <= 200 or x >= 1000 or y <= 200 or y >= 750:
                reward -= 2  # Reduced from 5 to 2
    
    # 4. Efficiency rewards based on wave and tower count
    if live_state and action_data:
        current_wave = live_state.get('current_wave', 0)
        currency = live_state.get('currency', 0)
        tower_count = live_state.get('tower_count', 0)
        action = action_data[0]
        
        # Tower count-based rewards and penalties
        if action in [1, 2, 3, 4, 5, 6]:  # Tower placement actions
            if tower_count > 25:
                # Exponential punishment for placing towers when there are too many
                excess_towers = tower_count - 25
                exponential_penalty = -10 * (2 ** min(excess_towers, 10))  # Cap at 2^10 to prevent overflow
                reward += exponential_penalty
                #print(f"AI exponentially penalized for placing tower with {tower_count} towers (penalty: {exponential_penalty})")
            elif tower_count < 5:
                reward += 5  # Reward early tower building
                #print(f"AI rewarded for building early towers ({tower_count} towers)")
        
        elif action in [7, 8, 9]:  # Upgrade actions
            # Exponential reward for upgrading when there are many towers (>25)
            if tower_count > 25:
                excess_towers = tower_count - 25
                exponential_reward = 10 * (2 ** min(excess_towers, 10))  # Cap at 2^10 to prevent overflow
                
                # Still check wave requirements and inefficient upgrades
                if current_wave < 6:
                    reward -= 15  # Strong penalty for upgrading before wave 6
                    #print(f"AI penalized for upgrading before wave 6 (wave {current_wave})")
                else:
                    # Check for inefficient upgrades on maxed-out towers
                    inefficient_penalty, inefficient_reason = check_inefficient_upgrade(
                        action, towers_list,
                        action_data[1] if len(action_data) > 1 else None,
                        action_data[2] if len(action_data) > 2 else None
                    )
                    
                    if inefficient_penalty < 0:
                        reward += inefficient_penalty  # Apply penalty for inefficient upgrade
                        #print(f"AI penalized for inefficient upgrade: {inefficient_reason}")
                    else:
                        reward += exponential_reward  # Apply exponential reward
                        #print(f"AI exponentially rewarded for upgrading with {tower_count} towers (reward: {exponential_reward})")
            
            # Wave-based upgrade logic for normal tower counts
            elif current_wave < 6:
                reward -= 15  # Strong penalty for upgrading before wave 6
                #print(f"AI penalized for upgrading before wave 6 (wave {current_wave})")
            elif current_wave > 10:
                # Tower count consideration for upgrades after wave 10
                if tower_count < 10:
                    reward -= 8  # Punish upgrades with insufficient towers
                    #print(f"AI penalized for upgrading with only {tower_count} towers (<10)")
                else:
                    # Check for inefficient upgrades on maxed-out towers
                    inefficient_penalty, inefficient_reason = check_inefficient_upgrade(
                        action, towers_list,
                        action_data[1] if len(action_data) > 1 else None,
                        action_data[2] if len(action_data) > 2 else None
                    )
                    
                    if inefficient_penalty < 0:
                        reward += inefficient_penalty  # Apply penalty for inefficient upgrade
                        #print(f"AI penalized for inefficient upgrade: {inefficient_reason}")
                    else:
                        reward += 12  # Reward efficient upgrades after wave 10 with good tower count
                        #print(f"AI rewarded for upgrading after wave 10 with {tower_count} towers")
            # Waves 6-10: neutral zone, no specific upgrade penalties/rewards
        
        # General tower type efficiency
        if action == 1 and currency > 100:  # Green tower (cheap and effective early)
            reward += 2
        elif action == 2 and currency > 200:  # Purple tower when affordable
            reward += 1
        elif action == 4 and currency > 1500:  # Yellow tower when rich
            reward += 3
        elif action == 1 and currency > 1000:  # Don't waste money on weak towers when rich
            reward -= 1
    
    # 5. Survival milestone bonuses
    survival_bonus = calculate_survival_bonus(waves_reached)
    
    # 6. Enemy count penalty - penalize for having many enemies on screen (balanced)
    enemy_penalty = 0
    if live_state:
        enemy_count = live_state.get('enemy_count', 0)
        if enemy_count > 0:
            enemy_penalty = min(enemy_count * 1, 10)  # Reduced penalty, capped at 10
    
    # 7. NEW: Tower efficiency rewards
    tower_efficiency_reward = 0
    if live_state and live_state.get('towers'):
        tower_efficiency_reward = calculate_tower_efficiency_reward(live_state.get('towers', []))
    
    # Combine all rewards
    total_reward = wave_bonus - life_penalty + reward + survival_bonus - enemy_penalty + tower_efficiency_reward
    
    return total_reward

def log_results(episode, total_reward, waves_reached):
    # Log the results of an episode
    with open('training_log.txt', 'a') as log_file:
        log_file.write(f'Episode: {episode}, Total Reward: {total_reward}, Waves Reached: {waves_reached}\n')
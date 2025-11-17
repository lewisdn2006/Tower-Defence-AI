import json
import os
import tempfile

def write_game_state(currency, lives, current_wave, tower_count, tower_placement_mode, gameover, enemy_count=0, towers_list=None):
    """Write current game state to a shared file for the training script to read
    Returns: (lives, gameover) - updated values if AI forced game over"""
    
    # Check if AI wants to force game over due to step limit
    try:
        ai_control_file = os.path.join(tempfile.gettempdir(), "tower_defense_state_ai_control.json")
        if os.path.exists(ai_control_file):
            with open(ai_control_file, 'r') as f:
                ai_data = json.load(f)
                if (ai_data.get('force_gameover', False) and 
                    ai_data.get('step_count', 0) >= ai_data.get('max_steps', 20)):
                    lives = 0
                    gameover = True
    except Exception:
        pass  # Don't break the game if file operations fail
    
    # Process towers list for AI consumption
    towers_data = []
    if towers_list:
        # Default values for tower attributes
        defaults = {
            'damage': 0, 'range_radius': 100, 'total_damage_dealt': 0,
            'total_upgrades': 0, 'total_money_spent': 0, 'color': [0, 0, 0],
            'targeting': 'close', 'attack_cooldown': 1000, 'selected': False,
            'upgrade_cost': {'damage': 250, 'range': 250, 'speed': 250},
            'upgrade_count': {'damage': 0, 'range': 0, 'speed': 0}
        }
        
        for tower in towers_list:
            try:
                tower_info = {
                    'x': tower.rect.centerx,
                    'y': tower.rect.centery,
                    'damage': getattr(tower, 'damage', defaults['damage']),
                    'range': getattr(tower, 'range_radius', defaults['range_radius']),
                    'total_damage_dealt': getattr(tower, 'total_damage_dealt', defaults['total_damage_dealt']),
                    'total_upgrades': getattr(tower, 'total_upgrades', defaults['total_upgrades']),
                    'total_money_spent': getattr(tower, 'total_money_spent', defaults['total_money_spent']),
                    'color': getattr(tower, 'color', defaults['color']),
                    'targeting': getattr(tower, 'targeting', defaults['targeting']),
                    'attack_cooldown': getattr(tower, 'attack_cooldown', defaults['attack_cooldown']),
                    'selected': getattr(tower, 'selected', defaults['selected']),
                    'upgrade_costs': getattr(tower, 'upgrade_cost', defaults['upgrade_cost']),
                    'upgrade_counts': getattr(tower, 'upgrade_count', defaults['upgrade_count'])
                }
                towers_data.append(tower_info)
            except Exception:
                pass  # Skip towers that can't be processed
    
    state = {
        'currency': currency,
        'lives': lives,
        'current_wave': current_wave,
        'tower_count': tower_count,
        'tower_placement_mode': tower_placement_mode,
        'gameover': gameover,
        'enemy_count': enemy_count,
        'towers': towers_data
    }
    
    game_state_file = os.path.join(tempfile.gettempdir(), "tower_defense_state.json")
    temp_file = game_state_file + ".tmp"
    
    try:
        # Write to temporary file first (atomic operation)
        with open(temp_file, 'w') as f:
            json.dump(state, f)
        
        # Atomic rename - prevents partial file reads
        if os.path.exists(game_state_file):
            os.remove(game_state_file)
        os.rename(temp_file, game_state_file)
    except Exception:
        # Clean up temp file if something went wrong
        if os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except:
                pass
    
    return lives, gameover

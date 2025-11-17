import time
import pyautogui
import win32gui
import win32con
import torch
import subprocess
import os
import json
import tempfile
from agent import RLAgent
from model import TowerDefenseAgentModel
from utils import get_game_state, calculate_reward, log_results, reset_wave_timers


# Set AI training mode flag BEFORE importing the game
import sys
sys.modules['__main__'].AI_TRAINING_MODE = True

# Create a temporary file for game state communication
game_state_file = os.path.join(tempfile.gettempdir(), "tower_defense_state.json")
ai_control_file = game_state_file.replace('.json', '_ai_control.json')

def cleanup_ai_control_file():
    """Clean up AI control file - centralized function"""
    try:
        if os.path.exists(ai_control_file):
            os.remove(ai_control_file)
    except:
        pass

def create_ai_control_file(step_count=0, max_steps=50, force_gameover=False):
    """Create AI control file with specified values"""
    try:
        control_data = {
            'step_count': step_count,
            'max_steps': max_steps,
            'force_gameover': force_gameover
        }
        with open(ai_control_file, 'w') as f:
            json.dump(control_data, f)
    except Exception as e:
        print(f"Warning: Could not create AI control file: {e}")

def calculate_max_steps(episode):
    """Calculate max steps for given episode"""
    base_steps = 100
    additional_steps = (episode // 10) * 100
    return base_steps + additional_steps

# Clean up any leftover AI control files from previous runs
cleanup_ai_control_file()

def get_live_game_state():
    """Get live game state from the shared file with better error handling"""
    max_retries = 3
    retry_delay = 0.05

    for attempt in range(max_retries):
        try:
            with open(game_state_file, 'r') as f:
                state = json.load(f)
                
                # Validate that we got real data
                currency = state.get('currency', 500)
                lives = state.get('lives', 100)
                
                # Accept if not default values or if it's the last attempt
                if (currency != 500 or lives != 100 or 
                    state.get('current_wave', 0) > 0 or 
                    state.get('tower_count', 0) > 0 or
                    attempt == max_retries - 1):
                    return state
                    
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    
        except (FileNotFoundError, json.JSONDecodeError, PermissionError):
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
            continue
        except Exception:
            break

    # Fallback default state
    return {
        'currency': 500,
        'lives': 100,
        'current_wave': 0,
        'tower_count': 0,
        'tower_placement_mode': False,
        'gameover': False
    }

def start_game():
    """Start the tower defense game"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    game_path = os.path.join(current_dir, "TowerDefenceAI.py")
    
    try:
        game_process = subprocess.Popen(["python", game_path])
        time.sleep(5)
        return True, game_process
    except Exception as e:
        print(f"Failed to start game: {e}")
        return False, None
    


# Configure PyAutoGUI
pyautogui.PAUSE = 0.1
pyautogui.MINIMUM_DURATION = 0.1

def setup_game_ui():
    """Setup game UI for initial start"""
    execute_game_setup_sequence()

def execute_game_setup_sequence():
    """Execute the common game setup sequence"""
    focus_game_window()
    time.sleep(1)
    
    reliable_click(950, 800, "Main Menu button")
    time.sleep(1)
    reliable_click(950, 550, "Play Game button") 
    time.sleep(1)
    reliable_click(950, 450, "Second map")
    time.sleep(1)
    reliable_click(1225, 910, "Start Game button")
    pyautogui.moveTo(600, 400, duration=0.2)
    time.sleep(1)

def focus_game_window():
    """Find and focus the game window"""
    try:
        def enum_windows_callback(hwnd, windows):
            if win32gui.IsWindowVisible(hwnd):
                window_title = win32gui.GetWindowText(hwnd)
                if "tower" in window_title.lower() or "defense" in window_title.lower():
                    windows.append((hwnd, window_title))
            return True
        
        windows = []
        win32gui.EnumWindows(enum_windows_callback, windows)
        
        if windows:
            hwnd = windows[0][0]
            win32gui.SetForegroundWindow(hwnd)
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            return True
        return False
    except Exception as e:
        print(f"Error focusing window: {e}")
        return False

def reliable_click(x, y, description=""):
    """More reliable clicking with verification"""
    try:
        pyautogui.moveTo(x, y, duration=0.2)
        time.sleep(0.1)
        pyautogui.click(x, y, duration=0.1)
        time.sleep(0.2)
    except Exception as e:
        print(f"Error clicking {description}: {e}")

def restart_game_for_new_episode(max_steps_for_episode=50):
    """Restart the game for a new episode"""
    cleanup_ai_control_file()
    create_ai_control_file(0, max_steps_for_episode, False)
    
    try:
        execute_game_setup_sequence()
        return True
    except Exception as e:
        print(f"Error restarting game: {e}")
        return False


# Initialize model and agent
input_size = 5
hidden_size = 128
output_size = 12
model = TowerDefenseAgentModel(input_size, hidden_size, output_size)
model.optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
model.loss_function = torch.nn.MSELoss()
agent = RLAgent(model, list(range(10)))

# Verify model output size
print(f"Model initialized with input_size={input_size}, hidden_size={hidden_size}, output_size={output_size}")
test_input = torch.zeros(1, input_size)
with torch.no_grad():
    test_output = model(test_input)
    print(f"Model actual output shape: {test_output.shape}")
    if test_output.shape[1] != output_size:
        print(f"ERROR: Model output size mismatch! Expected {output_size}, got {test_output.shape[1]}")
        exit(1)

EPISODES = 1000
BATCH_SIZE = 32

# Start the game first
game_started, game_process = start_game()
if not game_started:
    print("Failed to start the game. Exiting...")
    exit(1)

# Clean up any existing AI control files before starting training
cleanup_ai_control_file()
setup_game_ui()

# Main training loop
for episode in range(EPISODES):
    print(f"\n--- Starting Episode {episode + 1}/{EPISODES} ---")
    
    max_steps = calculate_max_steps(episode)
    print(f"Episode {episode + 1}: Using {max_steps} max steps")
    
    # Reset for new episode
    cleanup_ai_control_file()
    create_ai_control_file(0, max_steps, False)
    reset_wave_timers()
    agent.reset_episode_tracking()
    
    done = False
    total_reward = 0
    step_count = 0
    previous_live_state = None
    
    while not done and step_count <= max_steps:
        try:
            #print(f"Step {step_count + 1}")
            live_state = get_live_game_state()
            
            # Enhanced game over detection - check multiple conditions
            game_over_conditions = [
                live_state.get('gameover', False),  # Explicit gameover flag
                live_state.get('lives', 100) <= 0,  # No lives remaining
                live_state.get('lives', 100) < 0,   # Negative lives (safety check)
            ]
            
            if any(game_over_conditions):
                print(f"Game over detected at step {step_count + 1}:")
                print(f"  - Gameover flag: {live_state.get('gameover', False)}")
                print(f"  - Lives remaining: {live_state.get('lives', 100)}")
                print(f"  - Wave reached: {live_state.get('current_wave', 0)}")
                done = True
                break
            
            # Update AI control file
            create_ai_control_file(step_count, max_steps, step_count >= max_steps)
            
            # Check for max steps reached
            if step_count >= max_steps:
                print(f"Max steps ({max_steps}) reached at step {step_count + 1}")
                time.sleep(1.0)
                live_state = get_live_game_state()
                done = True
                break
            
            # AI action selection and execution
            state = get_game_state()
            try:
                action_data = agent.select_action(state)
            except Exception as select_error:
                print(f"Error in agent.select_action(): {select_error}")
                action_data = (0, 500, 400)  # Fallback
            
            try:
                failed_attempts = agent.act(action_data, live_state)
            except Exception as act_error:
                print(f"Error in agent.act(): {act_error}")
                failed_attempts = 1
            
            time.sleep(0.5)
            next_state = get_game_state()
            
            # Calculate reward
            towers_list = live_state.get('towers', [])
            reward = calculate_reward(
                waves_reached=live_state.get('current_wave', 0),
                lives_remaining=live_state.get('lives', 100), 
                failed_attempts=failed_attempts,
                live_state=live_state,
                previous_state=previous_live_state,
                action_data=action_data,
                towers_list=towers_list
            )
            total_reward += reward
            previous_live_state = live_state.copy() if live_state else None
            
            # Store experience and train
            agent.remember(state, action_data, reward, next_state, done)
            agent.replay(BATCH_SIZE)
            agent.update_epsilon()
            step_count += 1
                
        except Exception as e:
            print(f"Error during episode {episode + 1}: {e}")
            done = True
    
    # Episode completion summary
    final_state = get_live_game_state()
    final_wave = final_state.get('current_wave', 0)
    final_lives = final_state.get('lives', 100)
    
    print(f"Episode {episode + 1} completed:")
    print(f"  - Steps: {step_count}")
    print(f"  - Total reward: {total_reward:.2f}")
    print(f"  - Final wave: {final_wave}")
    print(f"  - Lives remaining: {final_lives}")
    print(f"  - Game over: {final_state.get('gameover', False)}")
    
    log_results(episode, total_reward, final_wave)
    
    # Immediate preparation for next episode
    if episode < EPISODES - 1:
        print(f"Preparing for episode {episode + 2}...")
        next_max_steps = calculate_max_steps(episode + 1)
        
        # Clean up current episode
        cleanup_ai_control_file()
        time.sleep(0.5)  # Brief pause for cleanup
        
        print(f"Restarting game for episode {episode + 2} with {next_max_steps} max steps...")
        restart_success = restart_game_for_new_episode(next_max_steps)
        
        if not restart_success:
            print("Failed to restart game, stopping training.")
            break
        else:
            print(f"Successfully prepared for episode {episode + 2}")
        
        time.sleep(1)  # Reduced wait time
        time.sleep(2)


print("Training completed.")
# Note: Game process will continue running independently
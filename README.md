# Tower Defence, with an experimental learning agent

A tower defence game written in pygame, plus an early attempt at a PyTorch agent that plays it by controlling the mouse.

## The game

`TowerDefenceGame.py` is a complete game:

- three maps to choose from;
- eight tower types: seven that attack, with different range, damage and fire rate, and one that earns money;
- upgrades for damage, range and speed, and the option to sell towers;
- enemy waves that get harder, with an autoplay option;
- a leaderboard saved to `stats.csv`.

```bash
pip install pygame
python TowerDefenceGame.py
```

## The agent (experimental)

The agent plays the real game through the screen instead of a simplified copy of it.

- **State.** The game writes its live state (currency, lives, wave, towers) to a JSON file through `game_state_writer.py`, and the agent reads it.
- **Model.** `model.py` is a small PyTorch network with two heads: one scores ten actions (do nothing, place one of six towers, or one of three upgrades) and the other outputs an x, y position for placement.
- **Acting.** `agent.py` turns the chosen action into mouse clicks with pyautogui, using epsilon-greedy exploration and a replay memory.
- **Training.** `train_agent.py` restarts the game for each episode and scores it with a reward built from waves survived, lives lost and how well towers are positioned.

**Status.** This part is unfinished. The agent has only been run for a handful of episodes (see `training_log.txt`) and has not learned to play well. It needs Windows (it uses `win32gui`), and the click positions are calibrated for my own screen, so it will not work unchanged on another machine.

```bash
pip install pygame torch numpy pyautogui pywin32
python train_agent.py
```

## Built with

Python, pygame, PyTorch, pyautogui.

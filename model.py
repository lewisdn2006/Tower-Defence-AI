import torch
import torch.nn as nn
import torch.optim as optim

class TowerDefenseAgentModel(nn.Module):
    def __init__(self, input_size, hidden_size, output_size):
        super(TowerDefenseAgentModel, self).__init__()
        self.fc1 = nn.Linear(input_size, hidden_size)
        self.fc2 = nn.Linear(hidden_size, hidden_size)
        
        # Separate heads for different outputs
        self.action_head = nn.Linear(hidden_size, 10)  # 10 actions: do nothing, 6 towers, 3 upgrades
        self.coord_head = nn.Linear(hidden_size, 2)    # 2 coordinates: x, y
        
        self.relu = nn.ReLU()
        self.tanh = nn.Tanh()  # For coordinate outputs (-1 to 1)

    def forward(self, x):
        x = self.fc1(x)
        x = self.relu(x)
        x = self.fc2(x)
        x = self.relu(x)
        
        # Action probabilities (10 values)
        actions = self.action_head(x)
        
        # Coordinates normalized to -1 to 1 range (2 values) 
        coords = self.tanh(self.coord_head(x))
        
        # Combine outputs: [action0, action1, ..., action9, x_coord, y_coord] = 12 total
        return torch.cat([actions, coords], dim=1)

    def train_model(self, states, actions, rewards, optimizer, criterion):
        optimizer.zero_grad()
        outputs = self(states)
        loss = criterion(outputs, actions)
        loss.backward()
        optimizer.step()
        return loss.item()
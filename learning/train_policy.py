from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


torch.manual_seed(42)

project_dir = Path(__file__).resolve().parent.parent
data_path = project_dir / "data" / "training_data.npz"
output_dir = project_dir / "learning" / "output"
output_dir.mkdir(parents=True, exist_ok=True)

with np.load(data_path) as data:
    states = torch.tensor(data["states"], dtype=torch.float32)
    actions = torch.tensor(data["actions"], dtype=torch.float32)

# 把不同尺度的输入整理到相近范围。
state_mean = states.mean(dim=0)
state_std = states.std(dim=0).clamp_min(0.001)
inputs = (states - state_mean) / state_std

# 前进与转向速度的数值范围不同，也分别缩放。
action_scale = torch.tensor([0.15, 0.5])
targets = actions / action_scale

dataset = TensorDataset(inputs, targets)
loader = DataLoader(dataset, batch_size=64, shuffle=True)

model = nn.Sequential(
    nn.Linear(6, 64),
    nn.ReLU(),
    nn.Linear(64, 64),
    nn.ReLU(),
    nn.Linear(64, 2),
)

loss_fn = nn.MSELoss()
optimizer = torch.optim.Adam(model.parameters(), lr=0.001)

epochs = 50
loss_history = []

for epoch in range(epochs):
    model.train()
    total_loss = 0.0

    for batch_states, batch_actions in loader:
        optimizer.zero_grad()
        predictions = model(batch_states)
        loss = loss_fn(predictions, batch_actions)
        loss.backward()
        optimizer.step()

        total_loss += loss.item() * len(batch_states)

    average_loss = total_loss / len(dataset)
    loss_history.append(average_loss)
    print(f"Epoch {epoch + 1}/{epochs}, loss: {average_loss:.6f}")

torch.save(
    {
        "model_state_dict": model.state_dict(),
        "state_mean": state_mean,
        "state_std": state_std,
        "action_scale": action_scale,
        "state_size": 6,
        "action_size": 2,
    },
    output_dir / "policy.pt",
)

plt.plot(range(1, epochs + 1), loss_history)
plt.xlabel("Epoch")
plt.ylabel("Training MSE (scaled actions)")
plt.title("Behavior Cloning Training Loss")
plt.grid(True)
plt.savefig(output_dir / "loss_curve.png")
plt.close()

print("模型已保存:", output_dir / "policy.pt")
print("曲线已保存:", output_dir / "loss_curve.png")

from pathlib import Path
import numpy as np


project_dir = Path(__file__).resolve().parent.parent
folder = project_dir / "data"
files = sorted(folder.glob("demo_*.npz"))

if not files:
    raise FileNotFoundError(
        f"没有找到示范数据：{folder}/demo_*.npz"
    )

states_list = []
actions_list = []

for path in files:
    with np.load(path) as data:
        states_list.append(data["states"])
        actions_list.append(data["actions"])

states = np.concatenate(states_list)
actions = np.concatenate(actions_list)

# 速度要求至少一个非零，属于运动样本。
moving = np.any(np.abs(actions) > 0.0001, axis=1)

# 第3、4个状态数是目标相对方块的x、y距离。
goal_distance = np.linalg.norm(states[:, 2:4], axis=1)

# 停车样本只从目标15厘米范围内选择。
goal_stopped = (~moving) & (goal_distance <= 0.15)

moving_indices = np.flatnonzero(moving)
stop_indices = np.flatnonzero(goal_stopped)

rng = np.random.default_rng(42)
stop_count = min(len(stop_indices), len(moving_indices) // 3)
selected_stops = rng.choice(
    stop_indices, size=stop_count, replace=False
)

selected = np.concatenate([moving_indices, selected_stops])
rng.shuffle(selected)

output = folder / "training_data.npz"
np.savez_compressed(
    output,
    states=states[selected],
    actions=actions[selected],
)

print("保留运动:", len(moving_indices))
print("保留目标附近停车:", stop_count)
print("训练状态形状:", states[selected].shape)
print("训练动作形状:", actions[selected].shape)
print("保存位置:", output)

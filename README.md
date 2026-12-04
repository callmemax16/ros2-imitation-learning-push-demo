# ROS 2 Imitation Learning Push Demo

一个基于 ROS 2 Humble、Gazebo Classic 和 PyTorch 的小车推方块模仿学习项目。

人先用键盘遥控小车，将红色方块推向绿色目标，同时记录状态和操作；随后使用这些示范训练三层 MLP，并将模型部署为 ROS 2 节点，让小车自主完成任务。

## 效果

- 使用3份人工示范整理出1474条训练样本。
- 包含1106条运动样本和368条目标附近停车样本。
- 新模型在固定场景的3种已测试起点上运行6次，成功6次。
- 当前结果只代表固定场景和已测试起点，不代表模型能适应任意位置。

训练曲线：

![Training loss](learning/output/loss_curve.png)

演示视频：

- [新模型成功案例](learning/evidence/new-policy-success.webm)
- [旧模型失败案例](learning/evidence/old-policy-failure.webm)

## 项目结构

```text
w7_imitation/
├── data/                         # 示范数据和整理后的训练数据
├── launch/                       # Gazebo启动文件
├── learning/
│   ├── evidence/                 # 成功与失败视频
│   ├── output/                   # 当前模型和训练曲线
│   ├── check_clock.py            # 检查系统时间与仿真时间
│   ├── prepare_data.py           # 合并并筛选示范数据
│   ├── train_policy.py           # 训练三层MLP
│   └── w7-validation.md          # 验收与调试记录
├── urdf/                         # 小车URDF模型
├── worlds/                       # Gazebo场景
└── w7_imitation/
    ├── data_recorder.py          # 记录状态和人工操作
    ├── keyboard_control.py       # 键盘遥控
    └── policy_controller.py      # 加载模型并自主控制
```

## 环境

已验证环境：

- Ubuntu 22.04
- ROS 2 Humble
- Gazebo Classic
- Python 3.10
- PyTorch CPU
- NumPy
- Matplotlib

## 安装

### 安装 ROS 2 Humble

本项目使用 Ubuntu 22.04 和 ROS 2 Humble。如果系统尚未安装 ROS 2，先执行：

```bash
sudo apt update
sudo apt install -y locales software-properties-common curl

sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8

sudo add-apt-repository universe
sudo apt update
```

添加 ROS 2 官方软件源：
下面的命令会从 GitHub 查询 `ros-apt-source` 软件源配置包的最新版本号，并暂时保存到当前终端的 `ROS_APT_SOURCE_VERSION` 变量中。下一条命令会使用这个版本号下载安装包。它不是 ROS 2 的发行版名称，关闭终端后该变量会消失。

```bash
ROS_APT_SOURCE_VERSION=$(
  curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest |
  grep -F "tag_name" |
  awk -F\" '{print $4}'
)

curl -L -o /tmp/ros2-apt-source.deb \
  "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.$(. /etc/os-release && echo "$VERSION_CODENAME")_all.deb"

sudo dpkg -i /tmp/ros2-apt-source.deb
sudo apt update
```

安装 ROS 2 Humble 桌面版和开发工具：
本项目使用 ROS 2 Humble。真正指定 ROS 2 发行版的是下面安装命令中的 `humble`，它与前面的 `ROS_APT_SOURCE_VERSION` 不是同一种版本：

```bash
sudo apt install -y ros-humble-desktop ros-dev-tools
```

加载 ROS 2 环境：

```bash
source /opt/ros/humble/setup.bash
```

首次使用 `rosdep` 时初始化依赖数据库：

```bash
sudo rosdep init
rosdep update
```

如果 `sudo rosdep init` 提示已经初始化，直接继续执行 `rosdep update`。

可选：让以后打开终端时自动加载 ROS 2：

```bash
echo 'source /opt/ros/humble/setup.bash' >> "$HOME/.bashrc"
```

详细安装说明见 [ROS 2 Humble 官方文档](https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html)。

### 将仓库克隆到 ROS 2 工作空间

#### 使用 HTTPS 克隆

适合普通使用者，不需要配置SSH密钥：

```bash
cd "$HOME/ros2_ws/src"
git clone https://github.com/callmemax16/ros2-imitation-learning-push-demo.git w7_imitation
```

#### 使用 SSH 克隆

适合已经在GitHub配置SSH公钥的使用者：

```bash
cd "$HOME/ros2_ws/src"
git clone git@github.com:callmemax16/ros2-imitation-learning-push-demo.git w7_imitation
```

如果尚未配置GitHub SSH密钥，请使用上面的HTTPS方式。

安装 ROS 依赖：

```bash
cd "$HOME/ros2_ws"
source /opt/ros/humble/setup.bash
rosdep install --from-paths src --ignore-src -r -y
```

安装本项目已验证的 CPU 版 PyTorch 和 Matplotlib：

```bash
python3 -m pip install --user torch==2.11.0 \
  --index-url https://download.pytorch.org/whl/cpu
python3 -m pip install --user matplotlib
```

确认 PyTorch 使用 CPU 版本：

```bash
python3 -c "import torch; print(torch.__version__); print('CUDA可用:', torch.cuda.is_available())"
```

构建并加载工作空间：

```bash
colcon build --symlink-install --packages-select w7_imitation
source install/setup.bash
```

## 运行训练好的模型

终端1启动 Gazebo 场景：

```bash
source "$HOME/ros2_ws/install/setup.bash"
ros2 launch w7_imitation push_world.launch.py
```

终端2启动自主控制节点：

```bash
source "$HOME/ros2_ws/install/setup.bash"
ros2 run w7_imitation policy_controller
```

`policy_controller.py` 默认读取随 ROS 包安装的 `policy.pt`。

方块中心距离目标中心不超过0.15米时，节点报告成功并停车；超过60秒仿真时间仍未到达，则报告超时并停车。

## 采集新的示范数据

先启动 Gazebo 场景，然后启动 `data_recorder.py`：

```bash
source "$HOME/ros2_ws/install/setup.bash"
ros2 run w7_imitation data_recorder --ros-args \
  -p data_dir:="$HOME/ros2_ws/src/w7_imitation/data"
```

这里将 `data_dir` 指定为项目中的 `data/`。如果不传这个参数，默认保存到 `$HOME/w7_data/`。

另开终端启动 `keyboard_control.py`：

```bash
source "$HOME/ros2_ws/install/setup.bash"
ros2 run w7_imitation keyboard_control
```

按键：

- `w`：前进
- `a`：左转
- `d`：右转
- 空格：停车
- `q`：退出遥控

结束遥控后，在 `data_recorder.py` 所在终端按 `Ctrl+C`，数据会保存为：

```text
demo_<本次采集开始时间>.npz
```

## 整理数据

`learning/prepare_data.py` 会自动读取 `data/` 中所有 `demo_*.npz` 示范文件，保留运动样本和目标附近的停车样本，并生成 `training_data.npz`。

运行：

```bash
cd "$HOME/ros2_ws/src/w7_imitation"
python3 learning/prepare_data.py
```

输出文件：

```text
data/training_data.npz
```

## 重新训练模型

运行：

```bash
cd "$HOME/ros2_ws/src/w7_imitation"
python3 learning/train_policy.py
```

训练结果保存到：

```text
learning/output/policy.pt
learning/output/loss_curve.png
```

重新训练后需要重新构建，使 ROS 包安装并使用新模型：

```bash
cd "$HOME/ros2_ws"
colcon build --symlink-install --packages-select w7_imitation
source install/setup.bash
```

## 模型输入与输出

模型输入6个状态：

1. 方块相对小车的 x 距离
2. 方块相对小车的 y 距离
3. 目标相对方块的 x 距离
4. 目标相对方块的 y 距离
5. 小车朝向角的余弦值
6. 小车朝向角的正弦值

模型输出2个速度：

1. 前进速度 `linear.x`
2. 转向速度 `angular.z`

网络结构：

```text
6 → 64 → 64 → 2
```

隐藏层使用 ReLU，训练使用均方误差和 Adam 优化器，共训练50轮。

## 验收结果

正式测试使用同一场景中的3个起点：

- 中间起点：`y = 0`
- 左偏起点：`y = 0.3`
- 右偏起点：`y = -0.3`

每个起点测试2次，共6次，全部达到成功距离。

本结果只说明模型在这些已采集过示范的起点上能够完成任务，不代表它能适应任意起点或新场景。

详细结果见：

```text
learning/w7-validation.md
```

## 旧模型失败与修正

旧模型有时持续转圈或超时。

检查训练数据后发现，起点附近141条样本中有109条停车样本，同时还存在前进和左右转向样本。相似状态对应多个不同动作，可能让模型预测出折中动作。

修正方法：

- 保留全部运动样本。
- 停车样本只从方块距离目标不超过0.15米的范围内选择。
- 使用整理后的数据重新训练50轮。
- 保留旧模型和失败视频用于对照。

这项数据问题可能是旧模型失败的主要原因之一，但不认定它解释了全部失败情况。

## 已知问题

- 模型只使用3份人工示范，数据量较少。
- 当前成功率来自固定场景和3种已测试起点，不能说明模型能适应任意起点。
- 模仿学习会复现人工示范中的操作习惯，示范数据不好时可能倒车或原地转圈。
- 到达目标后的停车由显式距离判断完成，不完全依赖模型学会停车。
- Gazebo在虚拟机中运行速度较慢，画面可能卡顿。
- 尚未验证障碍物、新目标位置和其他未见起点。
- 当前没有自动化测试完整覆盖 Gazebo、模型加载和自主控制流程。

## 证据文件

- 当前模型：`learning/output/policy.pt`
- 当前训练曲线：`learning/output/loss_curve.png`
- 新模型成功视频：`learning/evidence/new-policy-success.webm`
- 旧模型失败视频：`learning/evidence/old-policy-failure.webm`
- 完整验收记录：`learning/w7-validation.md`
- 旧模型及曲线：`learning/output/before_stop_filter/`

## License

Apache-2.0

from ament_index_python.packages import get_package_share_directory
from pathlib import Path
import math
import time

import torch
from torch import nn
import rclpy
from rclpy.node import Node
from rclpy.clock import Clock, ClockType
from rclpy.signals import SignalHandlerOptions
from rclpy.qos import qos_profile_sensor_data
from gazebo_msgs.msg import ModelStates
from geometry_msgs.msg import Twist


class PolicyController(Node):
    def __init__(self):
        super().__init__("policy_controller")

        # 加载训练成果。
        package_share = Path(
            get_package_share_directory("w7_imitation")
        )

        self.declare_parameter(
            "model_path",
            str(package_share / "models" / "policy.pt"),
        )
        path = Path(self.get_parameter("model_path").value)
        saved = torch.load(
            path,
            map_location="cpu",
            weights_only=True,
        )

        self.model = nn.Sequential(
            nn.Linear(6, 64),
            nn.ReLU(),
            nn.Linear(64, 64),
            nn.ReLU(),
            nn.Linear(64, 2),
        )
        self.model.load_state_dict(saved["model_state_dict"])
        self.model.eval()

        self.mean = saved["state_mean"]
        self.std = saved["state_std"]
        self.action_scale = saved["action_scale"]

        self.publisher = self.create_publisher(
            Twist, "/cmd_vel", 10
        )
        self.subscription = self.create_subscription(
            ModelStates,
            "/gazebo/model_states",
            self.on_state,
            qos_profile_sensor_data,
        )

        self.finished = False
        self.start_time = None
        self.first_prediction = True
        self.last_received = time.monotonic()

        # 实际时间检查：状态消息中断时停车。
        self.watchdog_clock = Clock(
            clock_type=ClockType.STEADY_TIME
        )
        self.watchdog = self.create_timer(
            0.2,
            self.check_connection,
            clock=self.watchdog_clock,
        )

        self.get_logger().info(
            "模型已加载，等待状态，开始自主控制"
        )

    def stop(self):
        self.publisher.publish(Twist())

    def check_connection(self):
        if time.monotonic() - self.last_received > 2.0:
            self.stop()

    def on_state(self, msg):
        self.last_received = time.monotonic()

        if self.finished:
            self.stop()
            return

        try:
            car = msg.pose[msg.name.index("push_car")]
            block = msg.pose[msg.name.index("red_block")]
            target = msg.pose[msg.name.index("target")]
        except ValueError:
            self.stop()
            return

        # 等待有效仿真时间，再记录本轮开始时间。
        now = self.get_clock().now().nanoseconds

        if now <= 0:
            self.stop()
            return

        if self.start_time is None:
            self.start_time = now

        distance = math.hypot(
            target.position.x - block.position.x,
            target.position.y - block.position.y,
        )

        if distance <= 0.15:
            self.finished = True
            self.stop()
            self.get_logger().info(
                f"SUCCESS：方块到达目标，距离={distance:.3f}米"
            )
            return

        if (now - self.start_time) / 1e9 >= 60.0:
            self.finished = True
            self.stop()
            self.get_logger().warn(
                f"TIMEOUT：未到达目标，距离={distance:.3f}米"
            )
            return

        # 按采集时相同的方式计算朝向和6个状态。
        q = car.orientation
        yaw = math.atan2(
            2 * (q.w * q.z + q.x * q.y),
            1 - 2 * (q.y * q.y + q.z * q.z),
        )

        state = torch.tensor(
            [
                block.position.x - car.position.x,
                block.position.y - car.position.y,
                target.position.x - block.position.x,
                target.position.y - block.position.y,
                math.cos(yaw),
                math.sin(yaw),
            ],
            dtype=torch.float32,
        )

        # 缩放输入，预测，再恢复速度单位。
        with torch.no_grad():
            normalized = (state - self.mean) / self.std
            action = (
                self.model(normalized) * self.action_scale
            )

        # 每轮只打印第一次预测，方便比较起点。
        if self.first_prediction:
            self.get_logger().info(
                f"首次输入：{state.tolist()}；"
                f"首次速度：{action.tolist()}"
            )
            self.first_prediction = False

        if not torch.isfinite(action).all().item():
            self.finished = True
            self.stop()
            self.get_logger().error(
                "模型输出无效数值，已停车"
            )
            return

        command = Twist()
        command.linear.x = float(
            action[0].clamp(-0.15, 0.15)
        )
        command.angular.z = float(
            action[1].clamp(-0.5, 0.5)
        )
        self.publisher.publish(command)


def main(args=None):
    # 保留Python的Ctrl+C处理，让finally先发送停车指令。
    rclpy.init(
        args=args,
        signal_handler_options=SignalHandlerOptions.NO,
    )

    node = None

    try:
        node = PolicyController()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            if rclpy.ok():
                for _ in range(3):
                    node.stop()
                    time.sleep(0.05)
            node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()

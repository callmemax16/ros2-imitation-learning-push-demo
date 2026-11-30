from pathlib import Path
import math

import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from gazebo_msgs.msg import ModelStates
from geometry_msgs.msg import Twist


class DataRecorder(Node):
    def __init__(self):
        super().__init__("data_recorder")
        self.declare_parameter(
            "data_dir",
            str(Path.home() / "w7_data"),
        )

        self.states = []
        self.actions = []
        self.times = []
        self.command = None

        self.create_subscription(
            Twist, "/cmd_vel", self.on_command, 10
        )
        self.create_subscription(
            ModelStates,
            "/gazebo/model_states",
            self.on_state,
            qos_profile_sensor_data,
        )

        self.get_logger().info(
            "采集已启动；收到速度指令后记录，Ctrl+C保存"
        )

    def on_command(self, msg):
        self.command = [msg.linear.x, msg.angular.z]

    def on_state(self, msg):
        if self.command is None:
            return

        try:
            car = msg.pose[msg.name.index("push_car")]
            block = msg.pose[msg.name.index("red_block")]
            target = msg.pose[msg.name.index("target")]
        except ValueError:
            return

        q = car.orientation
        yaw = math.atan2(
            2 * (q.w * q.z + q.x * q.y),
            1 - 2 * (q.y * q.y + q.z * q.z),
        )

        state = [
            block.position.x - car.position.x,
            block.position.y - car.position.y,
            target.position.x - block.position.x,
            target.position.y - block.position.y,
            math.cos(yaw),
            math.sin(yaw),
        ]

        self.states.append(state)
        self.actions.append(self.command.copy())
        self.times.append(self.get_clock().now().nanoseconds)

    def save(self):
        if not self.states:
            self.get_logger().info("没有样本，未创建数据文件")
            return

        folder = Path(self.get_parameter("data_dir").value)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"demo_{self.times[0]}.npz"

        np.savez_compressed(
            path,
            states=np.asarray(self.states, dtype=np.float32),
            actions=np.asarray(self.actions, dtype=np.float32),
            times_ns=np.asarray(self.times, dtype=np.int64),
        )
        self.get_logger().info(
            f"保存{len(self.states)}条数据：{path}"
        )


def main(args=None):
    rclpy.init(args=args)
    node = DataRecorder()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.save()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()

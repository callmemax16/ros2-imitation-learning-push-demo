import rclpy
from rclpy.node import Node


rclpy.init()
node = Node("clock_check")

# 处理消息，让节点有机会收到Gazebo的/clock。
for _ in range(20):
    rclpy.spin_once(node, timeout_sec=0.1)

seconds = node.get_clock().now().nanoseconds / 1e9
print("节点使用的时间（秒）:", seconds)

node.destroy_node()
rclpy.shutdown()

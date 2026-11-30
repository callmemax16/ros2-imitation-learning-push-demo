import select
import sys
import termios
import time
import tty

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist


def main(args=None):
    rclpy.init(args=args)
    node = Node("keyboard_control")
    publisher = node.create_publisher(Twist, "/cmd_vel", 10)

    old_settings = termios.tcgetattr(sys.stdin)
    command = Twist()
    last_key_time = time.monotonic()

    print("w前进 s后退 a左转 d右转 空格停车 q退出")
    print("请让键盘焦点保持在这个终端")

    try:
        tty.setcbreak(sys.stdin.fileno())

        while rclpy.ok():
            ready, _, _ = select.select([sys.stdin], [], [], 0.1)

            if ready:
                key = sys.stdin.read(1)
                last_key_time = time.monotonic()
                command = Twist()

                if key == "q":
                    break
                elif key == "w":
                    command.linear.x = 0.15
                elif key == "s":
                    command.linear.x = -0.15
                elif key == "a":
                    command.angular.z = 0.5
                elif key == "d":
                    command.angular.z = -0.5

            if time.monotonic() - last_key_time > 0.5:
                command = Twist()

            publisher.publish(command)
            rclpy.spin_once(node, timeout_sec=0.0)

    except KeyboardInterrupt:
        pass

    finally:
        termios.tcsetattr(
            sys.stdin, termios.TCSADRAIN, old_settings
        )

        for _ in range(3):
            publisher.publish(Twist())
            time.sleep(0.05)

        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()

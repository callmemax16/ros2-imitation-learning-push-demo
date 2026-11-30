from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    package_share = Path(
        get_package_share_directory("w7_imitation")
    )
    gazebo_share = Path(
        get_package_share_directory("gazebo_ros")
    )

    world_path = package_share / "worlds" / "push_world.world"
    urdf_path = package_share / "urdf" / "push_car.urdf"

    robot_description = urdf_path.read_text(encoding="utf-8")

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            str(gazebo_share / "launch" / "gazebo.launch.py")
        ),
        launch_arguments={
            "world": str(world_path),
        }.items(),
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[
            {
                "robot_description": robot_description,
                "use_sim_time": True,
            }
        ],
        output="screen",
    )

    spawn_car = Node(
        package="gazebo_ros",
        executable="spawn_entity.py",
        arguments=[
            "-entity", "push_car",
            "-topic", "robot_description",
            "-x", "0",
            "-y", "0",
            "-z", "0.15",
        ],
        output="screen",
    )

    return LaunchDescription([
        gazebo,
        robot_state_publisher,
        spawn_car,
    ])


from enum import Enum
from dataclasses import dataclass
from rclpy.node import Node

class RobotMode(Enum):
    POSITION = 1
    TORQUE = 2

class RobotGripper(Enum):
    LEFT  = 1
    RIGHT = 2

@dataclass
class RobotConfig:
    ip: str = "127.0.0.1"
    port: int = 8888 # just for sim mode
    vel_ratio: int = 10
    acc_ratio: int = 10
    robot_mode: RobotMode = RobotMode.POSITION
    ros_node: Node = None

AD01_ENABLED_JOINT_NAMES = [
    "L_SHOULDER_P",
    "L_SHOULDER_R",
    "L_SHOULDER_Y",
    "L_ELBOW_Y",
    "L_WRIST_P",
    "L_WRIST_Y",
    "L_WRIST_R",
    "R_SHOULDER_P",
    "R_SHOULDER_R",
    "R_SHOULDER_Y",
    "R_ELBOW_Y",
    "R_WRIST_P",
    "R_WRIST_Y",
    "R_WRIST_R",
]

AD02_ENABLED_JOINT_NAMES = [
    "2",
    "3",
    "4",
    "5",
    "6",
    "7",
    "8",
    "9",
    "10",
    "11",
    "12",
    "13",
    "14",
    "15"
]

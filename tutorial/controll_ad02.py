import os, sys
import time
import math
import logging

from multiprocessing_logging import install_mp_handler
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] [%(processName)s] %(filename)s:%(lineno)d - %(message)s'
)
install_mp_handler()

from infiforce_sdk.common.common import RobotConfig, RobotGripper, RobotMode
from infiforce_sdk.ad02_robot import AD02Robot
from infiforce_sdk.ad02_robot import AD02_ENABLED_JOINT_NAMES

# A simple example demonstrating how to use the AD02Robot class.
def main():
    logging.info("AD02 Robot Test Start")
    robot_info = RobotConfig(
                    ip="192.168.3.190",
                    vel_ratio=20,
                    acc_ratio=20,
                    robot_mode=RobotMode.TORQUE
                )
    robot = AD02Robot(robot_info)
    # 1. Start the robot
    robot.Start()
    robot.ResetToDefaultPose()

    # 2. Subscribe to position state and print
    pos, names = robot.GetPosition()
    logging.info(f"{pos} {names}")

    # 3. Set position, control grippers, reset pose, etc.
    position = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    robot.SetPosition(position=position, joint_names=AD02_ENABLED_JOINT_NAMES)
    time.sleep(2)
    robot.GripperOpen(RobotGripper.LEFT)
    robot.GripperOpen(RobotGripper.RIGHT)
    time.sleep(2)
    robot.GripperClose(RobotGripper.LEFT)
    robot.GripperClose(RobotGripper.RIGHT)
    time.sleep(2)

    # 4. Reset to initial pose
    robot.ResetToInitialPose()
    time.sleep(1)

    # 5. Stop the robot
    robot.Stop()

if __name__ == "__main__":
    main()
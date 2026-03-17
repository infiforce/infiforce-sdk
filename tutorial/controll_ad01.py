import time
import logging
import argparse
import threading
import rclpy
from rclpy.node import Node
from rclpy.executors import SingleThreadedExecutor


from multiprocessing_logging import install_mp_handler
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] [%(processName)s] %(filename)s:%(lineno)d - %(message)s'
)
install_mp_handler()

from infiforce_sdk.common.common import RobotConfig, RobotGripper, RobotMode
from infiforce_sdk.ad01_robot import AD01Robot
from infiforce_sdk.ad01_robot import AD01_ENABLED_JOINT_NAMES

def spin_node(node: Node):
    executor = SingleThreadedExecutor()
    executor.add_node(node)
    try:
        while rclpy.ok():
            executor.spin_once(timeout_sec=0.1)
    except rclpy.executors.ExternalShutdownException:
        logging.info("AD01Robot ROS shutdown detected, exiting spin thread.")
    except Exception as e:
        logging.error(f"AD01Robot exception in spin thread: {e}")
    finally:
        executor.shutdown()

# A simple example demonstrating how to use the AD01Robot class.
def ros_node_main():
    logging.info("AD01 Robot Test Start")
    rclpy.init()
    ros_node = Node("ad01_robot")
    spin_thread = threading.Thread(target=spin_node, args=(ros_node,), daemon=True)
    spin_thread.start()

    robot_info = RobotConfig(ros_node=ros_node)
    robot = AD01Robot(robot_info)
    # 1. Start the robot
    robot.Start()
    robot.ResetToDefaultPose()

    # 2. Subscribe to position state and print
    pos, names = robot.GetPosition()
    logging.info(f"{pos} {names}")

    # 3. Set position, control grippers, reset pose, etc.
    position = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    robot.SetPosition(position=position, joint_names=AD01_ENABLED_JOINT_NAMES)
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

    if rclpy.ok():
        ros_node.get_logger().info("Stopping ROS spin...")
        rclpy.shutdown()
        ros_node.destroy_node()
    if spin_thread.is_alive():
        spin_thread.join(timeout=2.0)

def main():
    logging.info("AD01 Robot Test Start!")
    robot_info = RobotConfig(ros_node=None)
    robot = AD01Robot(robot_info)
    # 1. Start the robot
    robot.Start()
    robot.ResetToDefaultPose()

    # 2. Subscribe to position state and print
    logging.info(robot.GetPosition())

    # 3. Set position, control grippers, reset pose, etc.
    position = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    robot.SetPosition(position=position, joint_names=AD01_ENABLED_JOINT_NAMES)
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
    parser = argparse.ArgumentParser(description="AD01 Robot Test Program")
    parser.add_argument(
        '-m', '--mode',
        type=str,
        choices=['ros', 'non_user_ros'],
        default='ros',
        help="Run mode: 'ros' for ROS node mode, 'non_user_ros' for non-ROS mode (default: ros)"
    )
    args = parser.parse_args()
    if args.mode == 'ros':
        ros_node_main()
    elif args.mode == 'non_user_ros':
        main()

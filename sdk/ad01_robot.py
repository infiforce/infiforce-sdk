import logging
import time
import threading
import rclpy
from rclpy.node import Node
from rclpy.executors import SingleThreadedExecutor
from sensor_msgs.msg import JointState

from .common.common import RobotGripper, RobotConfig, AD01_ENABLED_JOINT_NAMES
from .common.utils import MakeJointState
from .robot_interface import InfiRobotInterface

JOINT_COMMAND_TOPIC = "/io_teleop/joint_cmd"
GRIPPER_STATUS_TOPIC = "/io_teleop/target_gripper_status"
JOINT_STATE_TOPIC = "/io_teleop/joint_states"
AD01ROBOT_ROS_PUBLISH_MSG_DICT = {
    JOINT_COMMAND_TOPIC : JointState,
    GRIPPER_STATUS_TOPIC : JointState,
}

AD01ROBOT_ROS_SUBSCRIBE_MSG_DICT = {
    JOINT_STATE_TOPIC : JointState,
}

class AD01Robot(InfiRobotInterface):
    """AD01 dual-arm robot controller.

    Controls joint positions, grippers, and subscribes to robot state
    via ROS2 topics.

    Args:
        robot_config (RobotConfig): Robot configuration including an
            optional ROS node. If ros_node is None, an internal ROS
            node is created and its lifecycle is managed automatically.
    """

    def __init__(self, robot_config: RobotConfig):
        self._robot_config   = robot_config
        self._user_ros_node  = True if robot_config.ros_node is not None else False
        self._ros_node       = robot_config.ros_node
        self._publishers     = {}
        self._subscribers    = {}
        self._gripper_status = [0, 0] # [left_gripper_status, right_gripper_status]
        self._state_lock     = threading.Lock()
        self._joint_state    = []
        self._is_start       = False

    def Start(self):
        """Connect to the robot and initialize it to the default pose."""
        if self._is_start is True:
            return
        self._connectRobot(self._robot_config)
        logging.info("AD01Robot started successfully")

    def Stop(self):
        """Reset the robot to default pose and release the connection."""
        if self._is_start is False:
            return
        self.ResetToDefaultPose()
        time.sleep(3)
        if self._user_ros_node is False:
            if rclpy.ok():
                self._ros_node.get_logger().info("Stopping ROS spin...")
                rclpy.shutdown()
            if hasattr(self, "_spin_thread") and self._spin_thread.is_alive():
                self._spin_thread.join(timeout=2.0)
                logging.info("AD01Robot spin thread stopped.")
            if hasattr(self, "_ros_node"):
                self._ros_node.destroy_node()
                logging.info("AD01Robot ROS node destroyed.")
        self._is_start = False
        logging.info("AD01Robot stopped successfully")
        time.sleep(1)

    def SetPosition(self, position: list, joint_names: list):
        """Set joint positions for both arms.

        Args:
            position (list): A list of 14 joint angles in radians
                (first 7 for left arm, last 7 for right arm).
        """
        if self._is_start is False:
            return
        if len(position) != len(joint_names):
            logging.error("Invalid position length")
            return
        cur_position = [0] * len(AD01_ENABLED_JOINT_NAMES)
        for joint_name in AD01_ENABLED_JOINT_NAMES:
            if joint_name not in joint_names:
                cur_position[AD01_ENABLED_JOINT_NAMES.index(joint_name)] = 0
                continue
            idx = joint_names.index(joint_name)
            cur_position[AD01_ENABLED_JOINT_NAMES.index(joint_name)] = position[idx]

        self._pubJointStateMsg(topic=JOINT_COMMAND_TOPIC, msg=cur_position, names=AD01_ENABLED_JOINT_NAMES)

    def GetPosition(self):
        """Get current joint positions of both arms.

        Returns:
            list: A list of 14 joint angles in radians
                (first 7 for left arm, last 7 for right arm),
                or an empty list if the robot is not started.
        """
        if self._is_start is False:
            return [], AD01_ENABLED_JOINT_NAMES
        with self._state_lock:
            return self._joint_state, AD01_ENABLED_JOINT_NAMES

    def ResetToInitialPose(self):
        """Reset both arms to the zero position (all joints at 0 rad) and open grippers."""
        if self._is_start is False:
            return
        self.GripperOpen(RobotGripper.LEFT)
        self.GripperOpen(RobotGripper.RIGHT)
        time.sleep(0.02)
        position = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
        self.SetPosition(position=position, joint_names=AD01_ENABLED_JOINT_NAMES)

    def ResetToDefaultPose(self):
        """Reset both arms to the default pose and open grippers."""
        if self._is_start is False:
            return
        self.GripperOpen(RobotGripper.LEFT)
        self.GripperOpen(RobotGripper.RIGHT)
        time.sleep(0.02)
        position = [-0.72, -1.0, 0.57, -1.0, 0.83, 0, 0, 0.72, 1.0, -0.57, 1.0, -0.83, 0, 0]
        self.SetPosition(position=position, joint_names=AD01_ENABLED_JOINT_NAMES)

    def GripperOpen(self, robot_gripper : RobotGripper):
        """Open the specified gripper by publishing status via ROS topic.

        Args:
            robot_gripper (RobotGripper): Which gripper to open (LEFT or RIGHT).
        """
        if self._is_start is False:
            return
        if robot_gripper == RobotGripper.LEFT:
            self._gripper_status[0] = 0
        elif robot_gripper == RobotGripper.RIGHT:
            self._gripper_status[1] = 0
        self._pubJointStateMsg(topic=GRIPPER_STATUS_TOPIC, msg=self._gripper_status)
        logging.info("AD01Robot::GripperOpen() Published gripper status: %s", self._gripper_status)

    def GripperClose(self, robot_gripper : RobotGripper):
        """Close the specified gripper by publishing status via ROS topic.

        Args:
            robot_gripper (RobotGripper): Which gripper to close (LEFT or RIGHT).
        """
        if self._is_start is False:
            return
        if robot_gripper == RobotGripper.LEFT:
            self._gripper_status[0] = 1
        elif robot_gripper == RobotGripper.RIGHT:
            self._gripper_status[1] = 1
        self._pubJointStateMsg(topic=GRIPPER_STATUS_TOPIC, msg=self._gripper_status)
        logging.info("AD01Robot::GripperClose() Published gripper status: %s", self._gripper_status)

    def _connectRobot(self, robot_config):
        if self._user_ros_node is False:
            rclpy.init()
            self._ros_node = Node("AD01Robot")
            self._executor = SingleThreadedExecutor()
            self._executor.add_node(self._ros_node)
            self._spin_thread = threading.Thread(target=self._spin, daemon=True)
            self._spin_thread.start()
        for topic, msg_type in AD01ROBOT_ROS_PUBLISH_MSG_DICT.items():
            self._publishers[topic] = self._ros_node.create_publisher(msg_type, topic, 10)
            logging.info("Publisher created for topic: %s", topic)
        for topic, msg_type in AD01ROBOT_ROS_SUBSCRIBE_MSG_DICT.items():
            self._subscribers[topic] = self._ros_node.create_subscription(msg_type, topic, self._subscribeJointStateMsg, 10)
            logging.info("Subscriber created for topic: %s", topic)
        self._is_start = True
        self.ResetToDefaultPose()
        time.sleep(3)

    def _pubJointStateMsg(self, topic, msg, names=None, velocities=None, efforts=None, frame_id=""):
        current_time = time.time()
        sec = int(current_time)
        nanosec = int((current_time - sec) * 1e9)
        joint_state = MakeJointState(
            sec=sec,
            nanosec=nanosec,
            names=names,
            positions=msg,
            velocities=velocities,
            efforts=efforts,
            frame_id=frame_id
        )
        self._publishers[topic].publish(joint_state)

    def _subscribeJointStateMsg(self, msg):
        if isinstance(msg, JointState):
            with self._state_lock:
                # msg.position contains all body joints; [3:17] corresponds to 14 dual-arm joints
                self._joint_state = list(msg.position[3:17])

    def _spin(self):
        logging.info("AD01Robot ROS spin thread started.")
        try:
            while rclpy.ok():
                self._executor.spin_once(timeout_sec=0.1)
        except rclpy.executors.ExternalShutdownException:
            logging.info("AD01Robot ROS shutdown detected, exiting spin thread.")
        except Exception as e:
            logging.error(f"AD01Robot exception in spin thread: {e}")
        logging.info("AD01Robot ROS spin thread exiting.")
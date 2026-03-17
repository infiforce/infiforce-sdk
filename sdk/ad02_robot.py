import os
import sys
import logging
import time
import math

from marvin_sdk.fx_robot import Marvin_Robot, DCSS
from .common.common import RobotMode, RobotGripper, RobotConfig, AD02_ENABLED_JOINT_NAMES
from .common.utils import RadiansToDegrees, DegreesToRadians
from .robot_interface import InfiRobotInterface

class AD02Robot(InfiRobotInterface):
    """AD02 dual-arm robot controller.

    Provides position control, gripper control, and state management
    for the AD02 robot via the Marvin SDK. Supports both position mode
    and torque (impedance) mode.

    Args:
        robot_config (RobotConfig): Configuration including IP, velocity/acceleration
            ratios, and the desired control mode.
    """

    def __init__(self, robot_config: RobotConfig):
        self._com = 2
        # from Robotiq 2F-85/140 gripper manual, the command is in hex string format, and the length is 16 bytes (32 hex characters)
        # https://blog.robotiq.com/hubfs/support-files/2F-85_2F-140_UR_PDF_20240402.pdf
        self._gripper_activate = "09 10 03 E8 00 03 06 00 00 00 00 00 00 73 30"
        self._gripper_open     = "09 10 03 E8 00 03 06 09 00 00 00 FF FF 72 19"
        self._gripper_close    = "09 10 03 E8 00 03 06 09 00 00 FF FF FF 42 29"
        self._robot_config     = robot_config
        self._is_start         = False

    def Start(self):
        """Connect to the robot and initialize it to the default pose."""
        if self._is_start is True:
            return
        self._connectRobot(self._robot_config)
        logging.info("Ad02Robot started successfully")

    def Stop(self):
        """Reset the robot to default pose and release the connection."""
        if self._is_start is False:
            return
        self.ResetToDefaultPose()
        time.sleep(3)
        self._robot.clear_set()
        self._robot.set_state(arm=self._convertRobotGripper(RobotGripper.LEFT),state=0)
        self._robot.send_cmd()
        self._robot.set_state(arm=self._convertRobotGripper(RobotGripper.RIGHT),state=0)
        self._robot.send_cmd()
        self._robot.release_robot()
        self._is_start = False
        logging.info("Ad02Robot stopped successfully")

    def SetPosition(self, position: list, joint_names: list):
        """Set joint positions for both arms.

        Args:
            position (list): A list of 14 joint angles in radians
                (first 7 for left arm, last 7 for right arm).
        """
        if self._is_start is False:
            return
        if len(position) != len(joint_names):
            logging.error(f"please check position length")
            return

        cur_position = [0] * len(AD02_ENABLED_JOINT_NAMES)
        for joint_name in AD02_ENABLED_JOINT_NAMES:
            if joint_name not in joint_names:
                cur_position[AD02_ENABLED_JOINT_NAMES.index(joint_name)] = 0
                continue
            idx = joint_names.index(joint_name)
            cur_position[AD02_ENABLED_JOINT_NAMES.index(joint_name)] = position[idx]

        cur_position = RadiansToDegrees(cur_position)
        left_arm_position = cur_position[:7]
        right_arm_position = cur_position[7:]
        self._robot.clear_set()
        self._robot.set_joint_cmd_pose(arm=self._convertRobotGripper(RobotGripper.LEFT), joints=left_arm_position)
        self._robot.set_joint_cmd_pose(arm=self._convertRobotGripper(RobotGripper.RIGHT), joints=right_arm_position)
        self._robot.send_cmd()

    def GetPosition(self):
        """Get current joint positions of both arms.

        Returns:
            list: A list of 14 joint angles in radians
                (first 7 for left arm, last 7 for right arm),
                or an empty list if the robot is not started.
        """
        if self._is_start is False:
            return [], AD02_ENABLED_JOINT_NAMES
        sub_data = self._robot.subscribe(self._dcss)
        left_joint = DegreesToRadians(sub_data["outputs"][0]["fb_joint_pos"])
        right_joint = DegreesToRadians(sub_data["outputs"][1]["fb_joint_pos"])
        return left_joint + right_joint, AD02_ENABLED_JOINT_NAMES

    def ResetToInitialPose(self):
        """Reset both arms to the zero position (all joints at 0 rad) and open grippers."""
        if self._is_start is False:
            return
        self.GripperOpen(RobotGripper.LEFT)
        self.GripperOpen(RobotGripper.RIGHT)
        time.sleep(0.02)

        position = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
        self.SetPosition(position, AD02_ENABLED_JOINT_NAMES)

    def ResetToDefaultPose(self):
        """Reset both arms to the default pose and open grippers."""
        if self._is_start is False:
            return
        self.GripperOpen(RobotGripper.LEFT)
        self.GripperOpen(RobotGripper.RIGHT)
        time.sleep(0.02)
        position = [math.pi / 2, -math.pi / 2, 0, 0, 0, 0, 0, -math.pi / 2, -math.pi / 2, 0, 0, 0, 0, 0]
        self.SetPosition(position, AD02_ENABLED_JOINT_NAMES)

    def GripperOpen(self, robot_gripper : RobotGripper):
        """Open the specified gripper via RS-485 command.

        Args:
            robot_gripper (RobotGripper): Which gripper to open (LEFT or RIGHT).
        """
        if self._is_start is False:
            return
        self._robot.set_485_data(self._convertRobotGripper(robot_gripper), self._gripper_open, len(self._gripper_open), self._com)

    def GripperClose(self, robot_gripper : RobotGripper):
        """Close the specified gripper via RS-485 command.

        Args:
            robot_gripper (RobotGripper): Which gripper to close (LEFT or RIGHT).
        """
        if self._is_start is False:
            return
        self._robot.set_485_data(self._convertRobotGripper(robot_gripper), self._gripper_close, len(self._gripper_close), self._com)

    def _connectRobot(self, robot_config):
        self._dcss = DCSS()
        self._robot = Marvin_Robot()
        init = self._robot.connect(robot_config.ip)
        if init == 0:
            logging.error("Ad02Robot connection failed: port occupied")
            exit(0)
        else:
            time.sleep(0.5)
            self._robot.clear_set()
            self._robot.clear_error(self._convertRobotGripper(RobotGripper.LEFT))
            self._robot.clear_error(self._convertRobotGripper(RobotGripper.RIGHT))
            self._robot.send_cmd()
            time.sleep(0.5)
            motion_tag = 0
            frame_update = None
            for i in range(5):
                sub_data = self._robot.subscribe(self._dcss)
                logging.info(f"Connect frames :{sub_data['outputs'][0]['frame_serial']}")
                if sub_data['outputs'][0]['frame_serial'] != 0 and frame_update != sub_data['outputs'][0]['frame_serial']:
                    motion_tag += 1
                    frame_update = sub_data['outputs'][0]['frame_serial']
                time.sleep(0.1)
            if motion_tag > 0:
                logging.info("Ad02Robot connected successfully")
                time.sleep(0.5)
                self._robot.clear_485_cache(self._convertRobotGripper(RobotGripper.LEFT))
                self._robot.clear_485_cache(self._convertRobotGripper(RobotGripper.RIGHT))
                time.sleep(0.5)
            else:
                logging.error("Ad02Robot connection failed: no valid frame updates received")
                return

        self._is_start = True

        # open log
        self._robot.log_switch('1')
        self._robot.local_log_switch('1')
        # clear error
        self._robot.clear_set()
        self._robot.clear_error(self._convertRobotGripper(RobotGripper.LEFT))
        self._robot.clear_error(self._convertRobotGripper(RobotGripper.RIGHT))
        self._robot.send_cmd()
        time.sleep(1)
        robot_mode = self._convertRobotMode(robot_config.robot_mode)
        if robot_mode == self._convertRobotMode(RobotMode.TORQUE):
            self._robot.clear_set()
            self._robot.set_state(arm=self._convertRobotGripper(RobotGripper.LEFT), state=robot_mode)
            self._robot.set_impedance_type(arm=self._convertRobotGripper(RobotGripper.LEFT), type=1)
            self._robot.set_state(arm=self._convertRobotGripper(RobotGripper.RIGHT), state=robot_mode)
            self._robot.set_impedance_type(arm=self._convertRobotGripper(RobotGripper.RIGHT), type=1)
            self._robot.send_cmd()
            logging.info(f"Set RobotMode.TORQUE.value {robot_mode}")
        else:
            self._robot.clear_set()
            self._robot.set_state(arm=self._convertRobotGripper(RobotGripper.LEFT), state=robot_mode)
            self._robot.set_vel_acc(arm=self._convertRobotGripper(RobotGripper.LEFT), velRatio=robot_config.vel_ratio, AccRatio=robot_config.acc_ratio)
            self._robot.set_state(arm=self._convertRobotGripper(RobotGripper.RIGHT), state=robot_mode)
            self._robot.set_vel_acc(arm=self._convertRobotGripper(RobotGripper.RIGHT), velRatio=robot_config.vel_ratio, AccRatio=robot_config.acc_ratio)
            self._robot.send_cmd()
            logging.info(f"Set RobotMode.POSITION.value {robot_mode}, vel_ratio {robot_config.vel_ratio}, acc_ratio {robot_config.acc_ratio}")

        # check robot state after configuration
        sub_data = self._robot.subscribe(self._dcss)
        logging.info(f'A arm: state={sub_data["states"][0]["cur_state"]}, err_code={sub_data["states"][0]["err_code"]}, vel={sub_data["inputs"][0]["joint_vel_ratio"]}, acc={sub_data["inputs"][0]["joint_acc_ratio"]}')
        logging.info(f'B arm: state={sub_data["states"][1]["cur_state"]}, err_code={sub_data["states"][1]["err_code"]}, vel={sub_data["inputs"][1]["joint_vel_ratio"]}, acc={sub_data["inputs"][1]["joint_acc_ratio"]}')

        success, sdk_return = self._robot.set_485_data(self._convertRobotGripper(RobotGripper.LEFT), self._gripper_activate, len(self._gripper_activate), self._com)
        time.sleep(0.02)
        logging.info(f"Activate gripper left {success} {sdk_return}")

        success, sdk_return = self._robot.set_485_data(self._convertRobotGripper(RobotGripper.RIGHT), self._gripper_activate, len(self._gripper_activate), self._com)
        time.sleep(0.02)
        logging.info(f"Activate gripper right {success} {sdk_return}")

        self.ResetToDefaultPose()
        time.sleep(3)

    def _convertRobotGripper(self, robot_gripper : RobotGripper):
        if robot_gripper == RobotGripper.LEFT:
            return 'A'
        elif robot_gripper == RobotGripper.RIGHT:
            return 'B'
        else:
            logging.error(f"Invalid robot gripper: {robot_gripper}")

    def _convertRobotMode(self, robot_mode : RobotMode):
        if robot_mode == RobotMode.POSITION:
            return 1
        elif robot_mode == RobotMode.TORQUE:
            return 3
        else:
            logging.error(f"Invalid robot mode: {robot_mode}")
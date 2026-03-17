from abc import ABC, abstractmethod
from .common.common import RobotGripper

# 机器人接口抽象类，定义了机器人操作的基本方法
class InfiRobotInterface:
    @abstractmethod
    def Start(self):
        """启动机器人"""
        pass

    @abstractmethod
    def Stop(self):
        """停止机器人"""
        pass

    @abstractmethod
    def SetPosition(self, position: list, joint_names: list):
        """设置机器人joint position
        Args:
            position (list): joint position list
            joint_names (list): 当前joint posttion 对应的 joint names顺序
        """
        pass

    @abstractmethod
    def GetPosition(self) -> tuple[list, list]:
        """获取机器人当前joint position
        Returns:
            list1: 当前joint position list
            list2: 当前joint posttion 对应的 joint names顺序
        """
        pass

    @abstractmethod
    def GripperOpen(self, robot_gripper : RobotGripper):
        """打开机械手夹爪
        Args:
            robot_gripper (RobotGripper): 夹爪对象 左手/右手
        """
        pass

    @abstractmethod
    def GripperClose(self, robot_gripper : RobotGripper):
        """关闭机械手夹爪
        Args:
            robot_gripper (RobotGripper): 夹爪对象 左手/右手
        """
        pass

    @abstractmethod
    def ResetToInitialPose(self):
        """重置到初始姿态"""
        pass

    @abstractmethod
    def ResetToDefaultPose(self):
        """重置到默认姿态"""
        pass

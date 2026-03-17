import os, sys
import time
import math
import logging

from multiprocessing_logging import install_mp_handler
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] [%(processName)s] %(filename)s:%(lineno)d - %(message)s' # 这里设置格式
)
install_mp_handler()

this_file = os.path.abspath(__file__)
project_root = os.path.abspath(os.path.join(os.path.dirname(this_file), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from omegaconf import DictConfig, OmegaConf
from infiforce_sdk import RobotGripper, RobotMode
from infiforce_sdk import AD02RobotSim
from infiforce_sdk.ad02_robot_sim import AD02_ENABLED_JOINT_NAMES

# 以下是一个简单的测试示例，展示了如何使用 AD02RobotSim 类
def main():
    logging.info(f"AD02 Robot Sim Test Start")
    config = OmegaConf.create({
        "ip": "localhost",
        "port": 8766
    })
    robot = AD02RobotSim(config)
    # 1. 启动机器人
    robot.Start()
    robot.ResetToDefaultPose()

    # 2. 订阅位置状态并打印
    robot.SubscribePosition(lambda pos, names: logging.info(f"current position: {pos} {names}"))
    pos, names = robot.GetPosition()
    logging.info(f"{pos} {names}")

    # 3. 设置位置，控制夹爪，重置姿态等
    position = [math.pi / 2, -math.pi / 2, 0, 0, 0, 0, 0, -math.pi / 2, -math.pi / 2, 0, 0, 0, 0, 0]
    robot.SetPosition(position=position, joint_names=AD02_ENABLED_JOINT_NAMES)
    time.sleep(2)
    robot.GripperOpen(RobotGripper.LEFT)
    robot.GripperOpen(RobotGripper.RIGHT)
    time.sleep(2)
    robot.GripperClose(RobotGripper.LEFT)
    robot.GripperClose(RobotGripper.RIGHT)
    time.sleep(2)

    # 4. 重置到初始姿态
    robot.ResetToInitialPose()
    time.sleep(1)

    # 5. 停止机器人
    robot.Stop()

if __name__ == "__main__":
    main()
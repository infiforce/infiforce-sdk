import os
import sys
import asyncio
import logging
import time
import math
import json
import threading
from typing import Callable

from omegaconf import DictConfig
from .common.websocket_client import JsonWebSocketClient
from .common.async_loop import AsyncManager
from .common.common import RobotMode, RobotGripper, RobotConfig, AD02_ENABLED_JOINT_NAMES
from .robot_interface import InfiRobotInterface

class AD02RobotSim(JsonWebSocketClient, InfiRobotInterface):
    def __init__(self, config: DictConfig):
        self._config       = DictConfig
        self._is_start         = False
        self._async_manager = AsyncManager()
        self._position_state = ([], [])
        self._position_callback = None
        self._position_lock = asyncio.Lock()
        super().__init__(uri=f"ws://{config.ip}:{config.port}")

    def Start(self):
        if self._is_start is True:
            return
        self._async_manager.start()
        self._connect_event = threading.Event()
        self._async_manager.runAsync(self.connect(event=self._connect_event))
        self._connect_event.wait()
        self._is_start = True
        logging.info(f"start success")

    def Stop(self):
        if self._is_start is False:
            return
        logging.info(f"robot stopping...")
        self._async_manager.runAsync(super().stop()).result()
        self._async_manager.stop()
        self._async_manager.join()
        logging.info(f"robot stop finish")

    def SetPosition(self, position: list, joint_names: list):
        if self._is_start is False:
            return
        if len(position) != len(joint_names):
            logging.error(f"please check position length, must be 14")
            return

        cur_position = [0] * len(AD02_ENABLED_JOINT_NAMES)
        for joint_name in AD02_ENABLED_JOINT_NAMES:
            if joint_name not in joint_names:
                cur_position[AD02_ENABLED_JOINT_NAMES.index(joint_name)] = 0
                continue
            idx = joint_names.index(joint_name)
            cur_position[AD02_ENABLED_JOINT_NAMES.index(joint_name)] = position[idx]

        data = {
            "cmd": "control_body",
            "payload": {"joint_names": AD02_ENABLED_JOINT_NAMES, "pos": cur_position}
        }

        ok = self._async_manager.runAsync(self.send_json(json.dumps(data))).result()
        if not ok:
            logging.warning(f"set position failed, posistion: {cur_position}")

    def GetPosition(self):
        if self._is_start is False:
            return []
        async def get_position():
            async with self._position_lock:
                return self._position_state
        return self._async_manager.runAsync(get_position()).result()

    def SubscribePosition(self, callback: Callable[[list, list], None]):
        if self._is_start is False:
            return
        async def subscribe_position():
            async with self._position_lock:
                self._position_callback = callback
        self._async_manager.runAsync(subscribe_position()).result()

    def GripperOpen(self, robot_gripper : RobotGripper):
        if self._is_start is False:
            return
        data = {
            "cmd": "control_gripper",
            "payload": {"gripper": robot_gripper.name, "action": "open"}
        }

        self._async_manager.runAsync(self.send_json(json.dumps(data))).result()

    def GripperClose(self, robot_gripper : RobotGripper):
        if self._is_start is False:
            return
        data = {
            "cmd": "control_gripper",
            "payload": {"gripper": robot_gripper.name, "action": "close"}
        }
        self._async_manager.runAsync(self.send_json(json.dumps(data))).result()

    def ResetToInitialPose(self):
        if self._is_start is False:
            return
        self.GripperOpen(RobotGripper.LEFT)
        self.GripperOpen(RobotGripper.RIGHT)
        time.sleep(0.02)

        position = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
        self.SetPosition(position, AD02_ENABLED_JOINT_NAMES)

    def ResetToDefaultPose(self):
        if self._is_start is False:
            return
        self.GripperOpen(RobotGripper.LEFT)
        self.GripperOpen(RobotGripper.RIGHT)
        time.sleep(0.02)
        position = [math.pi / 2, -math.pi / 2, 0, 0, 0, 0, 0, -math.pi / 2, -math.pi / 2, 0, 0, 0, 0, 0]
        self.SetPosition(position, AD02_ENABLED_JOINT_NAMES)

    async def on_message(self, data):
        if data.get("cmd") == "joint_positions":
            await self.on_position_state(data)

    async def on_position_state(self, data):
        joint_names = data.get("payload", {}).get("joint_names", [])
        pos = data.get("payload", {}).get("pos", [])
        if len(pos) != len(joint_names):
            logging.warning(f"invalid recv json message {data}")
            return

        async with self._position_lock:
            self._position_state = pos, joint_names
            if self._position_callback is not None:
                self._position_callback(pos, joint_names)

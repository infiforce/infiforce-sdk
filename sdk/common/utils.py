import math
from typing import Sequence

def RadiansToDegrees(radian_list: list[float]) -> list[float]:
    """
    将弧度列表转换为角度列表（角度 = 弧度 × 180 / π）
    
    参数：
        radian_list (list): 输入的弧度值列表，元素需为数值类型(int/float)
    返回：
        list: 转换后的角度值列表, 保留6位小数
    """
    if not radian_list:
        return []
    
    degree_list = []
    for idx, rad in enumerate(radian_list):
        # 核心转换公式：弧度 × (180/π) = 角度
        degree = rad * 180 / math.pi
        # 保留6位小数，避免浮点数精度问题
        degree_list.append(round(degree, 6))
    return degree_list

def DegreesToRadians(degree_list: list[float]) -> list[float]:
    """
    将角度列表转换为弧度列表（弧度 = 角度 × π / 180）
    
    参数：
        degree_list (list): 输入的角度值列表, 元素需为数值类型(float)
    返回：
        list: 转换后的弧度值列表, 保留6位小数
    """
    # 空列表直接返回空列表，避免后续遍历报错
    if not degree_list:
        return []
    
    radian_list = []
    for idx, deg in enumerate(degree_list):
        # 核心转换公式：角度 × (π/180) = 弧度
        radian = deg * math.pi / 180
        # 保留6位小数，解决浮点数精度冗余问题
        radian_list.append(round(radian, 6))
    return radian_list

def MakeJointState(
    sec,
    nanosec,
    names: Sequence[str] = None,
    positions: Sequence[float] = None,
    velocities: Sequence[float] = None,
    efforts: Sequence[float] = None,
    frame_id: str = ""
):
    """
    Create a validated JointState message.

    :param stamp: builtin_interfaces.msg.Time
    :param names: sequence of joint names
    :param positions: sequence of joint positions
    :param velocities: sequence of joint velocities
    :param efforts: sequence of joint efforts
    :param frame_id: frame id
    :return: JointState message
    """
    from sensor_msgs.msg import JointState
    # -------- create message --------
    msg = JointState()
    msg.header.stamp.sec = sec
    msg.header.stamp.nanosec = nanosec
    msg.header.frame_id = frame_id

    if names is not None:
        msg.name = list(names)

    if positions is not None:
        msg.position = list(positions)

    if velocities is not None:
        msg.velocity = list(velocities)

    if efforts is not None:
        msg.effort = list(efforts)

    return msg
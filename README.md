<div align="center">
  <h1 align="center">Infiforce robot python SDK</h1>
  <p align="center">
    <span> 🌎English </span> | <a href="README_zh.md"> 🇨🇳中文 </a>
  </p>
</div>

---

## Introduction
This is a repository for controlling and simulating infiforce's AD series robots. We provide an unified interface for these robots, abstracting away the low-level details of joint control, proprioceptive and visual measurements in both the real world and the simulation.  

In this release, we provide

✔ sdk for AD01 & AD02 robots   
✔ tutorial code for real-world control and simulation  
✔ robot urdfs   
✔ teleoperation code  
✔ sample data collected via teleopration   
✔ sample code to run the robots in simulation (we use Roboverse framework)     
✔ sample assets in the aforementioned simulation framework     


We are preparing to release     
- [ ] a large curated dataset for both household and industrial tasks    
- [ ] simulation assets and backends for data augmentation and RL gym purposes      

The following concludes the scope of the current and upcoming software release.    
![design1](doc/assets/design1.png)

## Installation and Configuration
Please refer to [SETUP.md](/doc/SETUP.md) for installation and configuration steps.


## Data collection via teleoperation



### Sample data
这里需要真实遥操作的落盘数据。AD01 双图像，AD02 三图像。 需要mcap 各两个.
一个原始ros2 抓包的mcap, 一个可视化mcap.  

我会描述数据通道. 

### Visualization
这里给数据平台链接, 可以直接跳转看foxglove， 
加可视化截图。 

## Simulation   
理想情况下，这里体现三个仿真

- [ ] meta3d object 抓拿取放   
- [ ] drawer 场景交互   
- [ ] phystwin 可变形物体交互

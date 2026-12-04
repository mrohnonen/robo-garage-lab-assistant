---
id: mobile-robots
title: Mobile robots MR (ROS 2)
owner: Robo Garage lab staff
version: 1.4
updated: 2026-10-28
note: Example document written for this demo. It is not an official Metropolia instruction.
---

## Starting a robot
Check that the battery is charged and switch on the robot. Connect your laptop to the lab robot network, source your ROS 2 workspace and run the robot's bringup launch file. Check with "ros2 topic list" that the sensor topics are published before you drive.

## Test area and speed
Drive only inside the marked test area in the hall. The indoor speed limit is 0.5 m/s unless the lab staff approve a faster test. Keep the wireless stop remote in your hand while the robot moves, and run only one robot per team at a time.

## Batteries
The robots use lithium batteries. Charge them only in the fire-resistant charging cabinet and never leave a battery charging anywhere else. If a battery is damaged, swollen or hot, stop using it, put it in the metal sand box next to the cabinet and tell the lab staff.

## Emergency stop
Every robot has a red emergency stop button on its body and a wireless stop remote. Test both at the start of every session. After an emergency stop, find the cause before you drive again.

## Simulation first
Test new navigation or control code in the Gazebo simulation before you run it on a real robot. Record a rosbag of every real test run so that you can analyse it later.

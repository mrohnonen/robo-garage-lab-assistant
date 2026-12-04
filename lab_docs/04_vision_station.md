---
id: vision-station
title: Machine vision station MV-1
owner: Robo Garage lab staff
version: 1.1
updated: 2026-11-02
note: Example document written for this demo. It is not an official Metropolia instruction.
---

## Station overview
The station has an industrial camera, a ring light, a calibration board and a PC with Python and OpenCV. It is used for quality inspection exercises and for guiding robots with camera images.

## Camera calibration
Calibrate the camera before you measure anything with it. Take 15 to 20 images of the checkerboard calibration board at different angles and distances so that the board covers the whole field of view. Run the calibration script on the station PC and check that the reprojection error is below 0.5 pixels. Calibrate again whenever you move the camera or change the lens or focus.

## Lighting
Use the ring light or the diffuse light panel and keep the blinds closed, because changing daylight changes the images. Set the exposure manually instead of using automatic exposure. For shiny or reflective parts, use the diffuse panel or the polarising filter.

## Collecting image datasets
Label your images with the labelling tool on the station PC and keep at least 20 percent of them for testing. Save the camera, lens and lighting settings with every dataset. Store datasets in your project folder on the lab server, not on personal USB sticks.

## People in images
The camera must not record people. Point it only at the work area, and delete any image in which a person appears before you save the dataset. Images of people need their written consent and a plan approved by the lab staff.

## Laser safety
The line lasers used for 3D scanning are class 2 lasers. Do not stare into the beam and never point it at anyone's eyes. Switch the laser off when you are not scanning.

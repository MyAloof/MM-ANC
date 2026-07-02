# coding=utf-8
import cv2

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M', 'J', 'P', 'G'))
wh = [
    (3840, 1080),
    (2160, 1080),
    (3040, 1520),
    (2560, 720),
    (1280, 480)
]
w,h = wh[4]
cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
cap.set(cv2.CAP_PROP_FPS, 30)
while True:

    ret, frame = cap.read()
    current_fps = cap.get(cv2.CAP_PROP_FPS)
    # print("当前帧率：{}".format(current_fps))
    if ret:
        cv2.imshow('Camera', frame)
        cv2.waitKey(1)

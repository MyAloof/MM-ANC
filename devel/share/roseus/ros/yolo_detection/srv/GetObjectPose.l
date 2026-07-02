;; Auto-generated. Do not edit!


(when (boundp 'yolo_detection::GetObjectPose)
  (if (not (find-package "YOLO_DETECTION"))
    (make-package "YOLO_DETECTION"))
  (shadow 'GetObjectPose (find-package "YOLO_DETECTION")))
(unless (find-package "YOLO_DETECTION::GETOBJECTPOSE")
  (make-package "YOLO_DETECTION::GETOBJECTPOSE"))
(unless (find-package "YOLO_DETECTION::GETOBJECTPOSEREQUEST")
  (make-package "YOLO_DETECTION::GETOBJECTPOSEREQUEST"))
(unless (find-package "YOLO_DETECTION::GETOBJECTPOSERESPONSE")
  (make-package "YOLO_DETECTION::GETOBJECTPOSERESPONSE"))

(in-package "ROS")





(defclass yolo_detection::GetObjectPoseRequest
  :super ros::object
  :slots (_object_name _timeout ))

(defmethod yolo_detection::GetObjectPoseRequest
  (:init
   (&key
    ((:object_name __object_name) "")
    ((:timeout __timeout) 0.0)
    )
   (send-super :init)
   (setq _object_name (string __object_name))
   (setq _timeout (float __timeout))
   self)
  (:object_name
   (&optional __object_name)
   (if __object_name (setq _object_name __object_name)) _object_name)
  (:timeout
   (&optional __timeout)
   (if __timeout (setq _timeout __timeout)) _timeout)
  (:serialization-length
   ()
   (+
    ;; string _object_name
    4 (length _object_name)
    ;; float32 _timeout
    4
    ))
  (:serialize
   (&optional strm)
   (let ((s (if strm strm
              (make-string-output-stream (send self :serialization-length)))))
     ;; string _object_name
       (write-long (length _object_name) s) (princ _object_name s)
     ;; float32 _timeout
       (sys::poke _timeout (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;;
     (if (null strm) (get-output-stream-string s))))
  (:deserialize
   (buf &optional (ptr- 0))
   ;; string _object_name
     (let (n) (setq n (sys::peek buf ptr- :integer)) (incf ptr- 4) (setq _object_name (subseq buf ptr- (+ ptr- n))) (incf ptr- n))
   ;; float32 _timeout
     (setq _timeout (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;;
   self)
  )

(defclass yolo_detection::GetObjectPoseResponse
  :super ros::object
  :slots (_success _class_name _x _y _z _confidence ))

(defmethod yolo_detection::GetObjectPoseResponse
  (:init
   (&key
    ((:success __success) nil)
    ((:class_name __class_name) "")
    ((:x __x) 0.0)
    ((:y __y) 0.0)
    ((:z __z) 0.0)
    ((:confidence __confidence) 0.0)
    )
   (send-super :init)
   (setq _success __success)
   (setq _class_name (string __class_name))
   (setq _x (float __x))
   (setq _y (float __y))
   (setq _z (float __z))
   (setq _confidence (float __confidence))
   self)
  (:success
   (&optional (__success :null))
   (if (not (eq __success :null)) (setq _success __success)) _success)
  (:class_name
   (&optional __class_name)
   (if __class_name (setq _class_name __class_name)) _class_name)
  (:x
   (&optional __x)
   (if __x (setq _x __x)) _x)
  (:y
   (&optional __y)
   (if __y (setq _y __y)) _y)
  (:z
   (&optional __z)
   (if __z (setq _z __z)) _z)
  (:confidence
   (&optional __confidence)
   (if __confidence (setq _confidence __confidence)) _confidence)
  (:serialization-length
   ()
   (+
    ;; bool _success
    1
    ;; string _class_name
    4 (length _class_name)
    ;; float32 _x
    4
    ;; float32 _y
    4
    ;; float32 _z
    4
    ;; float32 _confidence
    4
    ))
  (:serialize
   (&optional strm)
   (let ((s (if strm strm
              (make-string-output-stream (send self :serialization-length)))))
     ;; bool _success
       (if _success (write-byte -1 s) (write-byte 0 s))
     ;; string _class_name
       (write-long (length _class_name) s) (princ _class_name s)
     ;; float32 _x
       (sys::poke _x (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;; float32 _y
       (sys::poke _y (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;; float32 _z
       (sys::poke _z (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;; float32 _confidence
       (sys::poke _confidence (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;;
     (if (null strm) (get-output-stream-string s))))
  (:deserialize
   (buf &optional (ptr- 0))
   ;; bool _success
     (setq _success (not (= 0 (sys::peek buf ptr- :char)))) (incf ptr- 1)
   ;; string _class_name
     (let (n) (setq n (sys::peek buf ptr- :integer)) (incf ptr- 4) (setq _class_name (subseq buf ptr- (+ ptr- n))) (incf ptr- n))
   ;; float32 _x
     (setq _x (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;; float32 _y
     (setq _y (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;; float32 _z
     (setq _z (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;; float32 _confidence
     (setq _confidence (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;;
   self)
  )

(defclass yolo_detection::GetObjectPose
  :super ros::object
  :slots ())

(setf (get yolo_detection::GetObjectPose :md5sum-) "39b6e5a30770f1594647b7690d15c61a")
(setf (get yolo_detection::GetObjectPose :datatype-) "yolo_detection/GetObjectPose")
(setf (get yolo_detection::GetObjectPose :request) yolo_detection::GetObjectPoseRequest)
(setf (get yolo_detection::GetObjectPose :response) yolo_detection::GetObjectPoseResponse)

(defmethod yolo_detection::GetObjectPoseRequest
  (:response () (instance yolo_detection::GetObjectPoseResponse :init)))

(setf (get yolo_detection::GetObjectPoseRequest :md5sum-) "39b6e5a30770f1594647b7690d15c61a")
(setf (get yolo_detection::GetObjectPoseRequest :datatype-) "yolo_detection/GetObjectPoseRequest")
(setf (get yolo_detection::GetObjectPoseRequest :definition-)
      "# Service: GetObjectPose
# 接收自然语言物体名称，返回该物体在 base_frame 下的 3D 坐标
string object_name    # 要检测的物体名称（如 \"apple\", \"bottle\", \"person\"）
float32 timeout       # 检测超时时间（秒）
---
bool success          # 检测是否成功
string class_name     # 实际检测到的类别
float32 x             # 物体在 base_frame 下的 X 坐标（米）
float32 y             # 物体在 base_frame 下的 Y 坐标（米）
float32 z             # 物体在 base_frame 下的 Z 坐标（米）
float32 confidence     # 检测置信度

")

(setf (get yolo_detection::GetObjectPoseResponse :md5sum-) "39b6e5a30770f1594647b7690d15c61a")
(setf (get yolo_detection::GetObjectPoseResponse :datatype-) "yolo_detection/GetObjectPoseResponse")
(setf (get yolo_detection::GetObjectPoseResponse :definition-)
      "# Service: GetObjectPose
# 接收自然语言物体名称，返回该物体在 base_frame 下的 3D 坐标
string object_name    # 要检测的物体名称（如 \"apple\", \"bottle\", \"person\"）
float32 timeout       # 检测超时时间（秒）
---
bool success          # 检测是否成功
string class_name     # 实际检测到的类别
float32 x             # 物体在 base_frame 下的 X 坐标（米）
float32 y             # 物体在 base_frame 下的 Y 坐标（米）
float32 z             # 物体在 base_frame 下的 Z 坐标（米）
float32 confidence     # 检测置信度

")



(provide :yolo_detection/GetObjectPose "39b6e5a30770f1594647b7690d15c61a")



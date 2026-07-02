;; Auto-generated. Do not edit!


(when (boundp 'xarm_pick_place::PlanBenchmark)
  (if (not (find-package "XARM_PICK_PLACE"))
    (make-package "XARM_PICK_PLACE"))
  (shadow 'PlanBenchmark (find-package "XARM_PICK_PLACE")))
(unless (find-package "XARM_PICK_PLACE::PLANBENCHMARK")
  (make-package "XARM_PICK_PLACE::PLANBENCHMARK"))
(unless (find-package "XARM_PICK_PLACE::PLANBENCHMARKREQUEST")
  (make-package "XARM_PICK_PLACE::PLANBENCHMARKREQUEST"))
(unless (find-package "XARM_PICK_PLACE::PLANBENCHMARKRESPONSE")
  (make-package "XARM_PICK_PLACE::PLANBENCHMARKRESPONSE"))

(in-package "ROS")





(defclass xarm_pick_place::PlanBenchmarkRequest
  :super ros::object
  :slots (_x _y _z ))

(defmethod xarm_pick_place::PlanBenchmarkRequest
  (:init
   (&key
    ((:x __x) 0.0)
    ((:y __y) 0.0)
    ((:z __z) 0.0)
    )
   (send-super :init)
   (setq _x (float __x))
   (setq _y (float __y))
   (setq _z (float __z))
   self)
  (:x
   (&optional __x)
   (if __x (setq _x __x)) _x)
  (:y
   (&optional __y)
   (if __y (setq _y __y)) _y)
  (:z
   (&optional __z)
   (if __z (setq _z __z)) _z)
  (:serialization-length
   ()
   (+
    ;; float32 _x
    4
    ;; float32 _y
    4
    ;; float32 _z
    4
    ))
  (:serialize
   (&optional strm)
   (let ((s (if strm strm
              (make-string-output-stream (send self :serialization-length)))))
     ;; float32 _x
       (sys::poke _x (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;; float32 _y
       (sys::poke _y (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;; float32 _z
       (sys::poke _z (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;;
     (if (null strm) (get-output-stream-string s))))
  (:deserialize
   (buf &optional (ptr- 0))
   ;; float32 _x
     (setq _x (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;; float32 _y
     (setq _y (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;; float32 _z
     (setq _z (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;;
   self)
  )

(defclass xarm_pick_place::PlanBenchmarkResponse
  :super ros::object
  :slots (_success _response_type _planning_time_s _angles_tried _message ))

(defmethod xarm_pick_place::PlanBenchmarkResponse
  (:init
   (&key
    ((:success __success) nil)
    ((:response_type __response_type) "")
    ((:planning_time_s __planning_time_s) 0.0)
    ((:angles_tried __angles_tried) 0)
    ((:message __message) "")
    )
   (send-super :init)
   (setq _success __success)
   (setq _response_type (string __response_type))
   (setq _planning_time_s (float __planning_time_s))
   (setq _angles_tried (round __angles_tried))
   (setq _message (string __message))
   self)
  (:success
   (&optional (__success :null))
   (if (not (eq __success :null)) (setq _success __success)) _success)
  (:response_type
   (&optional __response_type)
   (if __response_type (setq _response_type __response_type)) _response_type)
  (:planning_time_s
   (&optional __planning_time_s)
   (if __planning_time_s (setq _planning_time_s __planning_time_s)) _planning_time_s)
  (:angles_tried
   (&optional __angles_tried)
   (if __angles_tried (setq _angles_tried __angles_tried)) _angles_tried)
  (:message
   (&optional __message)
   (if __message (setq _message __message)) _message)
  (:serialization-length
   ()
   (+
    ;; bool _success
    1
    ;; string _response_type
    4 (length _response_type)
    ;; float32 _planning_time_s
    4
    ;; int32 _angles_tried
    4
    ;; string _message
    4 (length _message)
    ))
  (:serialize
   (&optional strm)
   (let ((s (if strm strm
              (make-string-output-stream (send self :serialization-length)))))
     ;; bool _success
       (if _success (write-byte -1 s) (write-byte 0 s))
     ;; string _response_type
       (write-long (length _response_type) s) (princ _response_type s)
     ;; float32 _planning_time_s
       (sys::poke _planning_time_s (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;; int32 _angles_tried
       (write-long _angles_tried s)
     ;; string _message
       (write-long (length _message) s) (princ _message s)
     ;;
     (if (null strm) (get-output-stream-string s))))
  (:deserialize
   (buf &optional (ptr- 0))
   ;; bool _success
     (setq _success (not (= 0 (sys::peek buf ptr- :char)))) (incf ptr- 1)
   ;; string _response_type
     (let (n) (setq n (sys::peek buf ptr- :integer)) (incf ptr- 4) (setq _response_type (subseq buf ptr- (+ ptr- n))) (incf ptr- n))
   ;; float32 _planning_time_s
     (setq _planning_time_s (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;; int32 _angles_tried
     (setq _angles_tried (sys::peek buf ptr- :integer)) (incf ptr- 4)
   ;; string _message
     (let (n) (setq n (sys::peek buf ptr- :integer)) (incf ptr- 4) (setq _message (subseq buf ptr- (+ ptr- n))) (incf ptr- n))
   ;;
   self)
  )

(defclass xarm_pick_place::PlanBenchmark
  :super ros::object
  :slots ())

(setf (get xarm_pick_place::PlanBenchmark :md5sum-) "3d42a4995ca7ee955d9d17622539ced8")
(setf (get xarm_pick_place::PlanBenchmark :datatype-) "xarm_pick_place/PlanBenchmark")
(setf (get xarm_pick_place::PlanBenchmark :request) xarm_pick_place::PlanBenchmarkRequest)
(setf (get xarm_pick_place::PlanBenchmark :response) xarm_pick_place::PlanBenchmarkResponse)

(defmethod xarm_pick_place::PlanBenchmarkRequest
  (:response () (instance xarm_pick_place::PlanBenchmarkResponse :init)))

(setf (get xarm_pick_place::PlanBenchmarkRequest :md5sum-) "3d42a4995ca7ee955d9d17622539ced8")
(setf (get xarm_pick_place::PlanBenchmarkRequest :datatype-) "xarm_pick_place/PlanBenchmarkRequest")
(setf (get xarm_pick_place::PlanBenchmarkRequest :definition-)
      "float32 x
float32 y
float32 z
---
bool success
string response_type
float32 planning_time_s
int32 angles_tried
string message

")

(setf (get xarm_pick_place::PlanBenchmarkResponse :md5sum-) "3d42a4995ca7ee955d9d17622539ced8")
(setf (get xarm_pick_place::PlanBenchmarkResponse :datatype-) "xarm_pick_place/PlanBenchmarkResponse")
(setf (get xarm_pick_place::PlanBenchmarkResponse :definition-)
      "float32 x
float32 y
float32 z
---
bool success
string response_type
float32 planning_time_s
int32 angles_tried
string message

")



(provide :xarm_pick_place/PlanBenchmark "3d42a4995ca7ee955d9d17622539ced8")



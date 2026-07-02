; Auto-generated. Do not edit!


(cl:in-package xarm_pick_place-srv)


;//! \htmlinclude PlanBenchmark-request.msg.html

(cl:defclass <PlanBenchmark-request> (roslisp-msg-protocol:ros-message)
  ((x
    :reader x
    :initarg :x
    :type cl:float
    :initform 0.0)
   (y
    :reader y
    :initarg :y
    :type cl:float
    :initform 0.0)
   (z
    :reader z
    :initarg :z
    :type cl:float
    :initform 0.0))
)

(cl:defclass PlanBenchmark-request (<PlanBenchmark-request>)
  ())

(cl:defmethod cl:initialize-instance :after ((m <PlanBenchmark-request>) cl:&rest args)
  (cl:declare (cl:ignorable args))
  (cl:unless (cl:typep m 'PlanBenchmark-request)
    (roslisp-msg-protocol:msg-deprecation-warning "using old message class name xarm_pick_place-srv:<PlanBenchmark-request> is deprecated: use xarm_pick_place-srv:PlanBenchmark-request instead.")))

(cl:ensure-generic-function 'x-val :lambda-list '(m))
(cl:defmethod x-val ((m <PlanBenchmark-request>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader xarm_pick_place-srv:x-val is deprecated.  Use xarm_pick_place-srv:x instead.")
  (x m))

(cl:ensure-generic-function 'y-val :lambda-list '(m))
(cl:defmethod y-val ((m <PlanBenchmark-request>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader xarm_pick_place-srv:y-val is deprecated.  Use xarm_pick_place-srv:y instead.")
  (y m))

(cl:ensure-generic-function 'z-val :lambda-list '(m))
(cl:defmethod z-val ((m <PlanBenchmark-request>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader xarm_pick_place-srv:z-val is deprecated.  Use xarm_pick_place-srv:z instead.")
  (z m))
(cl:defmethod roslisp-msg-protocol:serialize ((msg <PlanBenchmark-request>) ostream)
  "Serializes a message object of type '<PlanBenchmark-request>"
  (cl:let ((bits (roslisp-utils:encode-single-float-bits (cl:slot-value msg 'x))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) bits) ostream))
  (cl:let ((bits (roslisp-utils:encode-single-float-bits (cl:slot-value msg 'y))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) bits) ostream))
  (cl:let ((bits (roslisp-utils:encode-single-float-bits (cl:slot-value msg 'z))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) bits) ostream))
)
(cl:defmethod roslisp-msg-protocol:deserialize ((msg <PlanBenchmark-request>) istream)
  "Deserializes a message object of type '<PlanBenchmark-request>"
    (cl:let ((bits 0))
      (cl:setf (cl:ldb (cl:byte 8 0) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) bits) (cl:read-byte istream))
    (cl:setf (cl:slot-value msg 'x) (roslisp-utils:decode-single-float-bits bits)))
    (cl:let ((bits 0))
      (cl:setf (cl:ldb (cl:byte 8 0) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) bits) (cl:read-byte istream))
    (cl:setf (cl:slot-value msg 'y) (roslisp-utils:decode-single-float-bits bits)))
    (cl:let ((bits 0))
      (cl:setf (cl:ldb (cl:byte 8 0) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) bits) (cl:read-byte istream))
    (cl:setf (cl:slot-value msg 'z) (roslisp-utils:decode-single-float-bits bits)))
  msg
)
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql '<PlanBenchmark-request>)))
  "Returns string type for a service object of type '<PlanBenchmark-request>"
  "xarm_pick_place/PlanBenchmarkRequest")
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql 'PlanBenchmark-request)))
  "Returns string type for a service object of type 'PlanBenchmark-request"
  "xarm_pick_place/PlanBenchmarkRequest")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql '<PlanBenchmark-request>)))
  "Returns md5sum for a message object of type '<PlanBenchmark-request>"
  "3d42a4995ca7ee955d9d17622539ced8")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql 'PlanBenchmark-request)))
  "Returns md5sum for a message object of type 'PlanBenchmark-request"
  "3d42a4995ca7ee955d9d17622539ced8")
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql '<PlanBenchmark-request>)))
  "Returns full string definition for message of type '<PlanBenchmark-request>"
  (cl:format cl:nil "float32 x~%float32 y~%float32 z~%~%~%"))
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql 'PlanBenchmark-request)))
  "Returns full string definition for message of type 'PlanBenchmark-request"
  (cl:format cl:nil "float32 x~%float32 y~%float32 z~%~%~%"))
(cl:defmethod roslisp-msg-protocol:serialization-length ((msg <PlanBenchmark-request>))
  (cl:+ 0
     4
     4
     4
))
(cl:defmethod roslisp-msg-protocol:ros-message-to-list ((msg <PlanBenchmark-request>))
  "Converts a ROS message object to a list"
  (cl:list 'PlanBenchmark-request
    (cl:cons ':x (x msg))
    (cl:cons ':y (y msg))
    (cl:cons ':z (z msg))
))
;//! \htmlinclude PlanBenchmark-response.msg.html

(cl:defclass <PlanBenchmark-response> (roslisp-msg-protocol:ros-message)
  ((success
    :reader success
    :initarg :success
    :type cl:boolean
    :initform cl:nil)
   (response_type
    :reader response_type
    :initarg :response_type
    :type cl:string
    :initform "")
   (planning_time_s
    :reader planning_time_s
    :initarg :planning_time_s
    :type cl:float
    :initform 0.0)
   (angles_tried
    :reader angles_tried
    :initarg :angles_tried
    :type cl:integer
    :initform 0)
   (message
    :reader message
    :initarg :message
    :type cl:string
    :initform ""))
)

(cl:defclass PlanBenchmark-response (<PlanBenchmark-response>)
  ())

(cl:defmethod cl:initialize-instance :after ((m <PlanBenchmark-response>) cl:&rest args)
  (cl:declare (cl:ignorable args))
  (cl:unless (cl:typep m 'PlanBenchmark-response)
    (roslisp-msg-protocol:msg-deprecation-warning "using old message class name xarm_pick_place-srv:<PlanBenchmark-response> is deprecated: use xarm_pick_place-srv:PlanBenchmark-response instead.")))

(cl:ensure-generic-function 'success-val :lambda-list '(m))
(cl:defmethod success-val ((m <PlanBenchmark-response>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader xarm_pick_place-srv:success-val is deprecated.  Use xarm_pick_place-srv:success instead.")
  (success m))

(cl:ensure-generic-function 'response_type-val :lambda-list '(m))
(cl:defmethod response_type-val ((m <PlanBenchmark-response>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader xarm_pick_place-srv:response_type-val is deprecated.  Use xarm_pick_place-srv:response_type instead.")
  (response_type m))

(cl:ensure-generic-function 'planning_time_s-val :lambda-list '(m))
(cl:defmethod planning_time_s-val ((m <PlanBenchmark-response>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader xarm_pick_place-srv:planning_time_s-val is deprecated.  Use xarm_pick_place-srv:planning_time_s instead.")
  (planning_time_s m))

(cl:ensure-generic-function 'angles_tried-val :lambda-list '(m))
(cl:defmethod angles_tried-val ((m <PlanBenchmark-response>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader xarm_pick_place-srv:angles_tried-val is deprecated.  Use xarm_pick_place-srv:angles_tried instead.")
  (angles_tried m))

(cl:ensure-generic-function 'message-val :lambda-list '(m))
(cl:defmethod message-val ((m <PlanBenchmark-response>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader xarm_pick_place-srv:message-val is deprecated.  Use xarm_pick_place-srv:message instead.")
  (message m))
(cl:defmethod roslisp-msg-protocol:serialize ((msg <PlanBenchmark-response>) ostream)
  "Serializes a message object of type '<PlanBenchmark-response>"
  (cl:write-byte (cl:ldb (cl:byte 8 0) (cl:if (cl:slot-value msg 'success) 1 0)) ostream)
  (cl:let ((__ros_str_len (cl:length (cl:slot-value msg 'response_type))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) __ros_str_len) ostream))
  (cl:map cl:nil #'(cl:lambda (c) (cl:write-byte (cl:char-code c) ostream)) (cl:slot-value msg 'response_type))
  (cl:let ((bits (roslisp-utils:encode-single-float-bits (cl:slot-value msg 'planning_time_s))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) bits) ostream))
  (cl:let* ((signed (cl:slot-value msg 'angles_tried)) (unsigned (cl:if (cl:< signed 0) (cl:+ signed 4294967296) signed)))
    (cl:write-byte (cl:ldb (cl:byte 8 0) unsigned) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) unsigned) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) unsigned) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) unsigned) ostream)
    )
  (cl:let ((__ros_str_len (cl:length (cl:slot-value msg 'message))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) __ros_str_len) ostream))
  (cl:map cl:nil #'(cl:lambda (c) (cl:write-byte (cl:char-code c) ostream)) (cl:slot-value msg 'message))
)
(cl:defmethod roslisp-msg-protocol:deserialize ((msg <PlanBenchmark-response>) istream)
  "Deserializes a message object of type '<PlanBenchmark-response>"
    (cl:setf (cl:slot-value msg 'success) (cl:not (cl:zerop (cl:read-byte istream))))
    (cl:let ((__ros_str_len 0))
      (cl:setf (cl:ldb (cl:byte 8 0) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:slot-value msg 'response_type) (cl:make-string __ros_str_len))
      (cl:dotimes (__ros_str_idx __ros_str_len msg)
        (cl:setf (cl:char (cl:slot-value msg 'response_type) __ros_str_idx) (cl:code-char (cl:read-byte istream)))))
    (cl:let ((bits 0))
      (cl:setf (cl:ldb (cl:byte 8 0) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) bits) (cl:read-byte istream))
    (cl:setf (cl:slot-value msg 'planning_time_s) (roslisp-utils:decode-single-float-bits bits)))
    (cl:let ((unsigned 0))
      (cl:setf (cl:ldb (cl:byte 8 0) unsigned) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) unsigned) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) unsigned) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) unsigned) (cl:read-byte istream))
      (cl:setf (cl:slot-value msg 'angles_tried) (cl:if (cl:< unsigned 2147483648) unsigned (cl:- unsigned 4294967296))))
    (cl:let ((__ros_str_len 0))
      (cl:setf (cl:ldb (cl:byte 8 0) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:slot-value msg 'message) (cl:make-string __ros_str_len))
      (cl:dotimes (__ros_str_idx __ros_str_len msg)
        (cl:setf (cl:char (cl:slot-value msg 'message) __ros_str_idx) (cl:code-char (cl:read-byte istream)))))
  msg
)
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql '<PlanBenchmark-response>)))
  "Returns string type for a service object of type '<PlanBenchmark-response>"
  "xarm_pick_place/PlanBenchmarkResponse")
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql 'PlanBenchmark-response)))
  "Returns string type for a service object of type 'PlanBenchmark-response"
  "xarm_pick_place/PlanBenchmarkResponse")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql '<PlanBenchmark-response>)))
  "Returns md5sum for a message object of type '<PlanBenchmark-response>"
  "3d42a4995ca7ee955d9d17622539ced8")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql 'PlanBenchmark-response)))
  "Returns md5sum for a message object of type 'PlanBenchmark-response"
  "3d42a4995ca7ee955d9d17622539ced8")
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql '<PlanBenchmark-response>)))
  "Returns full string definition for message of type '<PlanBenchmark-response>"
  (cl:format cl:nil "bool success~%string response_type~%float32 planning_time_s~%int32 angles_tried~%string message~%~%~%~%"))
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql 'PlanBenchmark-response)))
  "Returns full string definition for message of type 'PlanBenchmark-response"
  (cl:format cl:nil "bool success~%string response_type~%float32 planning_time_s~%int32 angles_tried~%string message~%~%~%~%"))
(cl:defmethod roslisp-msg-protocol:serialization-length ((msg <PlanBenchmark-response>))
  (cl:+ 0
     1
     4 (cl:length (cl:slot-value msg 'response_type))
     4
     4
     4 (cl:length (cl:slot-value msg 'message))
))
(cl:defmethod roslisp-msg-protocol:ros-message-to-list ((msg <PlanBenchmark-response>))
  "Converts a ROS message object to a list"
  (cl:list 'PlanBenchmark-response
    (cl:cons ':success (success msg))
    (cl:cons ':response_type (response_type msg))
    (cl:cons ':planning_time_s (planning_time_s msg))
    (cl:cons ':angles_tried (angles_tried msg))
    (cl:cons ':message (message msg))
))
(cl:defmethod roslisp-msg-protocol:service-request-type ((msg (cl:eql 'PlanBenchmark)))
  'PlanBenchmark-request)
(cl:defmethod roslisp-msg-protocol:service-response-type ((msg (cl:eql 'PlanBenchmark)))
  'PlanBenchmark-response)
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql 'PlanBenchmark)))
  "Returns string type for a service object of type '<PlanBenchmark>"
  "xarm_pick_place/PlanBenchmark")
; Auto-generated. Do not edit!


(cl:in-package yolo_detection-srv)


;//! \htmlinclude GetObjectPose-request.msg.html

(cl:defclass <GetObjectPose-request> (roslisp-msg-protocol:ros-message)
  ((object_name
    :reader object_name
    :initarg :object_name
    :type cl:string
    :initform "")
   (timeout
    :reader timeout
    :initarg :timeout
    :type cl:float
    :initform 0.0))
)

(cl:defclass GetObjectPose-request (<GetObjectPose-request>)
  ())

(cl:defmethod cl:initialize-instance :after ((m <GetObjectPose-request>) cl:&rest args)
  (cl:declare (cl:ignorable args))
  (cl:unless (cl:typep m 'GetObjectPose-request)
    (roslisp-msg-protocol:msg-deprecation-warning "using old message class name yolo_detection-srv:<GetObjectPose-request> is deprecated: use yolo_detection-srv:GetObjectPose-request instead.")))

(cl:ensure-generic-function 'object_name-val :lambda-list '(m))
(cl:defmethod object_name-val ((m <GetObjectPose-request>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader yolo_detection-srv:object_name-val is deprecated.  Use yolo_detection-srv:object_name instead.")
  (object_name m))

(cl:ensure-generic-function 'timeout-val :lambda-list '(m))
(cl:defmethod timeout-val ((m <GetObjectPose-request>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader yolo_detection-srv:timeout-val is deprecated.  Use yolo_detection-srv:timeout instead.")
  (timeout m))
(cl:defmethod roslisp-msg-protocol:serialize ((msg <GetObjectPose-request>) ostream)
  "Serializes a message object of type '<GetObjectPose-request>"
  (cl:let ((__ros_str_len (cl:length (cl:slot-value msg 'object_name))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) __ros_str_len) ostream))
  (cl:map cl:nil #'(cl:lambda (c) (cl:write-byte (cl:char-code c) ostream)) (cl:slot-value msg 'object_name))
  (cl:let ((bits (roslisp-utils:encode-single-float-bits (cl:slot-value msg 'timeout))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) bits) ostream))
)
(cl:defmethod roslisp-msg-protocol:deserialize ((msg <GetObjectPose-request>) istream)
  "Deserializes a message object of type '<GetObjectPose-request>"
    (cl:let ((__ros_str_len 0))
      (cl:setf (cl:ldb (cl:byte 8 0) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:slot-value msg 'object_name) (cl:make-string __ros_str_len))
      (cl:dotimes (__ros_str_idx __ros_str_len msg)
        (cl:setf (cl:char (cl:slot-value msg 'object_name) __ros_str_idx) (cl:code-char (cl:read-byte istream)))))
    (cl:let ((bits 0))
      (cl:setf (cl:ldb (cl:byte 8 0) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) bits) (cl:read-byte istream))
    (cl:setf (cl:slot-value msg 'timeout) (roslisp-utils:decode-single-float-bits bits)))
  msg
)
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql '<GetObjectPose-request>)))
  "Returns string type for a service object of type '<GetObjectPose-request>"
  "yolo_detection/GetObjectPoseRequest")
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql 'GetObjectPose-request)))
  "Returns string type for a service object of type 'GetObjectPose-request"
  "yolo_detection/GetObjectPoseRequest")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql '<GetObjectPose-request>)))
  "Returns md5sum for a message object of type '<GetObjectPose-request>"
  "39b6e5a30770f1594647b7690d15c61a")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql 'GetObjectPose-request)))
  "Returns md5sum for a message object of type 'GetObjectPose-request"
  "39b6e5a30770f1594647b7690d15c61a")
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql '<GetObjectPose-request>)))
  "Returns full string definition for message of type '<GetObjectPose-request>"
  (cl:format cl:nil "# Service: GetObjectPose~%# 接收自然语言物体名称，返回该物体在 base_frame 下的 3D 坐标~%string object_name    # 要检测的物体名称（如 \"apple\", \"bottle\", \"person\"）~%float32 timeout       # 检测超时时间（秒）~%~%~%"))
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql 'GetObjectPose-request)))
  "Returns full string definition for message of type 'GetObjectPose-request"
  (cl:format cl:nil "# Service: GetObjectPose~%# 接收自然语言物体名称，返回该物体在 base_frame 下的 3D 坐标~%string object_name    # 要检测的物体名称（如 \"apple\", \"bottle\", \"person\"）~%float32 timeout       # 检测超时时间（秒）~%~%~%"))
(cl:defmethod roslisp-msg-protocol:serialization-length ((msg <GetObjectPose-request>))
  (cl:+ 0
     4 (cl:length (cl:slot-value msg 'object_name))
     4
))
(cl:defmethod roslisp-msg-protocol:ros-message-to-list ((msg <GetObjectPose-request>))
  "Converts a ROS message object to a list"
  (cl:list 'GetObjectPose-request
    (cl:cons ':object_name (object_name msg))
    (cl:cons ':timeout (timeout msg))
))
;//! \htmlinclude GetObjectPose-response.msg.html

(cl:defclass <GetObjectPose-response> (roslisp-msg-protocol:ros-message)
  ((success
    :reader success
    :initarg :success
    :type cl:boolean
    :initform cl:nil)
   (class_name
    :reader class_name
    :initarg :class_name
    :type cl:string
    :initform "")
   (x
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
    :initform 0.0)
   (confidence
    :reader confidence
    :initarg :confidence
    :type cl:float
    :initform 0.0))
)

(cl:defclass GetObjectPose-response (<GetObjectPose-response>)
  ())

(cl:defmethod cl:initialize-instance :after ((m <GetObjectPose-response>) cl:&rest args)
  (cl:declare (cl:ignorable args))
  (cl:unless (cl:typep m 'GetObjectPose-response)
    (roslisp-msg-protocol:msg-deprecation-warning "using old message class name yolo_detection-srv:<GetObjectPose-response> is deprecated: use yolo_detection-srv:GetObjectPose-response instead.")))

(cl:ensure-generic-function 'success-val :lambda-list '(m))
(cl:defmethod success-val ((m <GetObjectPose-response>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader yolo_detection-srv:success-val is deprecated.  Use yolo_detection-srv:success instead.")
  (success m))

(cl:ensure-generic-function 'class_name-val :lambda-list '(m))
(cl:defmethod class_name-val ((m <GetObjectPose-response>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader yolo_detection-srv:class_name-val is deprecated.  Use yolo_detection-srv:class_name instead.")
  (class_name m))

(cl:ensure-generic-function 'x-val :lambda-list '(m))
(cl:defmethod x-val ((m <GetObjectPose-response>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader yolo_detection-srv:x-val is deprecated.  Use yolo_detection-srv:x instead.")
  (x m))

(cl:ensure-generic-function 'y-val :lambda-list '(m))
(cl:defmethod y-val ((m <GetObjectPose-response>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader yolo_detection-srv:y-val is deprecated.  Use yolo_detection-srv:y instead.")
  (y m))

(cl:ensure-generic-function 'z-val :lambda-list '(m))
(cl:defmethod z-val ((m <GetObjectPose-response>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader yolo_detection-srv:z-val is deprecated.  Use yolo_detection-srv:z instead.")
  (z m))

(cl:ensure-generic-function 'confidence-val :lambda-list '(m))
(cl:defmethod confidence-val ((m <GetObjectPose-response>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader yolo_detection-srv:confidence-val is deprecated.  Use yolo_detection-srv:confidence instead.")
  (confidence m))
(cl:defmethod roslisp-msg-protocol:serialize ((msg <GetObjectPose-response>) ostream)
  "Serializes a message object of type '<GetObjectPose-response>"
  (cl:write-byte (cl:ldb (cl:byte 8 0) (cl:if (cl:slot-value msg 'success) 1 0)) ostream)
  (cl:let ((__ros_str_len (cl:length (cl:slot-value msg 'class_name))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) __ros_str_len) ostream))
  (cl:map cl:nil #'(cl:lambda (c) (cl:write-byte (cl:char-code c) ostream)) (cl:slot-value msg 'class_name))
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
  (cl:let ((bits (roslisp-utils:encode-single-float-bits (cl:slot-value msg 'confidence))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) bits) ostream))
)
(cl:defmethod roslisp-msg-protocol:deserialize ((msg <GetObjectPose-response>) istream)
  "Deserializes a message object of type '<GetObjectPose-response>"
    (cl:setf (cl:slot-value msg 'success) (cl:not (cl:zerop (cl:read-byte istream))))
    (cl:let ((__ros_str_len 0))
      (cl:setf (cl:ldb (cl:byte 8 0) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:slot-value msg 'class_name) (cl:make-string __ros_str_len))
      (cl:dotimes (__ros_str_idx __ros_str_len msg)
        (cl:setf (cl:char (cl:slot-value msg 'class_name) __ros_str_idx) (cl:code-char (cl:read-byte istream)))))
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
    (cl:let ((bits 0))
      (cl:setf (cl:ldb (cl:byte 8 0) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) bits) (cl:read-byte istream))
    (cl:setf (cl:slot-value msg 'confidence) (roslisp-utils:decode-single-float-bits bits)))
  msg
)
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql '<GetObjectPose-response>)))
  "Returns string type for a service object of type '<GetObjectPose-response>"
  "yolo_detection/GetObjectPoseResponse")
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql 'GetObjectPose-response)))
  "Returns string type for a service object of type 'GetObjectPose-response"
  "yolo_detection/GetObjectPoseResponse")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql '<GetObjectPose-response>)))
  "Returns md5sum for a message object of type '<GetObjectPose-response>"
  "39b6e5a30770f1594647b7690d15c61a")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql 'GetObjectPose-response)))
  "Returns md5sum for a message object of type 'GetObjectPose-response"
  "39b6e5a30770f1594647b7690d15c61a")
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql '<GetObjectPose-response>)))
  "Returns full string definition for message of type '<GetObjectPose-response>"
  (cl:format cl:nil "bool success          # 检测是否成功~%string class_name     # 实际检测到的类别~%float32 x             # 物体在 base_frame 下的 X 坐标（米）~%float32 y             # 物体在 base_frame 下的 Y 坐标（米）~%float32 z             # 物体在 base_frame 下的 Z 坐标（米）~%float32 confidence     # 检测置信度~%~%~%~%"))
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql 'GetObjectPose-response)))
  "Returns full string definition for message of type 'GetObjectPose-response"
  (cl:format cl:nil "bool success          # 检测是否成功~%string class_name     # 实际检测到的类别~%float32 x             # 物体在 base_frame 下的 X 坐标（米）~%float32 y             # 物体在 base_frame 下的 Y 坐标（米）~%float32 z             # 物体在 base_frame 下的 Z 坐标（米）~%float32 confidence     # 检测置信度~%~%~%~%"))
(cl:defmethod roslisp-msg-protocol:serialization-length ((msg <GetObjectPose-response>))
  (cl:+ 0
     1
     4 (cl:length (cl:slot-value msg 'class_name))
     4
     4
     4
     4
))
(cl:defmethod roslisp-msg-protocol:ros-message-to-list ((msg <GetObjectPose-response>))
  "Converts a ROS message object to a list"
  (cl:list 'GetObjectPose-response
    (cl:cons ':success (success msg))
    (cl:cons ':class_name (class_name msg))
    (cl:cons ':x (x msg))
    (cl:cons ':y (y msg))
    (cl:cons ':z (z msg))
    (cl:cons ':confidence (confidence msg))
))
(cl:defmethod roslisp-msg-protocol:service-request-type ((msg (cl:eql 'GetObjectPose)))
  'GetObjectPose-request)
(cl:defmethod roslisp-msg-protocol:service-response-type ((msg (cl:eql 'GetObjectPose)))
  'GetObjectPose-response)
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql 'GetObjectPose)))
  "Returns string type for a service object of type '<GetObjectPose>"
  "yolo_detection/GetObjectPose")
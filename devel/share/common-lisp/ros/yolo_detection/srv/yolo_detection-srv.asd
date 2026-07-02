
(cl:in-package :asdf)

(defsystem "yolo_detection-srv"
  :depends-on (:roslisp-msg-protocol :roslisp-utils )
  :components ((:file "_package")
    (:file "GetObjectPose" :depends-on ("_package_GetObjectPose"))
    (:file "_package_GetObjectPose" :depends-on ("_package"))
  ))
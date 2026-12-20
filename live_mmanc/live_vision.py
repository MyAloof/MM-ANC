"""Show the latest real wrist image, and retain the separate RGB-D decision frame.
No simulator truth, image files or labels from the trial design supply detections.
"""
import base64, json, time, os
from pathlib import Path
import cv2, numpy as np, rospy
from sensor_msgs.msg import Image
from visualization_msgs.msg import Marker, MarkerArray
import wrist_rgbd as camera

HERE=Path(__file__).resolve().parent
PHASE=('Settling','Navigation','Observation','Docking','Approach','Descent','Closing',
       'Lifting','Holding','Backing out','Carrying','Final approach','Lowering','Releasing',
       'Withdrawal','Clearing table','Stowing','Returning','Home')
INK=(12,30,47)
AQUA=(112,248,206)
def encode(im):
    ok,buf=cv2.imencode('.png',cv2.cvtColor(im,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_PNG_COMPRESSION,1])
    if not ok:raise RuntimeError('Cannot encode the camera preview')
    return base64.b64encode(buf).decode('ascii')
def annotate(rgb,boxes):
    # Copy to leave the detector input and saved evidence untouched.
    im=rgb.copy();names=[]
    for name,prob,rect in boxes:
        if prob<.25:continue
        x,y,r,b=[int(round(t)) for t in rect]
        label='%s %.1f%%'%(name,prob*100);names.append(label)
        c=AQUA if name=='apple' else (255,193,83)
        cv2.rectangle(im,(x,y),(r,b),INK,8,cv2.LINE_AA)
        cv2.rectangle(im,(x,y),(r,b),c,4,cv2.LINE_AA)
        w=cv2.getTextSize(label,cv2.FONT_HERSHEY_SIMPLEX,.88,2)[0][0]+18
        x=max(0,min(x,640-w));y=y-35 if y>=35 else min(444,y+3)
        cv2.rectangle(im,(x,y),(x+w,y+34),c,-1)
        cv2.putText(im,label,(x+8,y+25),cv2.FONT_HERSHEY_SIMPLEX,.88,INK,2,cv2.LINE_AA)
    return im,(', '.join(names) or 'No box above 25%')

class Preview:
    def __init__(self,station):
        self.S=station
        self.images=rospy.Publisher('/mmanc/vision/annotated',Image,queue_size=1,latch=True)
        self.points=rospy.Publisher('/mmanc/vision/target',MarkerArray,queue_size=1,latch=True)
        self.serial=0;self.reset()
    def reset(self):
        self.last=-1.;self.next=0.;self.count=0;self.detected=0
        self.pick='';self.lock='No frame selected';self.position='';self.marker(None)
    def marker(self,point,caption=''):
        self.active=point is not None
        arr=MarkerArray()
        for k in (0,1):
            m=Marker();m.header.frame_id='map';m.ns='wrist_estimate';m.id=k
            m.action=Marker.ADD if self.active else Marker.DELETE
            m.type=Marker.TEXT_VIEW_FACING if k else Marker.ARROW
            m.pose.orientation.w=1.;m.color.r,m.color.g,m.color.b,m.color.a=.27,1.,.79,1.
            if self.active:
                m.pose.position.x,m.pose.position.y,m.pose.position.z=point
                m.pose.position.z+=.31 if k else .26
                if k:
                    m.text=caption;m.scale.z=.045
                else:
                    m.pose.orientation.y=m.pose.orientation.w=2**-.5
                    m.scale.x,m.scale.y,m.scale.z=.15,.014,.026
            arr.markers.append(m)
        self.points.publish(arr)
    def publish(self,rgb,boxes,stamp,phase,decision=False):
        self.serial+=1
        frame,score=annotate(rgb,boxes)
        label=('PICK' if decision else 'LIVE')+'   /   %.3f s'%stamp
        if decision:self.pick=encode(frame)
        payload=dict(serial=self.serial,live=encode(frame),stamp=label,score=score,pick=self.pick,
                     position=self.position,lock=self.lock,task=PHASE[phase] if self.count else 'Ready')
        buf=self.S.tmp/'pending.json'
        buf.write_text(json.dumps(payload))
        os.replace(buf,self.S.tmp/'vision.json')
        panel=np.empty((568,640,3),np.uint8);panel[:]=INK;panel[44:524]=frame
        cv2.putText(panel,'YOLOv8n   /   '+label,(14,31),0,.88,AQUA,2,cv2.LINE_AA)
        cv2.putText(panel,score,(14,555),0,.9,(240,247,255),2,cv2.LINE_AA)
        msg=Image();msg.header.stamp=rospy.Time.from_sec(stamp);msg.header.frame_id='camera_link'
        msg.height,msg.width=panel.shape[:2];msg.encoding='rgb8';msg.step=3*msg.width
        msg.data=panel.tobytes();self.images.publish(msg)
    def feed(self,phase,force=False):
        if self.active and phase>=7:self.marker(None)
        if not force and time.monotonic()<self.next:return
        msg=self.S.view.cam.get('rgb')
        if msg is None or msg.header.stamp.to_sec()==self.last:return
        assert msg.encoding in ('rgb8','bgr8') and (msg.width,msg.height)==(640,480)
        rgb=np.frombuffer(msg.data,np.uint8).reshape(msg.height,msg.width,3)
        if msg.encoding=='bgr8':rgb=rgb[:,:,::-1].copy()
        self.last=msg.header.stamp.to_sec()
        boxes=camera.yolo(self.S,rgb,HERE/'models/wrist.pt')
        self.count+=1;self.detected+=int(any(b[1]>=.25 for b in boxes))
        self.publish(rgb,boxes,self.last,phase)
        self.next=time.monotonic()+.085
    def decision(self,rgb,m,point=None,error=None):
        if point is None:
            self.lock='Rejected  /  %.3f s'%m['stamp'];self.position=str(error)
        else:
            self.lock='Accepted  /  %.3f s'%m['stamp']
            self.position='Map position (m)\n%+.3f   %+.3f   %.3f'%tuple(point)
            self.marker(point,m['object']+'  RGB-D')
        self.publish(rgb,m['boxes'],m['stamp'],2,True)
        # A short viewing pause with no physics steps. The live feed resumes on motion.
        for _ in range(18):
            self.S.check();time.sleep(.1)
    def summary(self):
        return dict(preview_frames=self.count,frames_with_boxes=self.detected,decision=self.lock,
                    rviz_subscribers=self.images.get_num_connections())


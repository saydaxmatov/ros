#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import UInt8MultiArray
from cv_bridge import CvBridge
from ultralytics import YOLO
import os
import struct

class YOLONode(Node):
    def __init__(self):
        super().__init__('yolo_node')
        
        home_dir = os.path.expanduser('~')
        self.declare_parameter('model_path', f'{home_dir}/ros2_ws/src/my_robot_vision/resource/best.pt')
        self.declare_parameter('conf_threshold', 0.2)
        self.declare_parameter('iou_threshold', 0.6)
        
        model_path = self.get_parameter('model_path').value
        self.conf_thresh = self.get_parameter('conf_threshold').value
        self.iou_thresh = self.get_parameter('iou_threshold').value
        
        if not os.path.exists(model_path):
            self.get_logger().error(f"Model topilmadi: {model_path}")
            return
        
        self.model = YOLO(model_path)
        self.get_logger().info(f"Model yuklandi: {model_path}")
        
        self.bridge = CvBridge()
        self.subscription = self.create_subscription(Image, '/camera/image_raw', self.image_callback, 10)
        self.publisher = self.create_publisher(UInt8MultiArray, '/tomatoes/detections', 10)
        
        self.get_logger().info("YOLO Node ishga tushdi")
        self.frame_count = 0
    
    def detect_tomatoes(self, results):
        tomatoes = []
        for box in results[0].boxes:
            conf = box.conf[0].item()
            cls_id = int(box.cls[0].item())
            cls_name = results[0].names[cls_id].lower()
            
            if 'ripe' in cls_name or 'apple' in cls_name:
                rip_code = 0x01
            else:
                rip_code = 0x01
            
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            x_center = int((x1 + x2) / 2)
            y_center = int((y1 + y2) / 2)
            
            x_bytes = struct.pack('<H', x_center)
            y_bytes = struct.pack('<H', y_center)
            tomatoes.append([rip_code, x_bytes[0], x_bytes[1], y_bytes[0], y_bytes[1]])
        return tomatoes
    
    def image_callback(self, msg):
        self.frame_count += 1
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            results = self.model.predict(frame, conf=self.conf_thresh, iou=self.iou_thresh, verbose=False)
            tomatoes = self.detect_tomatoes(results)
            count = len(tomatoes)
            
            data_bytes = [count]
            for t in tomatoes[:255]:
                data_bytes.extend(t)
            
            msg_out = UInt8MultiArray()
            msg_out.data = data_bytes
            self.publisher.publish(msg_out)
            
            if count > 0:
                self.get_logger().info(f"{count} ta aniqlandi (kadr: {self.frame_count})")
        except Exception as e:
            self.get_logger().error(f"Xatolik: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = YOLONode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()

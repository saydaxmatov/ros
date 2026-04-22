#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import os
from datetime import datetime

class CameraNode(Node):
    def __init__(self):
        super().__init__('camera_node')
        
        self.declare_parameter('camera_id', 0)
        self.declare_parameter('frame_width', 640)
        self.declare_parameter('frame_height', 480)
        self.declare_parameter('save_images', True)
        self.declare_parameter('save_interval_seconds', 60)
        
        home_dir = os.path.expanduser('~')
        self.declare_parameter('save_directory', f'{home_dir}/ros2_ws/captured_images')
        
        camera_id = self.get_parameter('camera_id').value
        self.frame_width = self.get_parameter('frame_width').value
        self.frame_height = self.get_parameter('frame_height').value
        self.save_images = self.get_parameter('save_images').value
        self.save_interval = self.get_parameter('save_interval_seconds').value
        self.save_dir = self.get_parameter('save_directory').value
        
        self.cap = cv2.VideoCapture(camera_id)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.frame_width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.frame_height)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        if not self.cap.isOpened():
            self.get_logger().error(f"Kamera {camera_id} ochilmadi!")
            return
        
        self.get_logger().info(f"Kamera {camera_id} ochildi ({self.frame_width}x{self.frame_height})")
        
        self.bridge = CvBridge()
        self.publisher = self.create_publisher(Image, '/camera/image_raw', 10)
        self.create_timer(0.1, self.capture_callback)
        
        if self.save_images:
            os.makedirs(self.save_dir, exist_ok=True)
            self.last_save_time = self.get_clock().now().nanoseconds / 1e9
            self.create_timer(1.0, self.check_save_image)
            self.get_logger().info(f"Rasmlar har {self.save_interval} sekundda saqlanadi: {self.save_dir}")
    
    def capture_callback(self):
        ret, frame = self.cap.read()
        if not ret:
            return
        
        ros_image = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
        ros_image.header.stamp = self.get_clock().now().to_msg()
        ros_image.header.frame_id = 'camera'
        self.publisher.publish(ros_image)
    
    def check_save_image(self):
        current_time = self.get_clock().now().nanoseconds / 1e9
        if current_time - self.last_save_time >= self.save_interval:
            ret, frame = self.cap.read()
            if ret:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{self.save_dir}/frame_{timestamp}.jpg"
                cv2.imwrite(filename, frame)
                self.get_logger().info(f"Rasm saqlandi: {filename}")
                self.last_save_time = current_time
    
    def destroy_node(self):
        self.cap.release()
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    node = CameraNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()

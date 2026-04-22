#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge
import cv2
import numpy as np

class QRNode(Node):
    def __init__(self):
        super().__init__('qr_node')
        
        self.bridge = CvBridge()
        
        # Subscriber
        self.subscription = self.create_subscription(
            Image, 
            '/camera/image_raw', 
            self.image_callback, 
            10
        )
        
        # Publisher
        self.publisher = self.create_publisher(String, '/qr/data', 10)
        
        self.get_logger().info("🔍 QR Node ishga tushdi")
    
    def read_qr_ultra_reliable(self, frame):
        """QR kodni o'qish (4 xil usul)"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Usul 1: Original
        data, bbox, _ = cv2.QRCodeDetector().detectAndDecode(gray)
        if data:
            return data
        
        # Usul 2: CLAHE
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(16,16))
        enhanced = clahe.apply(gray)
        data, bbox, _ = cv2.QRCodeDetector().detectAndDecode(enhanced)
        if data:
            return data
        
        # Usul 3: Otsu
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        data, bbox, _ = cv2.QRCodeDetector().detectAndDecode(thresh)
        if data:
            return data
        
        return None
    
    def image_callback(self, msg):
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            
            qr_data = self.read_qr_ultra_reliable(frame)
            
            if qr_data:
                msg_out = String()
                msg_out.data = qr_data
                self.publisher.publish(msg_out)
                self.get_logger().info(f"✅ QR topildi: {qr_data}")
                
        except Exception as e:
            self.get_logger().error(f"QR xatosi: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = QRNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()

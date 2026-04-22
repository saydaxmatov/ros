#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge
import socket
import threading
import cv2
import struct
import os
from datetime import datetime
from flask import Flask, Response

class WiFiNode(Node):
    def __init__(self):
        super().__init__('wifi_node')
        
        # Parametrlar
        self.declare_parameter('wifi_host', '192.168.1.100')
        self.declare_parameter('wifi_port', 5000)
        self.declare_parameter('http_port', 2002)
        self.declare_parameter('send_interval', 60)  # har 60 sekundda avtomatik yuborish
        
        self.wifi_host = self.get_parameter('wifi_host').value
        self.wifi_port = self.get_parameter('wifi_port').value
        self.http_port = self.get_parameter('http_port').value
        self.send_interval = self.get_parameter('send_interval').value
        
        self.bridge = CvBridge()
        self.latest_frame = None
        self.latest_frame_jpeg = None
        
        # Subscriber - kameradan rasm olish
        self.subscription = self.create_subscription(
            Image, 
            '/camera/image_raw', 
            self.image_callback, 
            10
        )
        
        # Publisher - WiFi holati
        self.status_pub = self.create_publisher(String, '/wifi/status', 10)
        
        # HTTP server uchun thread
        self.http_thread = threading.Thread(target=self.run_http_server, daemon=True)
        self.http_thread.start()
        
        # Rasm saqlash uchun papka
        home_dir = os.path.expanduser('~')
        self.save_dir = f'{home_dir}/ros2_ws/wifi_images'
        os.makedirs(self.save_dir, exist_ok=True)
        
        # Avtomatik yuborish timer
        self.create_timer(self.send_interval, self.auto_send_photo)
        
        self.get_logger().info("🚀 WiFi Node ishga tushdi")
        self.get_logger().info(f"📡 HTTP server: http://localhost:{self.http_port}/photo")
        self.get_logger().info(f"📡 WiFi socket: {self.wifi_host}:{self.wifi_port}")
        self.get_logger().info(f"📸 Rasmlar har {self.send_interval} sekundda avtomatik yuboriladi")
    
    def image_callback(self, msg):
        """Kameradan rasmni saqlash"""
        try:
            self.latest_frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            self.latest_frame_jpeg = self.encode_frame_to_jpeg(self.latest_frame)
        except Exception as e:
            self.get_logger().error(f"Rasm qayta ishlash xatosi: {e}")
    
    def encode_frame_to_jpeg(self, frame, quality=80):
        """Rasmni JPEG formatiga o'tkazish"""
        ok, buf = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
        if not ok:
            return None
        return buf.tobytes()
    
    def send_frame_over_tcp(self, frame):
        """TCP socket orqali rasm yuborish"""
        jpeg_data = self.encode_frame_to_jpeg(frame)
        if jpeg_data is None:
            self.get_logger().error("JPEG kodlash xatosi")
            return False
        
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(5)
            s.connect((self.wifi_host, self.wifi_port))
            
            length = len(jpeg_data)
            s.sendall(length.to_bytes(4, 'big'))
            s.sendall(jpeg_data)
            
            self.get_logger().info(f"📸 Rasm yuborildi: {length} bayt -> {self.wifi_host}:{self.wifi_port}")
            
            # Holatni publish qilish
            status_msg = String()
            status_msg.data = f"sent: {length} bytes to {self.wifi_host}"
            self.status_pub.publish(status_msg)
            
            s.close()
            return True
            
        except socket.timeout:
            self.get_logger().error("❌ WiFi ulanish vaqti tugadi")
            return False
        except ConnectionRefusedError:
            self.get_logger().error(f"❌ Ulanish rad etildi: {self.wifi_host}:{self.wifi_port}")
            return False
        except Exception as e:
            self.get_logger().error(f"❌ WiFi xatosi: {e}")
            return False
    
    def save_photo_locally(self, frame):
        """Rasmni lokal papkaga saqlash"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{self.save_dir}/wifi_photo_{timestamp}.jpg"
        cv2.imwrite(filename, frame)
        self.get_logger().info(f"💾 Rasm lokal saqlandi: {filename}")
        return filename
    
    def auto_send_photo(self):
        """Avtomatik ravishda rasm yuborish (har 60 sekund)"""
        if self.latest_frame is not None:
            self.get_logger().info("📸 Avtomatik rasm yuborish...")
            self.send_frame_over_tcp(self.latest_frame)
            self.save_photo_locally(self.latest_frame)
        else:
            self.get_logger().warn("⚠️ Hali rasm mavjud emas")
    
    def send_photo_command(self):
        """UART orqali buyruq kelganda rasm yuborish"""
        if self.latest_frame is not None:
            self.get_logger().info("📸 Buyruq bo'yicha rasm yuborish...")
            return self.send_frame_over_tcp(self.latest_frame)
        else:
            self.get_logger().warn("⚠️ Rasm mavjud emas")
            return False
    
    def run_http_server(self):
        """Flask HTTP server - rasmni web orqali ko'rish uchun"""
        app = Flask(__name__)
        
        @app.route('/photo')
        def get_photo():
            if self.latest_frame_jpeg is None:
                return "No photo available", 404
            return Response(self.latest_frame_jpeg, mimetype='image/jpeg')
        
        @app.route('/')
        def index():
            return '''
            <html>
            <head><title>Robot Vision - WiFi Camera</title></head>
            <body>
                <h1>Robot Vision Camera</h1>
                <img src="/photo" width="640" height="480">
                <p>Auto refresh: <span id="countdown">60</span> seconds</p>
                <script>
                    let countdown = 60;
                    setInterval(() => {
                        countdown--;
                        if(countdown < 0) countdown = 60;
                        document.getElementById('countdown').innerHTML = countdown;
                    }, 1000);
                    setInterval(() => {
                        location.reload();
                    }, 60000);
                </script>
            </body>
            </html>
            '''
        
        app.run(host='0.0.0.0', port=self.http_port, debug=False, use_reloader=False)
    
    def destroy_node(self):
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    node = WiFiNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()

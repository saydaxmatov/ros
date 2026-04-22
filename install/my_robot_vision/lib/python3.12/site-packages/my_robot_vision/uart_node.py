#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import UInt8MultiArray, String
import time
import threading
import sys

class UARTNode(Node):
    def __init__(self):
        super().__init__('uart_node')
        
        self.declare_parameter('uart_port', '/dev/ttyUSB0')
        self.declare_parameter('baudrate', 9600)
        self.declare_parameter('simulate_mode', True)
        
        port = self.get_parameter('uart_port').value
        baud = self.get_parameter('baudrate').value
        self.simulate_mode = self.get_parameter('simulate_mode').value
        
        self.ser = None
        
        if not self.simulate_mode:
            try:
                import serial
                self.ser = serial.Serial(port=port, baudrate=baud, timeout=0.1)
                self.get_logger().info(f"✅ UART {port} da ochildi")
            except Exception as e:
                self.get_logger().error(f"❌ UART xatosi: {e}")
                self.simulate_mode = True
        
        if self.simulate_mode:
            self.get_logger().info("🖥️ SIMULYATSIYA REJIMI")
        
        # Subscriberlar
        self.tomato_sub = self.create_subscription(
            UInt8MultiArray, '/tomatoes/detections', self.tomato_callback, 10)
        self.qr_sub = self.create_subscription(
            String, '/qr/data', self.qr_callback, 10)
        
        # WiFi node bilan bog'lanish uchun publisher
        self.wifi_cmd_pub = self.create_publisher(String, '/wifi/send_command', 10)
        
        self.running = True
        self.uart_thread = threading.Thread(target=self.read_uart)
        self.uart_thread.daemon = True
        self.uart_thread.start()
        
        self.last_tomatoes = None
        self.last_qr_code = None
        
        self.get_logger().info("🚀 UART Node ishga tushdi")
        self.get_logger().info("   Komandalar: 10(pomidor), 20(QR), 30(Ping), 50(Rasm)")
    
    def send_response(self, cmd, data_bytes=[]):
        response = bytearray([0x01, 0x01, cmd]) + bytearray(data_bytes) + bytearray([0xBB, 0xBB])
        if self.ser and not self.simulate_mode:
            self.ser.write(response)
        else:
            hex_str = ' '.join(f'{b:02X}' for b in response)
            self.get_logger().info(f"📤 [SIM] Javob: {hex_str}")
    
    def handle_ping(self):
        self.get_logger().info("🏓 Ping")
        self.send_response(0x30, [0x01])
    
    def handle_tomato(self):
        self.get_logger().info("🍅 Pomidor deteksiyasi")
        if self.last_tomatoes:
            self.send_response(0x10, list(self.last_tomatoes))
            self.get_logger().info(f"🍅 {self.last_tomatoes[0]} ta pomidor")
        else:
            self.send_response(0x10, [0x00])
            self.get_logger().info("🍅 Pomidor topilmadi")
    
    def handle_qr(self):
        self.get_logger().info("🔍 QR o'qish")
        if self.last_qr_code:
            qr_lower = self.last_qr_code.lower()
            if 'pomidor' in qr_lower or 'tomato' in qr_lower:
                code = 0x01
            else:
                code = 0x00
            self.send_response(0x20, [code])
            self.get_logger().info(f"✅ QR: {self.last_qr_code}")
        else:
            self.send_response(0x20, [0x00])
            self.get_logger().info("❌ QR topilmadi")
    
    def handle_photo(self):
        """Komanda 0x50 - Rasm yuborish"""
        self.get_logger().info("📸 Rasm yuborish komandasi")
        
        # WiFi node'ga buyruq yuborish
        cmd = String()
        cmd.data = "send_photo"
        self.wifi_cmd_pub.publish(cmd)
        
        self.send_response(0x50, [0x01])
        self.get_logger().info("✅ Rasm yuborish buyrug'i yuborildi")
    
    def read_uart(self):
        state = 0
        cmd = 0
        
        if self.simulate_mode:
            self.get_logger().info("")
            self.get_logger().info("📝 Komandalar: 10, 20, 30, 50")
            while self.running:
                try:
                    cmd_input = input("Komanda: ").strip()
                    if cmd_input == '10':
                        self.handle_tomato()
                    elif cmd_input == '20':
                        self.handle_qr()
                    elif cmd_input == '30':
                        self.handle_ping()
                    elif cmd_input == '50':
                        self.handle_photo()
                    elif cmd_input == 'exit':
                        break
                except Exception as e:
                    self.get_logger().error(f"Xatolik: {e}")
            return
        
        while self.running:
            try:
                if self.ser and self.ser.in_waiting > 0:
                    b = ord(self.ser.read(1))
                    if state == 0 and b == 0x01:
                        state = 1
                    elif state == 1 and b == 0x01:
                        state = 2
                    elif state == 2:
                        cmd = b
                        state = 3
                    elif state == 3 and b == 0xBB:
                        state = 4
                    elif state == 4 and b == 0xBB:
                        self.get_logger().info(f"📨 Komanda: 0x{cmd:02X}")
                        if cmd == 0x10:
                            self.handle_tomato()
                        elif cmd == 0x20:
                            self.handle_qr()
                        elif cmd == 0x30:
                            self.handle_ping()
                        elif cmd == 0x50:
                            self.handle_photo()
                        state = 0
                    else:
                        state = 0
            except Exception as e:
                self.get_logger().error(f"UART xatosi: {e}")
            time.sleep(0.01)
    
    def tomato_callback(self, msg):
        self.last_tomatoes = msg.data
    
    def qr_callback(self, msg):
        self.last_qr_code = msg.data
    
    def destroy_node(self):
        self.running = False
        if self.ser:
            self.ser.close()
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    node = UARTNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()

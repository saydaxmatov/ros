# ROS2 Agrobot Vision Nodes

Kamera, YOLO object detection, QR code, UART, WiFi uchun ROS2 node'lari.

## Setup
\`\`\`bash
mkdir -p ros2_ws/src
cd ros2_ws/src
git clone https://github.com/saydaxmatov/ros.git
cd ..
colcon build --symlink-install
source install/setup.bash
\`\`\`

## Node'lar
- \`ros2 run my_robot_vision camera_node\`
- \`ros2 run my_robot_vision yolo_node\` 
- \`ros2 run my_robot_vision qr_node\`
- \`ros2 run my_robot_vision uart_node\`
- \`ros2 run my_robot_vision wifi_node\`

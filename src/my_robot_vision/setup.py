from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'my_robot_vision'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'resource'), glob('resource/*.pt')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='rustam',
    maintainer_email='rustam@example.com',
    description='Robot vision package',
    license='Apache License 2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'camera_node = my_robot_vision.camera_node:main',
            'yolo_node = my_robot_vision.yolo_node:main',
            'qr_node = my_robot_vision.qr_node:main',
            'uart_node = my_robot_vision.uart_node:main',
            'wifi_node = my_robot_vision.wifi_node:main',
        ],
    },
)

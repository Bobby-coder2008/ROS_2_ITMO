import math
import rclpy

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image, LaserScan
from geometry_msgs.msg import Twist


class Controller(Node):
    def __init__(self):
        super().__init__('lab5_controller')

        self.scan = None
        self.scan_time = None
        self.image_time = None
        self.error = None
        self.finished = False
        self.mode = None

        self.pub = self.create_publisher(
            Twist, '/cmd_vel', 10
        )

        self.create_subscription(
            Image, '/camera/image_raw',
            self.camera_cb, qos_profile_sensor_data
        )

        self.create_subscription(
            LaserScan, '/scan',
            self.scan_cb, qos_profile_sensor_data
        )

        self.create_timer(0.1, self.control_step)
        self.get_logger().info('LAB5 CONTROLLER STARTED')

    def camera_cb(self, msg):
        encoding = msg.encoding.lower()

        if encoding not in (
            'rgb8', 'bgr8', 'rgba8', 'bgra8'
        ):
            self.image_time = None
            self.get_logger().warning(
                'Unsupported image encoding: ' + encoding,
                throttle_duration_sec=5.0
            )
            return

        channels = 4 if 'a8' in encoding else 3
        data = memoryview(msg.data)

        count = 0
        sum_x = 0

        for y in range(0, msg.height, 4):
            for x in range(0, msg.width, 4):
                i = y * msg.step + x * channels

                if encoding.startswith('rgb'):
                    r, g, b = data[i:i+3]
                else:
                    b, g, r = data[i:i+3]

                if r > 90 and r > 1.5*g and r > 1.5*b:
                    count += 1
                    sum_x += x

        self.error = None

        if count >= 12:
            center = sum_x / count
            self.error = (
                center - msg.width / 2
            ) / (msg.width / 2)

        self.image_time = self.get_clock().now()

    def scan_cb(self, msg):
        self.scan = msg
        self.scan_time = self.get_clock().now()

    def sector(self, center, half_width):
        values = []

        for i, distance in enumerate(self.scan.ranges):
            angle = (
                self.scan.angle_min
                + i * self.scan.angle_increment
            )

            delta = math.atan2(
                math.sin(angle - center),
                math.cos(angle - center)
            )

            if (
                abs(delta) <= half_width
                and math.isfinite(distance)
                and self.scan.range_min <= distance
                <= self.scan.range_max
            ):
                values.append(distance)

        return min(values, default=self.scan.range_max)

    def send(self, mode, v=0.0, w=0.0):
        cmd = Twist()
        cmd.linear.x = float(v)
        cmd.angular.z = float(w)
        self.pub.publish(cmd)

        if self.mode != mode:
            self.get_logger().info(mode)
            self.mode = mode

    def control_step(self):
        now = self.get_clock().now()

        if self.finished:
            self.send('TARGET_REACHED')
            return

        if self.scan_time is None or self.image_time is None:
            self.send('WAITING_FOR_SENSORS')
            return

        if any(
            abs((now - t).nanoseconds) > 800000000
            for t in (self.scan_time, self.image_time)
        ):
            self.send('WAITING_FOR_SENSORS')
            return

        front = self.sector(0, math.radians(15))

        if (
            self.error is not None
            and abs(self.error) < 0.18
            and front <= 0.40
        ):
            self.finished = True
            self.send('TARGET_REACHED')

        elif front < 0.24:
            left = self.sector(
                math.pi / 4, math.pi / 6
            )
            right = self.sector(
                -math.pi / 4, math.pi / 6
            )
            self.send(
                'AVOID_OBSTACLE',
                0, 0.6 if left >= right else -0.6
            )

        elif self.error is None:
            self.send('SEARCH_CONE', 0, 0.45)

        elif abs(self.error) > 0.20:
            self.send(
                'ALIGN_CONE', 0, -0.9 * self.error
            )

        else:
            speed = min(
                0.16, max(0.035, 0.5 * (front - 0.40))
            )
            self.send(
                'APPROACH_CONE',
                speed, -0.9 * self.error
            )


def main(args=None):
    rclpy.init(args=args)
    node = Controller()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            node.pub.publish(Twist())

        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import Float64MultiArray

from .kinematics import wheel_velocities


class DiffDriveController(Node):
    def __init__(self):
        super().__init__('diff_drive_controller')
        self.declare_parameter('wheel_radius', 0.05)
        self.declare_parameter('wheel_separation', 0.19)
        self.radius = self.get_parameter('wheel_radius').value
        self.separation = self.get_parameter('wheel_separation').value
        wheel_velocities(0.0, 0.0, self.radius, self.separation)
        self.publisher = self.create_publisher(
            Float64MultiArray, '/velocity_controller/commands', 10)
        self.subscription = self.create_subscription(
            Twist, '/cmd_vel', self.cmd_vel_callback, 10)
        self.get_logger().info('Listening on /cmd_vel; wheel order: left, right')

    def cmd_vel_callback(self, msg):
        command = Float64MultiArray()
        try:
            left, right = wheel_velocities(
                msg.linear.x, msg.angular.z, self.radius, self.separation)
            command.data = [left, right]
        except ValueError as exc:
            self.get_logger().warning(str(exc))
            command.data = [0.0, 0.0]
        self.publisher.publish(command)


def main(args=None):
    rclpy.init(args=args)
    node = DiffDriveController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, SetEnvironmentVariable
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
import xacro


def generate_launch_description():
    pkg = get_package_share_directory('my_best_robot_simulation_setup')
    gz = get_package_share_directory('ros_gz_sim')
    worlds = os.path.join(pkg, 'worlds')
    description = xacro.process_file(os.path.join(pkg, 'urdf', 'robot_model.xacro')).toxml()
    return LaunchDescription([
        DeclareLaunchArgument('rviz', default_value='true'),
        DeclareLaunchArgument('autonomous', default_value='true'),
        DeclareLaunchArgument('server_only', default_value='false'),
        SetEnvironmentVariable('GZ_SIM_RESOURCE_PATH', worlds + os.pathsep + os.environ.get('GZ_SIM_RESOURCE_PATH', '')),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(os.path.join(gz, 'launch', 'gz_sim.launch.py')),
            launch_arguments={'gz_args': ['-r -v 4 --render-engine ogre ', os.path.join(worlds, 'lab5.sdf')]}.items(),
            condition=UnlessCondition(LaunchConfiguration('server_only'))),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(os.path.join(gz, 'launch', 'gz_sim.launch.py')),
            launch_arguments={'gz_args': ['-s -r -v 4 --render-engine ogre ', os.path.join(worlds, 'lab5.sdf')]}.items(),
            condition=IfCondition(LaunchConfiguration('server_only'))),
        Node(package='robot_state_publisher', executable='robot_state_publisher', output='screen',
            parameters=[{'robot_description': ParameterValue(description, value_type=str), 'use_sim_time': True}]),
        Node(package='ros_gz_sim', executable='create', output='screen',
            arguments=['-world', 'lab5', '-name', 'diff_drive', '-topic', '/robot_description', '-z', '0.075']),
        Node(package='ros_gz_bridge', executable='parameter_bridge', output='screen',
            parameters=[{'config_file': os.path.join(pkg, 'config', 'ros_gz_bridge.yaml')}]),
        Node(package='my_best_robot_simulation_setup', executable='controller', output='screen', condition=IfCondition(LaunchConfiguration('autonomous')),
            parameters=[{'use_sim_time': True}]),
        Node(package='rviz2', executable='rviz2', output='screen', condition=IfCondition(LaunchConfiguration('rviz')),
            arguments=['-d', os.path.join(pkg, 'config', 'rviz.rviz')], parameters=[{'use_sim_time': True}]),
    ])

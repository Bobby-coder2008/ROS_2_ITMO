import os

import xacro
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, EmitEvent,
                            IncludeLaunchDescription, LogInfo, OpaqueFunction,
                            RegisterEventHandler)
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def start_simulation(context):
    share = get_package_share_directory('mysimulation')
    gz_share = get_package_share_directory('ros_gz_sim')
    world = os.path.join(share, 'worlds', 'lab4_world.sdf')
    controllers = os.path.join(share, 'config', 'diff_control.yaml')
    model = os.path.join(share, 'urdf', 'robot_model.xacro')
    description = xacro.process_file(
        model, mappings={'controllers_file': controllers}).toxml()
    gui = LaunchConfiguration('gui').perform(context).lower() == 'true'
    gz_args = ('-r ' if gui else '-r -s ') + world

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(gz_share, 'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': gz_args}.items(),
    )
    state_publisher = Node(
        package='robot_state_publisher', executable='robot_state_publisher',
        parameters=[{'robot_description': ParameterValue(description, value_type=str),
                     'use_sim_time': True}], output='screen',
    )
    bridge = Node(
        package='ros_gz_bridge', executable='parameter_bridge',
        parameters=[{'config_file': os.path.join(share, 'config', 'ros_gz_bridge.yaml')}],
        output='screen',
    )
    spawn = Node(
        package='ros_gz_sim', executable='create',
        arguments=['-world', 'lab4_world', '-name', 'my_best_robot',
                   '-topic', '/robot_description', '-z', '0.01'], output='screen',
    )
    states = Node(
        package='controller_manager', executable='spawner',
        arguments=['joint_state_broadcaster', '-c', '/controller_manager',
                   '--controller-manager-timeout', '120', '--param-file', controllers], output='screen',
    )
    velocity = Node(
        package='controller_manager', executable='spawner',
        arguments=['velocity_controller', '-c', '/controller_manager',
                   '--controller-manager-timeout', '120', '--param-file', controllers], output='screen',
    )
    controller = Node(
        package='mysimulation', executable='diff_drive_controller',
        parameters=[{'use_sim_time': True}], output='screen',
    )

    def after_success(next_action, label):
        def handler(event, context):
            if event.returncode == 0:
                return [next_action]
            return [LogInfo(msg=f'{label} failed: exit code {event.returncode}'),
                    EmitEvent(event=Shutdown(reason=f'{label} failed'))]
        return handler

    return [
        RegisterEventHandler(OnProcessExit(target_action=spawn,
                             on_exit=after_success(states, 'Robot spawn'))),
        RegisterEventHandler(OnProcessExit(target_action=states,
                             on_exit=after_success(velocity, 'Joint state broadcaster'))),
        RegisterEventHandler(OnProcessExit(target_action=velocity,
                             on_exit=after_success(controller, 'Velocity controller'))),
        gazebo, state_publisher, bridge, spawn,
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true', choices=['true', 'false'],
                              description='Start Gazebo with its graphical interface'),
        OpaqueFunction(function=start_simulation),
    ])

from setuptools import setup, find_packages
from glob import glob
package_name = 'my_best_robot_simulation_setup'
setup(name=package_name, version='0.0.1', packages=find_packages(),
      data_files=[('share/ament_index/resource_index/packages', ['resource/' + package_name]),
                  ('share/' + package_name, ['package.xml'])] +
                 [('share/' + package_name + '/' + d, glob(d + '/*')) for d in ['launch', 'urdf', 'config', 'worlds']],
      install_requires=['setuptools'], zip_safe=True, maintainer='ubuntu',
      maintainer_email='ubuntu@example.com', description='Lab 5 variant 6', license='Apache-2.0',
      entry_points={'console_scripts': ['controller = my_best_robot_simulation_setup.controller:main']})

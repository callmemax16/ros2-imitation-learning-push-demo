from glob import glob
from setuptools import find_packages, setup


package_name = 'w7_imitation'


setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        (
            'share/ament_index/resource_index/packages',
            ['resource/' + package_name],
        ),
        (
            'share/' + package_name,
            ['package.xml'],
        ),
        (
            'share/' + package_name + '/urdf',
            glob('urdf/*.urdf'),
        ),
        (
            'share/' + package_name + '/worlds',
            glob('worlds/*.world'),
        ),
        (
            'share/' + package_name + '/launch',
            glob('launch/*.launch.py'),
        ),
        (
            'share/' + package_name + '/models',
            ['learning/output/policy.pt'],
        ),

    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='callmemax16',
    maintainer_email='callmemax16@users.noreply.github.com',
    description='TODO: Package description',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
  	    'keyboard_control = w7_imitation.keyboard_control:main',
   	    'data_recorder = w7_imitation.data_recorder:main',
	    'policy_controller = w7_imitation.policy_controller:main',
],
    },
)

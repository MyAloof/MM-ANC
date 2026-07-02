import yaml
import os
conf = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), '../../xarm_description/urdf/vrep_objects_config.yaml')))
outworld = os.path.join(os.path.dirname(__file__), '../../xarm_gazebo/worlds/auto_vrep_scene.world')
with open(outworld,'w') as f:
    f.write('<world name="default">\n')
    f.write('  <include><uri>model://ground_plane</uri></include>\n')
    f.write('  <include><uri>model://sun</uri></include>\n')
    for obj in conf['objects']:
        f.write('  <include>\n')
        f.write('    <uri>model://%s</uri>\n' % obj['name'])
        pose = obj['pose']
        # pose: x y z r p y
        f.write('    <pose>%s %s %s %s %s %s</pose>\n' % tuple(map(str, pose)))
        f.write('  </include>\n')
    f.write('</world>\n')
print("已生成Gazebo world: auto_vrep_scene.world")

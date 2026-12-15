"""Explicit alternative inertia hypothesis, never a manufacturer-calibrated model."""
from pathlib import Path
import subprocess,xml.etree.ElementTree as ET,json,hashlib,sys
R=Path(__file__).resolve().parents[2];O=R/'revision_20261213'
(O/'scratch').mkdir(exist_ok=True)
raw=subprocess.check_output(['rosrun','xacro','xacro',str(R/'src/nav_demo/urdf/gazebo_xarm.urdf.xacro')])
root=ET.fromstring(raw);changes=[]
for link in root.findall('link'):
 name=link.attrib['name']; inertial=link.find('inertial')
 if inertial is None:continue
 if name.startswith('arm_') or name.startswith('gripper_'):
  mass=.5 if name.startswith('arm_') else .08
  inertia=.001 if name.startswith('arm_') else .00005
  old=ET.tostring(inertial,encoding='unicode')
  inertial.find('mass').set('value',str(mass))
  node=inertial.find('inertia')
  for key in ['ixx','iyy','izz']:node.set(key,str(inertia))
  for key in ['ixy','ixz','iyz']:node.set(key,'0')
  changes.append({'link':name,'original':old,'new_mass_kg':mass,'new_diagonal_inertia_kg_m2':inertia})
suffix='_effort' if '--effort' in sys.argv else ''
if '--low-friction' in sys.argv:
 for joint in root.findall('joint'):
  name=joint.get('name','')
  if name.startswith(('arm_','gripper_')) and joint.get('type')!='fixed':
   dyn=joint.find('dynamics')
   if dyn is None:dyn=ET.SubElement(joint,'dynamics')
   changes.append({'joint':name,'old_dynamics':dict(dyn.attrib),'new_damping':.1,'new_friction':.02})
   dyn.set('damping','0.1');dyn.set('friction','0.02')
if suffix:
 for trans in root.findall('transmission'):
  for node in trans.findall('.//hardwareInterface'):node.text='hardware_interface/EffortJointInterface'
dest=O/f'scratch/diagnostic_robot{suffix}.urdf';ET.ElementTree(root).write(dest,encoding='utf-8',xml_declaration=True)
(O/f'data/diagnostic_model_change{suffix}.json').write_text(json.dumps({'purpose':'inertia/control fault isolation; not a historical configuration or calibrated physical model','changes':changes,'interface':'EffortJointInterface' if suffix else 'original position interface','sha256':hashlib.sha256(dest.read_bytes()).hexdigest()},indent=2))
print('Alternative model links:',len(changes))

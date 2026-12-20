"""Native views for Figures 9–13. Typographic labels are outside each capture.
9 links the robot to its world, 10 distinguishes preview from selected RGB-D,
11 compares grip clearance at two viewpoints, 12 links the path to the load,
13 checks placement and the resident object. The state logs determine success.
"""
from pathlib import Path
import os,sys
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
base=Path(__file__).resolve().parent.parent/'live_mmanc/delivery_runs'
source=base/'20261219_150119_test'
repeat=base/'20261219_193758_test'
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
mpl.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','Helvetica','DejaVu Sans'],'svg.fonttype':'none','pdf.fonttype':42,'font.size':10,'svg.hashsalt':'MMANC'})
def plate(index,ncol,paths):
 images=[np.asarray(Image.open(path).convert('RGB')) for path in paths]
 nrow=len(images)//ncol
 height=max(im.shape[0]/im.shape[1] for im in images)
 width=7.0866 if index in (10,12) else 5.455
 hgap=.08;vgap=.245
 w=(width-hgap*(ncol-1))/ncol
 h=w*height;total=(vgap+h)*nrow
 fig=plt.figure(figsize=(width,total))
 grid=fig.add_gridspec(nrow,ncol,left=0,right=1,bottom=0,top=1-vgap/total,wspace=hgap/w,hspace=vgap/h)
 for k,im in enumerate(images):
  i,j=divmod(k,ncol)
  ax=fig.add_subplot(grid[i,j])
  z=im.shape[0]/im.shape[1]/height
  ax.imshow(im,interpolation='none',aspect='auto',extent=[0,1,.5-.5*z,.5+.5*z])
  ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
  ax.text(.0,1+.062/h,'('+chr(97+k)+')',ha='left',va='bottom',weight='bold',transform=ax.transAxes)
 fig.canvas.draw()
 if 'PANEL_QA' in os.environ:
  from audit_panel_alignment import require_matplotlib_panel_alignment
  require_matplotlib_panel_alignment(fig,json_out=out/'qa'/f'Figure_{index:02d}.alignment.json',tolerance_pt=1.5,gutter_tolerance_pt=1.5,strict=True)
 fig.savefig(out/f'Figure_{index:02d}.pdf')
 fig.savefig(out/f'Figure_{index:02d}.svg')
 plt.close(fig)
plate(9,2,[source/'001/model.png',source/'001/scene.png'])
plate(10,2,[repeat/'001/decision_gazebo.png',repeat/'002/decision_rviz.png'])
plate(11,2,[source/k/(v+'.png') for k in ['001','002'] for v in ['grip_oblique','grip_overhead']])
plate(12,3,[source/'001/navigation_map.png',source/'001/navigation_rviz.png',source/'002/navigation_carry.png'])
plate(13,2,[source/k/(v+'.png') for k in ['001','002'] for v in ['place_close','place_top']])

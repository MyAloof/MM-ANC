import numpy

qw = 0.604596662299
qx = -0.466165376875
qy = 0.334465391651
qz = 0.552526577757
x = 0.214446263434
y = -0.266759166638
z = 1.05887362395
import numpy as np
HAND_EYE_TRANSFORM = np.array([
    [1 - 2 * qy ** 2 - 2 * qz ** 2, 2 * qx * qy - 2 * qz * qw, 2 * qx * qz + 2 * qy * qw, x],
    [2 * qx * qy + 2 * qz * qw, 1 - 2 * qx ** 2 - 2 * qz ** 2, 2 * qy * qz - 2 * qx * qw, y],
    [2 * qx * qz - 2 * qy * qw, 2 * qy * qz + 2 * qx * qw, 1 - 2 * qx ** 2 - 2 * qy ** 2, z],
    [0, 0, 0, 1]]
)
print HAND_EYE_TRANSFORM
print np.linalg.inv(HAND_EYE_TRANSFORM)
# from tf.transformations

camera_k = np.array(
    [[618.4448852539062, 0.0, 301.3974304199219],
     [0.0, 618.3847045898438, 229.4063262939453],
     [0.0, 0.0, 1.0]]
)
pos = np.array([[320*1000],[240*1000], [1000]])
print np.dot(np.linalg.inv(camera_k), pos)


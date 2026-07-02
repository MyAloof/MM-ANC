#!/usr/bin/env python
# -*- coding: utf-8 -*-

import tf
from tf.transformations import *
import rospy
import sys

quaternion = [-0.1391633,0.03757,0.9075,0.3945]
euler = tf.transformations.euler_from_quaternion(quaternion)

print euler

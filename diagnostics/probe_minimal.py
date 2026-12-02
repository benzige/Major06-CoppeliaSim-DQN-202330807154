"""最小复现：从零建一个 prismatic joint + cuboid，测试力控。"""
import math
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
s.stopSimulation()

# 新建空场景
s.closeScene()
# 用空文件加载
import tempfile, os
empty = os.path.join(tempfile.gettempdir(), "coppelia_empty.ttt")
open(empty, "w").close()
s.loadScene("")

# 建静态基准
base = s.createPrimitiveShape(s.primitiveshape_cuboid, [0.2, 0.2, 0.2], 0)
s.setObjectAlias(base, "base")
s.setObjectPosition(base, -1, [0, 0, 0.1])
s.setObjectInt32Param(base, s.shapeintparam_static, 1)

# 建动态滑块
slider = s.createPrimitiveShape(s.primitiveshape_cuboid, [0.2, 0.1, 0.1], 0)
s.setObjectAlias(slider, "slider")
s.setObjectPosition(slider, -1, [0, 0, 0.3])
s.setObjectInt32Param(slider, s.shapeintparam_static, 0)
s.setObjectInt32Param(slider, s.shapeintparam_respondable, 1)
s.setShapeMass(slider, 1.0)

# 建棱柱关节
j = s.createJoint(s.joint_prismatic_subtype, s.jointmode_force, 0, None)
s.setObjectAlias(j, "slider_joint")
s.setObjectPosition(j, -1, [0, 0, 0.3])
s.setObjectOrientation(j, -1, [0, math.pi/2, 0])
s.setObjectParent(j, base, True)
s.setObjectParent(slider, j, True)
s.setJointInterval(j, False, [-2.0, 2.0])
s.setObjectInt32Param(j, s.jointintparam_motor_enabled, 1)
s.setObjectInt32Param(j, s.jointintparam_dynctrlmode, s.jointdynctrl_force)
s.setJointMaxForce(j, 100.0)

print("jointMode=", s.getJointMode(j), "dynctrl=", s.getObjectInt32Param(j, s.jointintparam_dynctrlmode),
      "motor=", s.getObjectInt32Param(j, s.jointintparam_motor_enabled))
print("slider parent=", s.getObjectName(s.getObjectParent(slider)))
print("slider respondable=", s.getObjectInt32Param(slider, s.shapeintparam_respondable))

s.setFloatParam(s.floatparam_simulation_time_step, 0.005)
c.setStepping(True)
s.startSimulation()
s.setJointTargetForce(j, 10.0)
print("targetForce=", s.getJointTargetForce(j))
for i in range(15):
    for _ in range(4): s.step()
    print("t=%d x=%.5f jp=%.5f jf=%.3f" % (
        i+1, s.getObjectPosition(slider, -1)[0], s.getJointPosition(j), s.getJointForce(j)))
c.setStepping(False)
s.stopSimulation()

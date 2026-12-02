"""严格按官方流程重建：keepPose=False + 先建关节再挂父子 + 正确模式。"""
import math
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
s.stopSimulation()
s.closeScene()
s.loadScene("")

# 静态底座
base = s.createPrimitiveShape(s.primitiveshape_cuboid, [0.5, 0.5, 0.1], 0)
s.setObjectAlias(base, "base")
s.setObjectPosition(base, -1, [0, 0, 0.05])
s.setObjectInt32Param(base, s.shapeintparam_static, 1)

# 关节（先建，位置对准底座顶部）
j = s.createJoint(s.joint_prismatic_subtype, s.jointmode_force, 0, None)
s.setObjectAlias(j, "j")
s.setObjectPosition(j, -1, [0, 0, 0.1])
s.setObjectOrientation(j, -1, [0, math.pi/2, 0])
s.setObjectParent(j, base, False)   # keepPose=False

# 滑块
sl = s.createPrimitiveShape(s.primitiveshape_cuboid, [0.2, 0.1, 0.1], 0)
s.setObjectAlias(sl, "sl")
s.setObjectPosition(sl, -1, [0, 0, 0.1])
s.setObjectInt32Param(sl, s.shapeintparam_static, 0)
s.setObjectInt32Param(sl, s.shapeintparam_respondable, 1)
s.setShapeMass(sl, 1.0)
s.setObjectParent(sl, j, False)     # keepPose=False

print("sl parent =", s.getObjectName(s.getObjectParent(sl)))
print("sl pos world =", s.getObjectPosition(sl, -1))
print("j pos world =", s.getObjectPosition(j, -1))

s.setObjectInt32Param(j, s.jointintparam_motor_enabled, 1)
s.setObjectInt32Param(j, s.jointintparam_dynctrlmode, s.jointdynctrl_force)
s.setJointMaxForce(j, 100.0)
print("jointMode =", s.getJointMode(j), "dynctrl =", s.getObjectInt32Param(j, s.jointintparam_dynctrlmode))

s.setFloatParam(s.floatparam_simulation_time_step, 0.005)
c.setStepping(True)
s.startSimulation()
print("init sl z =", s.getObjectPosition(sl, -1)[2])
s.setJointTargetForce(j, 10.0)
for i in range(50):
    c.step()
    if (i+1) % 10 == 0:
        print("t=%d x=%.5f z=%.5f jp=%.5f jf=%.3f"
              % (i+1, s.getObjectPosition(sl,-1)[0], s.getObjectPosition(sl,-1)[2],
                 s.getJointPosition(j), s.getJointForce(j)))
c.setStepping(False)
s.stopSimulation()

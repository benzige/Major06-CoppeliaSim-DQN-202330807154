"""隔离测试：在成功的最小场景上逐个加 setJointInterval / setJointMode。"""
import math
from coppeliasim_zmqremoteapi_client import RemoteAPIClient


def build(extra):
    c = RemoteAPIClient()
    s = c.require("sim")
    s.stopSimulation(); s.closeScene(); s.loadScene("")
    base = s.createPrimitiveShape(s.primitiveshape_cuboid, [0.5,0.5,0.1], 0)
    s.setObjectAlias(base, "base"); s.setObjectPosition(base, -1, [0,0,0.05])
    s.setObjectInt32Param(base, s.shapeintparam_static, 1)
    j = s.createJoint(s.joint_prismatic_subtype, s.jointmode_force, 0, None)
    s.setObjectAlias(j,"j"); s.setObjectPosition(j,-1,[0,0,0.1])
    s.setObjectOrientation(j,-1,[0,math.pi/2,0]); s.setObjectParent(j,base,False)
    sl = s.createPrimitiveShape(s.primitiveshape_cuboid,[0.2,0.1,0.1],0)
    s.setObjectAlias(sl,"sl"); s.setObjectPosition(sl,-1,[0,0,0.1])
    s.setObjectInt32Param(sl,s.shapeintparam_static,0)
    s.setObjectInt32Param(sl,s.shapeintparam_respondable,1); s.setShapeMass(sl,1.0)
    s.setObjectParent(sl,j,False)
    extra(s,j)
    s.setObjectInt32Param(j,s.jointintparam_motor_enabled,1)
    s.setObjectInt32Param(j,s.jointintparam_dynctrlmode,s.jointdynctrl_force)
    s.setJointMaxForce(j,100.0)
    s.setFloatParam(s.floatparam_simulation_time_step,0.005)
    c.setStepping(True); s.startSimulation()
    s.setJointTargetForce(j,10.0)
    for _ in range(40): c.step()
    x = s.getObjectPosition(sl,-1)[0]
    c.setStepping(False); s.stopSimulation()
    return x


def none(s,j): pass
def with_interval(s,j): s.setJointInterval(j,False,[-2.4,2.4])
def with_setmode(s,j): s.setJointMode(j,s.jointmode_force,0)
def with_both(s,j): with_interval(s,j); with_setmode(s,j)

for name, fn in [("none",none),("interval",with_interval),("setmode",with_setmode),("both",with_both)]:
    try:
        x = build(fn)
        print("%-10s -> x=%.5f %s" % (name, x, "OK" if x>0.15 else "BROKEN"))
    except Exception as e:
        print("%-10s -> ERR %s" % (name, e))

"""探测本机 CoppeliaSim ZMQ Remote API 的连接、版本与场景对象。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient


def main():
    client = RemoteAPIClient()
    sim = client.require("sim")
    print("OK: ZMQ connected")
    print("simTime =", sim.getSimulationTime())

    # 场景对象树
    try:
        handles = sim.getObjectsInTree(sim.handle_scene, sim.handle_all, 0)
        print("object_count =", len(handles))
        names = []
        for h in handles:
            try:
                names.append(sim.getObjectName(h))
            except Exception:
                names.append(str(h))
        print("objects =", names[:20])
    except Exception as e:
        print("getObjectsInTree ERR", e)

    # 版本相关常量 / 函数
    hits = [a for a in dir(sim) if "version" in a.lower() or "scene" in a.lower()]
    print("version/scene API hits =", hits[:40])

    for attr in ("stringparam_app_arg1", "stringparam_scenepath", "stringparam_scenePath"):
        try:
            print(attr, "=", repr(sim.getStringParam(getattr(sim, attr))))
        except Exception as e:
            print(attr, "ERR", e)

    # 同步模式
    client.setStepping(True)
    print("setStepping(True) OK")
    client.setStepping(False)


if __name__ == "__main__":
    main()

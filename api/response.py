def ok(action, vmid=None, message="", data=None):
    return {
        "status": "ok",
        "action": action,
        "vmid": vmid,
        "message": message,
        "data": data or {},
    }


def warn(action, vmid=None, message="", data=None):
    return {
        "status": "warning",
        "action": action,
        "vmid": vmid,
        "message": message,
        "data": data or {},
    }


def error(action, vmid=None, message="", data=None):
    return {
        "status": "error",
        "action": action,
        "vmid": vmid,
        "message": message,
        "data": data or {},
    }

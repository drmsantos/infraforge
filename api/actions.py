from infraforge.actions.plan_vm import plan_vm
from infraforge.actions.apply_vm import apply_vm
from infraforge.actions.import_vm import import_vm as import_vm_action
from infraforge.actions.reconcile_vm import reconcile_vm
from infraforge.actions.delete_vm import delete_vm
from infraforge.actions.create_vm_api import create_vm_api

from infraforge.generators.vm_spec import load_vm_spec
from infraforge.api.response import ok, error


def _get_origin(vmid: int) -> str:
    spec = load_vm_spec(vmid)
    return spec.get("template_origin", "unknown")


def create(payload: dict):
    try:
        path = create_vm_api(payload)
        return ok("create", payload.get("vmid"), f"Spec criado em {path}")
    except Exception as e:
        return error("create", payload.get("vmid"), str(e))
        

def plan(vmid: int):
    try:
        plan_vm(vmid)
        return ok("plan", vmid, "Plan executado")
    except Exception as e:
        return error("plan", vmid, str(e))


def apply(vmid: int, force=False):
    try:
        if _get_origin(vmid) == "import":
            return error("apply", vmid, "VM importada é READ-ONLY")

        apply_vm(vmid, force=force)
        return ok("apply", vmid, "Apply executado")
    except Exception as e:
        return error("apply", vmid, str(e))


def reconcile(vmid: int):
    try:
        reconcile_vm(vmid)
        return ok("reconcile", vmid, "Reconcile OK")
    except Exception as e:
        return error("reconcile", vmid, str(e))


def destroy(vmid: int):
    try:
        if _get_origin(vmid) == "import":
            return error("destroy", vmid, "VM importada não pode ser destruída")

        delete_vm(vmid)
        return ok("destroy", vmid, "VM destruída")
    except Exception as e:
        return error("destroy", vmid, str(e))


def import_vm_api(vmid: int):
    try:
        import_vm_action(vmid)
        return ok("import", vmid, "VM importada")
    except Exception as e:
        return error("import", vmid, str(e))

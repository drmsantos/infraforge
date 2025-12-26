from fastapi import APIRouter, Body, Query
from infraforge.api.actions import create, plan, apply, reconcile, destroy, import_vm_api
from infraforge.api.vms import list_vms

router = APIRouter(prefix="/vms", tags=["VMs"])


@router.get("")
def get_vms():
    return list_vms()


@router.post("/create")
def create_vm(payload: dict = Body(...)):
    """
    Cria um SPEC de VM via API
    """
    return create(payload)


@router.post("/{vmid}/plan")
def plan_vm(vmid: int):
    return plan(vmid)


@router.post("/{vmid}/apply")
def apply_vm(
    vmid: int,
    force: bool = Query(False, description="Força recriação"),
):
    return apply(vmid, force=force)


@router.post("/{vmid}/import")
def import_vm(vmid: int):
    return import_vm_api(vmid)


@router.post("/{vmid}/reconcile")
def reconcile_vm(vmid: int):
    return reconcile(vmid)


@router.post("/{vmid}/destroy")
def destroy_vm(
    vmid: int,
    confirm: str = Query(..., description="Digite DESTROY"),
):
    if confirm != "DESTROY":
        return {
            "status": "blocked",
            "vmid": vmid,
            "message": "Confirmação inválida",
        }
    return destroy(vmid)

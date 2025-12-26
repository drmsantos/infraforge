import subprocess
from pathlib import Path

from infraforge.generators.vm_spec import load_vm_spec
from infraforge.actions.apply_vm import run as apply_vm
from infraforge.utils.output import header, section, kv, info, warn, ok, err, blank

BASE_DIR = Path(__file__).resolve().parents[1]
TF_DIR = BASE_DIR / "terraform"
TF_BASE_DIR = TF_DIR / "base"


# ==================================================
# RECONCILE VM (READ-ONLY)
# ==================================================
def reconcile_vm(vmid: int):
    header("Reconcile VM")

    try:
        spec = load_vm_spec(vmid)
    except FileNotFoundError:
        err(f"VM {vmid} não é gerenciada pelo InfraForge")

    vm_tf_dir = TF_BASE_DIR / f"vm-{vmid}"
    tfvars = vm_tf_dir / f"vm-{vmid}.tfvars"

    if not vm_tf_dir.exists() or not tfvars.exists():
        err("Diretório Terraform da VM não encontrado")

    blank()
    section(f"VM {vmid} — {spec['name']}")
    kv("Template", spec["template_name"])
    kv("Node", spec["node"])
    kv("Storage", spec["storage"])
    kv("Bridge", spec["bridge"])
    kv("Modo", "RECONCILE (read-only)")

    blank()
    section("Terraform plan")

    plan = subprocess.run(
        [
            "terraform",
            "plan",
            "-var-file",
            tfvars.name,
            "-detailed-exitcode",
        ],
        cwd=vm_tf_dir,
    )

    if plan.returncode == 0:
        ok("OK — VM em conformidade")
        return "OK"

    if plan.returncode == 2:
        warn("DRIFT DETECTADO")
        warn("Terraform indica mudanças necessárias")
        warn("⚠ Pode exigir recriação")
        return "DRIFT"

    err("Erro ao executar terraform plan")
    return "ERROR"


# ==================================================
# RECONCILE FIX (SAFE ONLY)
# ==================================================
def reconcile_fix():
    header("Reconcile FIX (SAFE ONLY)")

    vm_dirs = sorted(
        d for d in TF_BASE_DIR.glob("vm-*") if d.is_dir()
    )

    summary = {
        "OK": 0,
        "FIXED": 0,
        "BLOCKED": 0,
        "ERROR": 0,
    }

    for vm_dir in vm_dirs:
        try:
            vmid = int(vm_dir.name.split("-")[1])
        except Exception:
            continue

        blank()
        section(f"VM {vmid}")

        result = reconcile_vm(vmid)

        if result == "OK":
            summary["OK"] += 1
            continue

        if result == "DRIFT":
            warn("Tentando correção SAFE")

            # SAFE: apply sem --force
            try:
                apply_vm(vmid, force=False)
                ok("Drift corrigido (SAFE)")
                summary["FIXED"] += 1
            except SystemExit:
                warn("Drift exige recriação — BLOQUEADO")
                summary["BLOCKED"] += 1

        else:
            summary["ERROR"] += 1

    blank()
    section("Resumo Reconcile --fix")
    for k, v in summary.items():
        kv(k, v)

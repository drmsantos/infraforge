import subprocess
from pathlib import Path
import json

from infraforge.utils.output import header, section, kv, info, warn, ok, err, blank

BASE_DIR = Path(__file__).resolve().parents[1]
TF_BASE_DIR = BASE_DIR / "terraform"
SPEC_DIR = BASE_DIR / "inventory" / "vm_specs"


def run():
    header("Reconcile ALL VMs")

    specs = sorted(SPEC_DIR.glob("vm-*.json"))
    if not specs:
        warn("Nenhuma VM gerenciada encontrada")
        return

    results = {
        "OK": [],
        "DRIFT": [],
        "MISSING": [],
        "ERROR": [],
    }

    for spec_file in specs:
        vmid = spec_file.stem.replace("vm-", "")
        vm_tf_dir = TF_BASE_DIR / f"vm-{vmid}"
        tfvars = vm_tf_dir / f"vm-{vmid}.tfvars"

        blank()
        section(f"VM {vmid}")

        if not vm_tf_dir.exists() or not tfvars.exists():
            warn("Terraform não inicializado para esta VM")
            results["MISSING"].append(vmid)
            continue

        plan = subprocess.run(
            [
                "terraform",
                "plan",
                "-var-file",
                tfvars.name,
                "-detailed-exitcode",
            ],
            cwd=vm_tf_dir,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        if plan.returncode == 0:
            ok("OK — em conformidade")
            results["OK"].append(vmid)

        elif plan.returncode == 2:
            warn("DRIFT detectado")
            results["DRIFT"].append(vmid)

        else:
            err("Erro ao executar terraform plan")
            results["ERROR"].append(vmid)

    # --------------------------------------------------
    # RESUMO FINAL
    # --------------------------------------------------
    blank()
    header("Resumo Reconcile ALL")

    kv("OK", len(results["OK"]))
    kv("DRIFT", len(results["DRIFT"]))
    kv("MISSING", len(results["MISSING"]))
    kv("ERROR", len(results["ERROR"]))

    if results["DRIFT"]:
        warn(f"VMs com DRIFT: {', '.join(results['DRIFT'])}")

    if results["MISSING"]:
        warn(f"VMs sem Terraform: {', '.join(results['MISSING'])}")

    if results["ERROR"]:
        err(f"VMs com ERRO: {', '.join(results['ERROR'])}")


reconcile_all = run

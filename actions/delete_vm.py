import subprocess
from pathlib import Path
import json
import shutil

from infraforge.utils.output import header, section, kv, warn, ok, err, blank

# ==================================================
# PATHS
# ==================================================
BASE_DIR = Path(__file__).resolve().parents[1]
TF_BASE_DIR = BASE_DIR / "terraform"
SPEC_DIR = BASE_DIR / "inventory" / "vm_specs"


def run(vmid: int):
    header("Delete VM")

    spec_file = SPEC_DIR / f"vm-{vmid}.json"
    vm_tf_dir = TF_BASE_DIR / f"vm-{vmid}"
    tfvars = vm_tf_dir / f"vm-{vmid}.tfvars"

    # --------------------------------------------------
    # Validar spec
    # --------------------------------------------------
    if not spec_file.exists():
        err(f"VM {vmid} não é gerenciada pelo InfraForge")

    spec = json.loads(spec_file.read_text())
    name = spec["name"]

    blank()
    section(f"VM {vmid} — {name}")
    kv("Ação", "DESTROY DEFINITIVO (irreversível)")

    # --------------------------------------------------
    # Confirmação forte
    # --------------------------------------------------
    confirm = input("\nDigite exatamente DESTROY para confirmar: ").strip()
    if confirm != "DESTROY":
        warn("Operação cancelada")
        return

    destroy_ok = False

    # --------------------------------------------------
    # Terraform destroy (se existir diretório)
    # --------------------------------------------------
    if vm_tf_dir.exists():
        blank()
        section("Terraform destroy")

        # init defensivo
        if not (vm_tf_dir / ".terraform").exists():
            subprocess.run(
                ["terraform", "init"],
                cwd=vm_tf_dir,
                check=True,
            )

        try:
            subprocess.run(
                [
                    "terraform",
                    "destroy",
                    "-var-file",
                    tfvars.name,
                    "-auto-approve",
                ],
                cwd=vm_tf_dir,
                check=True,
            )
            destroy_ok = True
        except subprocess.CalledProcessError:
            err(
                "Falha ao destruir VM no Proxmox. "
                "Nenhum artefato local foi removido."
            )
    else:
        # VM já não tem state → apenas limpeza local
        warn("Diretório Terraform não encontrado — assumindo VM já inexistente")
        destroy_ok = True

    # --------------------------------------------------
    # Limpeza local (somente se seguro)
    # --------------------------------------------------
    if destroy_ok:
        spec_file.unlink(missing_ok=True)
        shutil.rmtree(vm_tf_dir, ignore_errors=True)

        blank()
        ok(f"VM {vmid} removida com sucesso")


# --------------------------------------------------
# Alias para compatibilidade com infraforge.py
# --------------------------------------------------
delete_vm = run

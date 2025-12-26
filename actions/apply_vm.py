import subprocess
from pathlib import Path
import os
import shutil

from infraforge.db.database import connect
from infraforge.generators.terraform_tfvars import generate_tfvars
from infraforge.generators.vm_spec import load_vm_spec
from infraforge.core.spec_validator import validate_spec, SpecValidationError
from infraforge.utils.output import (
    header, section, kv, info, warn, ok, err, blank
)

# ==================================================
# PATHS
# ==================================================
BASE_DIR = Path(__file__).resolve().parents[1]

TERRAFORM_BASE = BASE_DIR / "terraform"
TERRAFORM_TEMPLATE = TERRAFORM_BASE / "base"   # 🔑 arquivos base
LOCK_FILE = "/tmp/infraforge.apply.lock"

# Arquivos obrigatórios do Terraform
BASE_TF_FILES = [
    "main.tf",
    "variables.tf",
    "provider.tf",
    "versions.tf",
    "terraform.tfvars",
]

# ==================================================
# LOCK SIMPLES
# ==================================================
def acquire_lock():
    if os.path.exists(LOCK_FILE):
        err("Outro apply está em execução. Aguarde finalizar.")
    with open(LOCK_FILE, "w") as f:
        f.write(str(os.getpid()))

def release_lock():
    if os.path.exists(LOCK_FILE):
        os.remove(LOCK_FILE)

# ==================================================
# PREPARA WORKDIR DA VM
# ==================================================
def prepare_vm_terraform_dir(vmid: int) -> Path:
    vm_tf_dir = TERRAFORM_BASE / f"vm-{vmid}"
    vm_tf_dir.mkdir(parents=True, exist_ok=True)

    for fname in BASE_TF_FILES:
        src = TERRAFORM_TEMPLATE / fname
        dst = vm_tf_dir / fname

        if not src.exists():
            err(f"Arquivo Terraform base não encontrado: {src}")

        if not dst.exists():
            shutil.copy(src, dst)

    return vm_tf_dir

# ==================================================
# MAIN
# ==================================================
def run(vmid: int, force: bool = False):
    header("Apply VM")
    acquire_lock()

    try:
        # --------------------------------------------------
        # LOAD + VALIDATE SPEC
        # --------------------------------------------------
        try:
            spec = load_vm_spec(vmid)
        except FileNotFoundError:
            err(f"VM {vmid} não é gerenciada pelo InfraForge")

        try:
            validate_spec(spec)
        except SpecValidationError as e:
            err(f"Spec inválido: {e}")

        # --------------------------------------------------
        # PREPARAR TERRAFORM DA VM
        # --------------------------------------------------
        vm_tf_dir = prepare_vm_terraform_dir(vmid)

        tfvars = vm_tf_dir / f"vm-{vmid}.tfvars"
        if not tfvars.exists():
            info("tfvars não encontrado, gerando automaticamente")
            generate_tfvars(vmid)

            generated = TERRAFORM_BASE / f"vm-{vmid}.tfvars"
            if not generated.exists():
                err("Falha ao gerar tfvars")

            generated.rename(tfvars)

        # --------------------------------------------------
        # INVENTÁRIO (CREATE x UPDATE)
        # --------------------------------------------------
        conn = connect()
        cur = conn.cursor()
        row = cur.execute(
            "SELECT status FROM vms WHERE vmid = ?",
            (vmid,),
        ).fetchone()
        conn.close()

        operation = "CREATE" if not row else "UPDATE"

        # --------------------------------------------------
        # RESUMO
        # --------------------------------------------------
        blank()
        section(f"VM {vmid} — {spec['name']}")
        kv("Operação", operation)
        kv("Template", spec["template_name"])
        kv("Node", spec["node"])
        kv("Storage", spec["storage"])
        kv("Bridge", spec["bridge"])
        kv("Modo", "FORCE (recreate)" if force else "SAFE (no-destroy)")

        if operation == "CREATE":
            info("VM ainda não existe no Proxmox — será criada")

        # --------------------------------------------------
        # TERRAFORM INIT
        # --------------------------------------------------
        if not (vm_tf_dir / ".terraform").exists():
            info("Inicializando Terraform (init)")
            subprocess.run(
                ["terraform", "init"],
                cwd=vm_tf_dir,
                check=True,
            )

        # --------------------------------------------------
        # TERRAFORM PLAN
        # --------------------------------------------------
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
            info("Nenhuma alteração necessária")
            return

        if plan.returncode == 2 and operation == "UPDATE" and not force:
            warn("Terraform detectou mudanças destrutivas")
            warn("InfraForge BLOQUEOU destroy automático")
            warn("Use: infraforge apply <VMID> --force")
            return

        if plan.returncode != 2:
            err("Falha no terraform plan")

        # --------------------------------------------------
        # APPLY
        # --------------------------------------------------
        blank()
        section("Terraform apply")

        subprocess.run(
            [
                "terraform",
                "apply",
                "-var-file",
                tfvars.name,
                "-auto-approve",
            ],
            cwd=vm_tf_dir,
            check=True,
        )

        blank()
        ok(f"VM {vmid} aplicada com sucesso ({operation})")

    finally:
        release_lock()

# Alias
apply_vm = run

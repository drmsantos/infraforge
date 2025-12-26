import subprocess
from pathlib import Path
import shutil

from infraforge.generators.terraform_tfvars import generate_tfvars
from infraforge.generators.vm_spec import load_vm_spec
from infraforge.core.spec_validator import validate_spec, SpecValidationError
from infraforge.utils.output import header, section, kv, info, warn, ok, err, blank

# ==================================================
# PATHS
# ==================================================
BASE_DIR = Path(__file__).resolve().parents[1]
TF_DIR = BASE_DIR / "terraform"
TF_BASE_DIR = TF_DIR / "base"

TF_MAIN_FILE = TF_BASE_DIR / "main.tf"
TF_VARS_FILE = TF_BASE_DIR / "variables.tf"
TF_GLOBAL_TFVARS = TF_BASE_DIR / "terraform.tfvars"
TF_GLOBAL_PROVIDER = TF_BASE_DIR / "provider.tf"
TF_GLOBAL_VERSIONS = TF_BASE_DIR / "versions.tf"


# ==================================================
# MAIN
# ==================================================
def run(vmid: int, quiet: bool = False):
    header("Plan VM")

    # --------------------------------------------------
    # LOAD + VALIDATE SPEC
    # --------------------------------------------------
    try:
        spec = load_vm_spec(vmid)
    except FileNotFoundError:
        err(f"VM {vmid} não é gerenciada pelo InfraForge")
        return "ERROR"

    try:
        validate_spec(spec)
    except SpecValidationError as e:
        err(f"Spec inválido: {e}")
        return "ERROR"

    # --------------------------------------------------
    # TERRAFORM WORKDIR (1 por VM)
    # --------------------------------------------------
    vm_tf_dir = TF_DIR / f"vm-{vmid}"
    vm_tf_dir.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------
    # COPIAR ARQUIVOS BASE DO TERRAFORM
    # --------------------------------------------------
    for tf_file in (TF_MAIN_FILE, TF_VARS_FILE, TF_GLOBAL_TFVARS, TF_GLOBAL_PROVIDER, TF_GLOBAL_VERSIONS):
        if not tf_file.exists():
            err(f"Arquivo Terraform obrigatório não encontrado: {tf_file}")
            return "ERROR"

        dst = vm_tf_dir / tf_file.name
        if not dst.exists():
            shutil.copy(tf_file, dst)

    # --------------------------------------------------
    # TFVARS DA VM
    # --------------------------------------------------
    tfvars = vm_tf_dir / f"vm-{vmid}.tfvars"
    if not tfvars.exists():
        info("tfvars não encontrado, gerando automaticamente")
        generate_tfvars(vmid)

        generated = TF_DIR / f"vm-{vmid}.tfvars"
        if not generated.exists():
            err("Falha ao gerar tfvars da VM")
            return "ERROR"

        shutil.move(generated, tfvars)

    # --------------------------------------------------
    # RESUMO
    # --------------------------------------------------
    blank()
    section(f"VM {vmid} — {spec['name']}")
    kv("Template", spec["template_name"])
    kv("Node", spec["node"])
    kv("Storage", spec["storage"])
    kv("Bridge", spec["bridge"])
    kv("Modo", "PLAN (dry-run)")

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
    # TERRAFORM PLAN (COM CLASSIFICAÇÃO)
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

    # --------------------------------------------------
    # CLASSIFICAÇÃO FINAL
    # --------------------------------------------------
    if plan.returncode == 0:
        ok("OK — Infraestrutura em conformidade")
        return "OK"

    if plan.returncode == 2:
        warn("DRIFT DETECTADO")
        return "DRIFT"

    err("Erro ao executar terraform plan")
    return "ERROR"


# --------------------------------------------------
# Alias
# --------------------------------------------------
plan_vm = run

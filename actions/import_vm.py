import subprocess
from pathlib import Path
import json
import shutil

from infraforge.collectors.proxmox_client import connect as px_connect
from infraforge.core.import_parser import parse_proxmox_vm
from infraforge.generators.terraform_tfvars import generate_tfvars
from infraforge.utils.output import header, section, kv, info, warn, ok, err, blank

# ==================================================
# PATHS
# ==================================================
BASE_DIR = Path(__file__).resolve().parents[1]

SPEC_DIR = BASE_DIR / "inventory" / "vm_specs"
TF_BASE_DIR = BASE_DIR / "terraform"

TF_MAIN_FILE = TF_BASE_DIR / "main.tf"
TF_VARS_FILE = TF_BASE_DIR / "variables.tf"
TF_GLOBAL_TFVARS = TF_BASE_DIR / "terraform.tfvars"


# ==================================================
# MAIN
# ==================================================
def run(vmid: int):
    header("Import VM")

    proxmox = px_connect()

    # --------------------------------------------------
    # Detectar node da VM
    # --------------------------------------------------
    node = None
    for n in proxmox.nodes.get():
        node_name = n["node"]
        vms = proxmox.nodes(node_name).qemu.get()
        if any(vm["vmid"] == vmid for vm in vms):
            node = node_name
            break

    if not node:
        err(f"VM {vmid} não encontrada no Proxmox")

    # --------------------------------------------------
    # Coletar dados reais da VM
    # --------------------------------------------------
    cfg = proxmox.nodes(node).qemu(vmid).config.get()
    status = proxmox.nodes(node).qemu(vmid).status.current.get()

    spec_file = SPEC_DIR / f"vm-{vmid}.json"
    if spec_file.exists():
        warn("Spec já existe — VM já é gerenciada?")
        return

    # --------------------------------------------------
    # Gerar SPEC a partir do Proxmox
    # --------------------------------------------------
    spec = parse_proxmox_vm(vmid, node, cfg, status)

    SPEC_DIR.mkdir(parents=True, exist_ok=True)
    spec_file.write_text(json.dumps(spec, indent=2))

    blank()
    section(f"VM {vmid} — {spec['name']}")
    kv("Node", node)
    kv("Origem", spec["template_origin"])
    kv("Storage", spec["storage"])
    kv("Bridge", spec["bridge"])

    # --------------------------------------------------
    # Terraform workdir da VM
    # --------------------------------------------------
    vm_tf_dir = TF_BASE_DIR / f"vm-{vmid}"
    vm_tf_dir.mkdir(parents=True, exist_ok=True)

    for tf_file in (TF_MAIN_FILE, TF_VARS_FILE, TF_GLOBAL_TFVARS):
        if not tf_file.exists():
            err(f"Arquivo Terraform obrigatório não encontrado: {tf_file}")

        dst = vm_tf_dir / tf_file.name
        if not dst.exists():
            shutil.copy(tf_file, dst)

    # --------------------------------------------------
    # Gerar TFVARS automaticamente
    # --------------------------------------------------
    generate_tfvars(vmid)

    generated_tfvars = TF_BASE_DIR / f"vm-{vmid}.tfvars"
    tfvars = vm_tf_dir / f"vm-{vmid}.tfvars"

    if not generated_tfvars.exists():
        err("Falha ao gerar tfvars da VM")

    shutil.move(generated_tfvars, tfvars)

    # --------------------------------------------------
    # Terraform init
    # --------------------------------------------------
    blank()
    info("Inicializando Terraform")
    subprocess.run(
        ["terraform", "init"],
        cwd=vm_tf_dir,
        check=True,
    )

    # --------------------------------------------------
    # Terraform import (SEM PROMPT)
    # --------------------------------------------------
    blank()
    section("Terraform import")

    import_id = f"{node}/{vmid}"

    subprocess.run(
        [
            "terraform",
            "import",
            "-var-file",
            tfvars.name,
            "proxmox_virtual_environment_vm.vm",
            import_id,
        ],
        cwd=vm_tf_dir,
        check=True,
    )

    blank()
    ok(f"VM {vmid} importada com sucesso para o InfraForge")


# --------------------------------------------------
# Alias
# --------------------------------------------------
import_vm = run

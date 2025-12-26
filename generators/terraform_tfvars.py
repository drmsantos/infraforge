import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
SPEC_DIR = BASE_DIR / "inventory" / "vm_specs"
TF_DIR = BASE_DIR / "terraform"
SSH_KEY_FILE = Path.home() / ".ssh" / "id_rsa.pub"


def generate_tfvars(vmid: int) -> Path:
    spec_file = SPEC_DIR / f"vm-{vmid}.json"
    if not spec_file.exists():
        raise FileNotFoundError(f"Spec não encontrado: {spec_file}")

    spec = json.loads(spec_file.read_text())
    tfvars = TF_DIR / f"vm-{vmid}.tfvars"

    lines = [
        f"vmid          = {spec['vmid']}",
        f"vm_name       = \"{spec['name']}\"",
        f"target_node   = \"{spec['node']}\"",
        f"template_vmid = {spec['template_vmid']}",
        f"vm_cores      = {spec['resources']['cores']}",
        f"vm_memory     = {spec['resources']['memory']}",
        f"disk_size     = {spec['resources']['disk']}",
        f"storage       = \"{spec['storage']}\"",
        f"bridge        = \"{spec['bridge']}\"",
    ]

    
    # --------------------------------------------------
    # CLOUD-INIT
    # --------------------------------------------------
    if spec.get("template_origin") == "cloud-init":
        network = spec.get("network")
        if not network:
            raise RuntimeError("Template cloud-init exige configuração de rede")

        # Validação mínima
        for field in ("ip", "cidr", "gateway"):
            if field not in network:
                raise RuntimeError(f"network.{field} é obrigatório para cloud-init")

        # ✅ FORMATO EXATO DO PROXMOX
        # ip=192.168.15.92/24,gw=192.168.15.1
        ipconfig0 = f"ip={network['ip']}/{network['cidr']},gw={network['gateway']}"
        lines.append(f"ipconfig0 = \"{ipconfig0}\"")

        # DNS (opcional)
        if network.get("dns"):
            lines.append(f"nameserver = \"{network['dns']}\"")

        # Usuário + SSH
        if not SSH_KEY_FILE.exists():
            raise FileNotFoundError(f"Chave SSH não encontrada: {SSH_KEY_FILE}")

        ssh_key = SSH_KEY_FILE.read_text().strip()
        lines.append("ci_user = \"operador\"")
        lines.append("ci_ssh_keys = <<EOF")
        lines.append(ssh_key)
        lines.append("EOF")

    # --------------------------------------------------
    # NÃO CLOUD-INIT (ISO, etc)
    # --------------------------------------------------
    else:
        # Variáveis precisam existir para o Terraform,
        # mas devem ser null
        lines.append("ipconfig0   = null")
        lines.append("nameserver  = null")
        lines.append("ci_user     = null")
        lines.append("ci_ssh_keys = null")

    tfvars.write_text("\n".join(lines) + "\n")
    return tfvars

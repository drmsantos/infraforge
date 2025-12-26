import json
import yaml
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parents[1]
SPEC_DIR = BASE_DIR / "inventory" / "vm_specs"
CONFIG_DIR = BASE_DIR / "config"

SPEC_DIR.mkdir(exist_ok=True)

# --------------------------------------------------
# LOAD CONFIG
# --------------------------------------------------
CLOUD_CFG_FILE = CONFIG_DIR / "cloud_init.yml"
if not CLOUD_CFG_FILE.exists():
    raise FileNotFoundError("Arquivo config/cloud_init.yml não encontrado")

CLOUD_CFG = yaml.safe_load(CLOUD_CFG_FILE.read_text())


def _load_ssh_key() -> str:
    key_path = Path(
        CLOUD_CFG["cloud_init"]["ssh_public_key_path"]
    ).expanduser()

    if not key_path.exists():
        raise FileNotFoundError(f"SSH key não encontrada: {key_path}")

    return key_path.read_text().strip()


# --------------------------------------------------
# GENERATE (CONTRATO OFICIAL DO SPEC)
# --------------------------------------------------
def generate_vm_spec(data: dict) -> dict:
    """
    Gera um spec FINAL e válido para VMs ISO ou cloud-init.

    RESPONSABILIDADES DESTE MÉTODO:
    - decidir se entra network / cloud_init
    - definir template_origin
    - adicionar generated_at
    """

    # --------------------------------------------------
    # Campos obrigatórios globais
    # --------------------------------------------------
    required = [
        "vmid",
        "name",
        "node",
        "template_vmid",
        "template_name",
        "template_origin",
        "resources",
        "storage",
        "bridge",
    ]

    for key in required:
        if key not in data:
            raise ValueError(f"Campo obrigatório ausente: {key}")

    origin = data["template_origin"]

    # --------------------------------------------------
    # Base do spec (comum a todos)
    # --------------------------------------------------
    spec = {
        "vmid": data["vmid"],
        "name": data["name"],
        "node": data["node"],
        "template_vmid": data["template_vmid"],
        "template_name": data["template_name"],
        "template_origin": origin,
        "resources": data["resources"],
        "storage": data["storage"],
        "bridge": data["bridge"],
        "generated_at": datetime.utcnow().isoformat(),
    }

    # --------------------------------------------------
    # CLOUD-INIT
    # --------------------------------------------------
    if origin == "cloud-init":
        if "network" not in data:
            raise ValueError("Template cloud-init exige bloco network")

        net = data["network"]

        for k in ("ip", "gateway", "dns"):
            if k not in net or not net[k]:
                raise ValueError(f"network.{k} é obrigatório")

        if "cidr" not in net:
            net["cidr"] = 24  # padrão seguro

        spec["network"] = net
        spec["cloud_init"] = {
            "user": CLOUD_CFG["cloud_init"]["user"],
            "ssh_public_key": _load_ssh_key(),
        }

    # --------------------------------------------------
    # ISO
    # --------------------------------------------------
    elif origin == "iso":
        # ISO NÃO recebe network nem cloud_init
        pass

    else:
        raise ValueError(f"template_origin inválido: {origin}")

    return spec


# --------------------------------------------------
# SAVE (persistência apenas)
# --------------------------------------------------
def save_vm_spec(spec: dict) -> Path:
    """
    Salva o spec em disco.
    Assume que o spec JÁ foi validado.
    """

    if "vmid" not in spec:
        raise ValueError("Spec inválido: vmid ausente")

    out_file = SPEC_DIR / f"vm-{spec['vmid']}.json"
    out_file.write_text(json.dumps(spec, indent=2))
    return out_file


# --------------------------------------------------
# LOAD
# --------------------------------------------------
def load_vm_spec(vmid: int) -> dict:
    spec_file = SPEC_DIR / f"vm-{vmid}.json"

    if not spec_file.exists():
        raise FileNotFoundError(f"Spec não encontrado: {spec_file}")

    return json.loads(spec_file.read_text())

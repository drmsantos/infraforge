import json
from pathlib import Path

from infraforge.generators.vm_spec import generate_vm_spec, save_vm_spec
from infraforge.core.spec_validator import validate_spec, SpecValidationError
from infraforge.utils.output import header, section, kv, info, err, blank

BASE_DIR = Path(__file__).resolve().parents[1]
INV_FILE = BASE_DIR / "inventory" / "proxmox_inventory.json"


def choose(label, options, display_key):
    if not options:
        err(f"Nenhuma opção disponível para: {label}")

    blank()
    section(label)
    for i, opt in enumerate(options, 1):
        info(f"{i}) {opt[display_key]}")

    try:
        idx = int(input("Escolha: ")) - 1
        return options[idx]
    except Exception:
        err("Opção inválida")


def run():
    header("Create VM Spec")

    if not INV_FILE.exists():
        err("Inventário não encontrado. Execute a coleta primeiro.")

    inv = json.loads(INV_FILE.read_text())

    # --------------------------------------------------
    # NODE
    # --------------------------------------------------
    node = choose("Selecione o NODE", inv["nodes"], "name")["name"]

    # --------------------------------------------------
    # TEMPLATE (cloud-init OU iso)
    # --------------------------------------------------
    templates = [t for t in inv["templates"] if t["node"] == node]

    if not templates:
        err("Nenhum template disponível neste node")

    tpl = choose("Selecione o TEMPLATE", templates, "name")
    origin = tpl.get("origin", "iso")

    blank()
    info(f"Template selecionado: {tpl['name']} ({origin})")

    # --------------------------------------------------
    # STORAGE
    # --------------------------------------------------
    storage = choose(
        "Selecione o STORAGE",
        [s for s in inv["storages"] if s["node"] == node],
        "storage",
    )["storage"]

    # --------------------------------------------------
    # BRIDGE
    # --------------------------------------------------
    bridge = choose(
        "Selecione a BRIDGE",
        [b for b in inv["bridges"] if b["node"] == node],
        "bridge",
    )["bridge"]

    # --------------------------------------------------
    # VM DATA
    # --------------------------------------------------
    blank()
    section("Dados da VM")

    try:
        vmid = int(input("VMID: "))
        name = input("Nome da VM: ").strip()
        cores = int(input("vCPUs: "))
        memory = int(input("Memória (MB): "))
        disk = int(input("Disco (GB): "))
    except Exception:
        err("Dados inválidos informados")

    # --------------------------------------------------
    # DATA BASE
    # --------------------------------------------------
    data = {
        "vmid": vmid,
        "name": name,
        "node": node,
        "template_vmid": tpl["vmid"],
        "template_name": tpl["name"],
        "template_origin": origin,
        "resources": {
            "cores": cores,
            "memory": memory,
            "disk": disk,
        },
        "storage": storage,
        "bridge": bridge,
    }

    # --------------------------------------------------
    # CLOUD-INIT (CONDICIONAL)
    # --------------------------------------------------
    if origin == "cloud-init":
        blank()
        section("Configuração de rede (cloud-init)")

        ip_cidr = input("IP (ex: 192.168.15.90/24): ").strip()
        gateway = input("Gateway: ").strip()
        dns = input("DNS: ").strip()

        try:
            ip, cidr = ip_cidr.split("/")
            cidr = int(cidr)
        except Exception:
            err("IP inválido. Use o formato IP/CIDR")

        data["network"] = {
            "ip": ip,
            "cidr": cidr,
            "gateway": gateway,
            "dns": dns,
        }

    # --------------------------------------------------
    # GERAR + VALIDAR + SALVAR
    # --------------------------------------------------
    try:
        spec = generate_vm_spec(data)
        validate_spec(spec)
    except SpecValidationError as e:
        err(f"Spec inválido: {e}")

    out = save_vm_spec(spec)

    blank()
    kv("Arquivo", out)
    kv("Template", tpl["name"])
    kv("Node", node)
    info("Especificação da VM gerada com sucesso")


if __name__ == "__main__":
    run()

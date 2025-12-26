import json
from pathlib import Path
from infraforge.generators.vm_spec import save_vm_spec

BASE_DIR = Path(__file__).resolve().parents[1]
INV_FILE = BASE_DIR / "inventory" / "proxmox_inventory.json"


def choose(label, options, display_key):
    if not options:
        raise RuntimeError(f"Nenhuma opção disponível para {label}")

    print(f"\n{label}")
    for i, opt in enumerate(options, 1):
        print(f"{i}) {opt[display_key]}")

    while True:
        try:
            idx = int(input("Escolha: ")) - 1
            return options[idx]
        except (ValueError, IndexError):
            print("❌ Opção inválida, tente novamente.")


def run():
    if not INV_FILE.exists():
        raise FileNotFoundError("Inventário não encontrado. Execute a coleta primeiro.")

    inv = json.loads(INV_FILE.read_text())

    # -------------------------
    # NODE
    # -------------------------
    node_obj = choose(
        "Selecione o NODE:",
        inv["nodes"],
        display_key="name",
    )
    node = node_obj["name"]

    # -------------------------
    # TEMPLATE
    # -------------------------
    templates = [t for t in inv["templates"] if t["node"] == node]
    tpl = choose(
        "Selecione o TEMPLATE:",
        templates,
        display_key="name",
    )

    template_origin = tpl.get("origin") or "iso"

    print(f"\nℹ Template selecionado: {tpl['name']} ({template_origin})")

    # -------------------------
    # STORAGE
    # -------------------------
    storages = [s for s in inv["storages"] if s["node"] == node]
    storage = choose(
        "Selecione o STORAGE:",
        storages,
        display_key="storage",
    )

    # -------------------------
    # BRIDGE
    # -------------------------
    bridges = [b for b in inv["bridges"] if b["node"] == node]
    bridge = choose(
        "Selecione a BRIDGE:",
        bridges,
        display_key="bridge",
    )

    # -------------------------
    # VM DATA
    # -------------------------
    print("\n=== Dados da VM ===")
    vmid = int(input("VMID: ").strip())
    name = input("Nome da VM: ").strip()
    cores = int(input("vCPUs: ").strip())
    memory = int(input("Memória (MB): ").strip())
    disk = int(input("Disco (GB): ").strip())

    # -------------------------
    # SPEC BASE
    # -------------------------
    spec = {
        "vmid": vmid,
        "name": name,
        "node": node,

        "template_vmid": tpl["vmid"],
        "template_name": tpl["name"],
        "template_origin": template_origin,

        "resources": {
            "cores": cores,
            "memory": memory,
            "disk": disk,
        },
        "storage": storage["storage"],
        "bridge": bridge["bridge"],
    }

    # -------------------------
    # CLOUD-INIT
    # -------------------------
    if template_origin == "cloud-init":
        print("\nConfiguração de rede (cloud-init)")
        ip = input("IP (ex: 192.168.15.50/24): ").strip()
        gateway = input("Gateway: ").strip()
        dns = input("DNS: ").strip()

        if not ip:
            raise RuntimeError("IP é obrigatório para cloud-init")

        spec["network"] = {
            "ip": ip,
            "gateway": gateway,
            "dns": dns,
        }

    # -------------------------
    # SALVAR SPEC
    # -------------------------
    out = save_vm_spec(spec)

    print("\n✔ Especificação da VM gerada com sucesso:")
    print(f"  {out}")


if __name__ == "__main__":
    run()

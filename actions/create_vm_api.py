# actions/create_vm_api.py

from typing import Dict
from datetime import datetime

from infraforge.generators.vm_spec import generate_vm_spec, save_vm_spec
from infraforge.core.spec_validator import validate_spec, SpecValidationError

# Resolver VMID do template (mesmo critério do CLI)
from infraforge.collectors.proxmox_templates import resolve_template_vmid


def create_vm_api(payload: Dict) -> str:
    """
    Cria um SPEC de VM via API (REST).
    NÃO cria VM no Proxmox, apenas gera o spec gerenciado pelo InfraForge.

    Fluxo:
      payload (JSON) → normalização → validação → persistência

    Retorna:
      Caminho do arquivo spec gerado (ex: inventory/vm_specs/vm-200.json)
    """

    if not isinstance(payload, dict):
        raise ValueError("Payload inválido (esperado JSON/dict)")

    # --------------------------------------------------
    # Campos obrigatórios (contrato da API)
    # --------------------------------------------------
    required = [
        "vmid",
        "name",
        "node",
        "template_name",
        "resources",
        "storage",
        "bridge",
    ]

    for key in required:
        if key not in payload:
            raise ValueError(f"Campo obrigatório ausente: {key}")

    payload = payload.copy()

    # --------------------------------------------------
    # Resolver TEMPLATE VMID (obrigatório para clone)
    # --------------------------------------------------
    payload["template_vmid"] = payload.get("template_vmid")

    if payload["template_vmid"] is None:
        payload["template_vmid"] = resolve_template_vmid(
            template_name=payload["template_name"],
            node=payload["node"]
        )

    if payload["template_vmid"] is None:
        raise ValueError(
            f"Não foi possível resolver VMID do template '{payload['template_name']}'"
        )

    # --------------------------------------------------
    # Normalizar RESOURCES (API → Terraform)
    # --------------------------------------------------
    resources = payload["resources"]

    try:
        payload["vm_cores"]  = int(resources["cpu"])
        payload["vm_memory"] = int(resources["memory"])
        payload["disk_size"] = int(resources["disk"])
    except KeyError as e:
        raise ValueError(f"Campo ausente em resources: {e}")

    # --------------------------------------------------
    # Normalizar NETWORK
    # --------------------------------------------------
    network = payload.get("network")

    if network is None:
        # Default seguro
        payload["network"] = {"mode": "dhcp"}

    elif network.get("mode") == "static":
        required_net = ["ipv4_address", "gateway"]
        for k in required_net:
            if k not in network:
                raise ValueError(f"Campo obrigatório em network.static: {k}")

    # --------------------------------------------------
    # Metadados InfraForge
    # --------------------------------------------------
    payload["generated_at"] = datetime.utcnow().isoformat()
    payload["imported"] = False

    # --------------------------------------------------
    # Gerar SPEC oficial
    # --------------------------------------------------
    try:
        spec = generate_vm_spec(payload)
        validate_spec(spec)
    except SpecValidationError:
        raise
    except Exception as e:
        raise RuntimeError(f"Falha ao gerar spec: {e}")

    # --------------------------------------------------
    # Persistir SPEC
    # --------------------------------------------------
    path = save_vm_spec(spec)
    return path

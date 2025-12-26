# core/spec_validator.py

from typing import Dict


class SpecValidationError(Exception):
    pass


def validate_spec(spec: Dict):
    """
    Valida o contrato oficial do VM Spec do InfraForge.
    """

    # --------------------------------------------------
    # Campos obrigatórios globais
    # --------------------------------------------------
    required = [
        "vmid",
        "name",
        "node",
        "template_name",
        "template_origin",
        "resources",
        "storage",
        "bridge",
        "generated_at",
    ]

    for key in required:
        if key not in spec:
            raise SpecValidationError(f"Campo obrigatório ausente: {key}")

    # --------------------------------------------------
    # Resources
    # --------------------------------------------------
    res = spec["resources"]

    for r in ("cores", "memory", "disk"):
        if r not in res:
            raise SpecValidationError(f"resources.{r} é obrigatório")

        if not isinstance(res[r], int) or res[r] <= 0:
            raise SpecValidationError(f"resources.{r} deve ser inteiro > 0")

    # --------------------------------------------------
    # Template origin
    # --------------------------------------------------
    origin = spec["template_origin"]

    if origin not in ("cloud-init", "iso", "import"):
        raise SpecValidationError(f"template_origin inválido: {origin}")

    # --------------------------------------------------
    # CLOUD-INIT
    # --------------------------------------------------
    if origin == "cloud-init":
        _validate_cloud_init(spec)

    # --------------------------------------------------
    # ISO (instalação manual)
    # --------------------------------------------------
    elif origin == "iso":
        if "cloud_init" in spec:
            raise SpecValidationError(
                "template iso NÃO pode conter cloud_init"
            )

        if "network" in spec:
            raise SpecValidationError(
                "template iso NÃO pode conter network"
            )

    # --------------------------------------------------
    # IMPORT (estado real do Proxmox)
    # --------------------------------------------------
    elif origin == "import":
        # IMPORT é permissivo:
        # - pode ter network
        # - NÃO exige cloud_init
        # - NÃO exige template_vmid
        pass


# --------------------------------------------------
# CLOUD-INIT VALIDATION
# --------------------------------------------------
def _validate_cloud_init(spec: Dict):
    if "network" not in spec:
        raise SpecValidationError("cloud-init exige bloco network")

    net = spec["network"]

    for key in ("ip", "gateway"):
        if key not in net or not net[key]:
            raise SpecValidationError(f"network.{key} é obrigatório")

    if "cloud_init" not in spec:
        raise SpecValidationError("cloud-init exige bloco cloud_init")

    ci = spec["cloud_init"]

    if "user" not in ci or not ci["user"]:
        raise SpecValidationError("cloud_init.user é obrigatório")

    if "ssh_public_key" not in ci or not ci["ssh_public_key"]:
        raise SpecValidationError("cloud_init.ssh_public_key é obrigatório")

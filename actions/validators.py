def validate_by_origin(spec: dict):
    origin = spec.get("template_origin", "iso")

    network = spec.get("network")
    ci_user = spec.get("ci_user")
    ssh_key = spec.get("ci_ssh_key")

    # ------------------------
    # CLOUD-INIT
    # ------------------------
    if origin == "cloud-init":
        if not network:
            raise RuntimeError(
                "Template cloud-init exige configuração de rede (IP/GW/DNS)"
            )

        for key in ["ip", "gateway", "dns"]:
            if key not in network or not network[key]:
                raise RuntimeError(
                    f"Template cloud-init exige network.{key}"
                )

        if not ci_user:
            raise RuntimeError(
                "Template cloud-init exige ci_user"
            )

        if not ssh_key:
            raise RuntimeError(
                "Template cloud-init exige ci_ssh_key"
            )

    # ------------------------
    # ISO / OUTROS
    # ------------------------
    else:
        if network:
            raise RuntimeError(
                f"Template '{origin}' NÃO pode receber configuração de rede (cloud-init)"
            )

        if ci_user or ssh_key:
            raise RuntimeError(
                f"Template '{origin}' NÃO pode receber usuário ou chave SSH"
            )

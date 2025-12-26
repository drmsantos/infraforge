from infraforge.db.database import connect
from infraforge.utils.output import header, section, info, ok, warn, err
from pathlib import Path


def _fmt(v):
    return v if v is not None else "-"


def run(template_vmid: int, dry_run: bool = True):
    header("Template Clone (dry-run)")

    conn = connect()
    cur = conn.cursor()

    # -------------------------------------------------
    # Buscar template no banco
    # -------------------------------------------------
    tpl = cur.execute(
        """
        SELECT vmid, name, node, cores, memory, origin
        FROM templates
        WHERE vmid = ?
        """,
        (template_vmid,),
    ).fetchone()

    if not tpl:
        conn.close()
        err(f"Template {template_vmid} não encontrado")

    # -------------------------------------------------
    # Buscar infra disponível no node
    # -------------------------------------------------
    storages_rows = cur.execute(
        "SELECT storage FROM storages WHERE node = ?",
        (tpl["node"],),
    ).fetchall()

    bridges_rows = cur.execute(
        "SELECT bridge FROM bridges WHERE node = ?",
        (tpl["node"],),
    ).fetchall()

    conn.close()

    storages = {s["storage"] for s in storages_rows}
    bridges = {b["bridge"] for b in bridges_rows}

    # -------------------------------------------------
    # Exibição base
    # -------------------------------------------------
    section("Template")
    info(f"Nome:   {_fmt(tpl['name'])}")
    info(f"VMID:   {_fmt(tpl['vmid'])}")
    info(f"Node:   {_fmt(tpl['node'])}")
    info(f"Origin: {_fmt(tpl['origin'])}")

    # -------------------------------------------------
    # Validações
    # -------------------------------------------------
    section("Validações")

    errors = []

    if tpl["origin"] == "cloud-init":
        info("Template cloud-init detectado")
        info("Exige: usuário, chave SSH e IP/Gateway/DNS")

    if not storages:
        errors.append("Nenhum storage disponível no node")
    else:
        ok("Storage disponível")

    if not bridges:
        errors.append("Nenhuma bridge disponível no node")
    else:
        ok("Bridge disponível")

    if errors:
        warn("Erros de validação encontrados")
        for e in errors:
            warn(e)
        return

    # -------------------------------------------------
    # Preview de criação (exemplo padrão)
    # -------------------------------------------------
    section("Preview de VM (exemplo)")

    info("VMID:     <definir>")
    info("CPU:      2 cores")
    info("Memory:   2048 MB")
    info("Disk:     20 GB")
    info(f"Storage:  {next(iter(storages))}")
    info(f"Bridge:   {next(iter(bridges))}")

    if tpl["origin"] == "cloud-init":
        info("User:     operador")
        info("SSH:      ~/.ssh/id_rsa.pub")

    ok("Template pronto para clone")

    if dry_run:
        info("DRY-RUN concluído (nenhuma ação executada)")

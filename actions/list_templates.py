from infraforge.db.database import connect
from infraforge.utils.output import header, table, section, kv, warn, blank


# -------------------------------------------------
# Formatadores
# -------------------------------------------------
def fmt_cores(value):
    """
    Templates não possuem cores fixos.
    """
    return value if value is not None else "(definido no clone)"


def fmt_memory(value):
    """
    Converte bytes → MB quando necessário.
    """
    if value is None:
        return "-"
    return value // 1024 // 1024


def fmt(value):
    """
    Fallback seguro.
    """
    return value if value is not None else "-"


# -------------------------------------------------
# LIST
# -------------------------------------------------
def list_templates(only_cloud_init: bool = False):
    header("List Templates")

    conn = connect()
    cur = conn.cursor()

    rows = cur.execute("""
        SELECT vmid, name, node, cores, memory, origin
        FROM templates
        ORDER BY vmid
    """).fetchall()

    conn.close()

    if not rows:
        warn("Nenhum template encontrado")
        return

    headers = ["VMID", "NAME", "NODE", "CORES", "MEM(MB)", "ORIGIN"]
    table_rows = []

    for r in rows:
        if only_cloud_init and r["origin"] != "cloud-init":
            continue

        table_rows.append([
            str(r["vmid"]),
            r["name"][:29],
            r["node"],
            str(fmt_cores(r["cores"])),
            str(fmt_memory(r["memory"])),
            fmt(r["origin"]),
        ])

    if not table_rows:
        warn("Nenhum template corresponde ao filtro")
        return

    blank()
    print("🧩 TEMPLATES DISPONÍVEIS\n")
    table(headers, table_rows)
    blank()


# -------------------------------------------------
# INSPECT
# -------------------------------------------------
def inspect_template(vmid: int):
    header("Inspect Template")

    conn = connect()
    cur = conn.cursor()

    row = cur.execute("""
        SELECT vmid, name, node, cores, memory, origin
        FROM templates
        WHERE vmid = ?
    """, (vmid,)).fetchone()

    conn.close()

    if not row:
        warn(f"Template {vmid} não encontrado")
        return

    blank()
    section("Detalhes do Template")
    kv("VMID", row["vmid"])
    kv("Nome", row["name"])
    kv("Node", row["node"])
    kv("Cores", fmt_cores(row["cores"]))
    kv("Memória MB", fmt_memory(row["memory"]))
    kv("Origem", fmt(row["origin"]))
    kv(
        "Pronto para clone",
        "yes" if row["origin"] in ["cloud-init", "iso"] else "no"
    )

    blank()


# -------------------------------------------------
# Aliases usados pelo infraforge.py
# -------------------------------------------------
run = list_templates

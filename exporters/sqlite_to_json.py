import json
from pathlib import Path
from infraforge.db.database import connect

BASE_DIR = Path(__file__).resolve().parents[1]
INV_DIR = BASE_DIR / "inventory"
INV_DIR.mkdir(exist_ok=True)


def get_last_collection_time(conn):
    """
    Retorna o timestamp da última coleta registrada.
    """
    cur = conn.cursor()
    row = cur.execute(
        "SELECT MAX(collected_at) FROM collections"
    ).fetchone()
    return row[0]


def export_table_snapshot(table, filename, time_field="last_seen"):
    """
    Exporta um snapshot da tabela baseado no último ciclo de coleta.
    Todas as colunas da tabela são exportadas (incluindo 'origin').
    """
    conn = connect()
    cur = conn.cursor()

    last_time = get_last_collection_time(conn)
    if not last_time:
        raise RuntimeError("Nenhuma coleta encontrada")

    rows = cur.execute(
        f"""
        SELECT *
        FROM {table}
        WHERE {time_field} = ?
        """,
        (last_time,),
    ).fetchall()

    # sqlite3.Row → dict (todas as colunas)
    data = [dict(r) for r in rows]

    out = INV_DIR / filename
    out.write_text(json.dumps(data, indent=2))

    conn.close()
    print(f"✔ Snapshot exportado: {filename} ({len(data)} registros)")


def export_all():
    """
    Exporta snapshots individuais e gera o inventário agregado.
    """
    export_table_snapshot("nodes", "nodes.json")
    export_table_snapshot("storages", "storages.json")
    export_table_snapshot("bridges", "bridges.json")
    export_table_snapshot("templates", "templates.json")  # inclui 'origin'
    export_table_snapshot("vms", "vms.json")

    aggregated = {}
    for name in ["nodes", "storages", "bridges", "templates", "vms"]:
        aggregated[name] = json.loads(
            (INV_DIR / f"{name}.json").read_text()
        )

    agg = INV_DIR / "proxmox_inventory.json"
    agg.write_text(json.dumps(aggregated, indent=2))

    print("✔ Inventário agregado sobrescrito (snapshot)")


if __name__ == "__main__":
    export_all()

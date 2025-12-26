from infraforge.db.database import connect


def list_managed_vmids() -> list[int]:
    """
    Retorna lista de VMIDs gerenciados pelo InfraForge (fonte: SQLite)
    """
    conn = connect()
    cur = conn.cursor()

    rows = cur.execute(
        "SELECT vmid FROM vms ORDER BY vmid"
    ).fetchall()

    conn.close()

    return [r["vmid"] for r in rows]

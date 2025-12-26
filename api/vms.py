from infraforge.db.database import connect


def list_vms():
    conn = connect()
    cur = conn.cursor()

    rows = cur.execute("""
        SELECT vmid, name, node, status
        FROM vms
        ORDER BY vmid
    """).fetchall()

    conn.close()

    return [dict(r) for r in rows]


def get_vm(vmid: int):
    conn = connect()
    cur = conn.cursor()

    row = cur.execute(
        "SELECT * FROM vms WHERE vmid = ?",
        (vmid,),
    ).fetchone()

    conn.close()

    return dict(row) if row else None

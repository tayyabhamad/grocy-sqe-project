#!/usr/bin/env python3
"""Control isolated Grocy test instances (create / start / stop / seed / snapshot / reset).

Every instance lives in instances/<name>/ (git-ignored) with its own config.php and
SQLite database, and is served by PHP's built-in web server on its own port, so several
test suites can run at the same time without touching each other's data.

    python -I tests/team/scripts/grocyctl.py up    <name> <port>   # create+start+seed (first run) or reset
    python -I tests/team/scripts/grocyctl.py reset <name>          # restore the seeded golden database
    python -I tests/team/scripts/grocyctl.py stop  <name>
    python -I tests/team/scripts/grocyctl.py info  <name>          # prints JSON with ids, users and API keys

PHP is taken from $PHP_BIN, else ../tools/php/php.exe (Windows set-up), else "php" on PATH.
"""
import argparse
import json
import os
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
INSTANCES = os.path.join(ROOT, "instances")
SEED_FILE = os.path.join(os.path.dirname(__file__), "seed_data.json")


def php_bin():
    if os.environ.get("PHP_BIN"):
        return os.environ["PHP_BIN"]
    local = os.path.join(ROOT, "..", "tools", "php", "php.exe")
    return os.path.abspath(local) if os.path.exists(local) else "php"


def idir(name):
    return os.path.join(INSTANCES, name)


def db_path(name):
    return os.path.join(idir(name), "grocy.db")


def http(method, url, body=None, key=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if key:
        req.add_header("GROCY-API-KEY", key)
    def decode(raw):
        if not raw:
            return None
        try:
            return json.loads(raw)
        except ValueError:
            return raw.decode(errors="replace")

    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, decode(r.read())
    except urllib.error.HTTPError as e:
        return e.code, decode(e.read())


def create(name):
    d = idir(name)
    os.makedirs(os.path.join(d, "viewcache"), exist_ok=True)
    if not os.path.exists(os.path.join(d, "config.php")):
        shutil.copy(os.path.join(ROOT, "config-dist.php"), os.path.join(d, "config.php"))
    if not os.path.exists(os.path.join(d, "plugins")):
        shutil.copytree(os.path.join(ROOT, "data", "plugins"), os.path.join(d, "plugins"))
    return d


def start(name, port):
    create(name)
    env = dict(os.environ, GROCY_DATAPATH=f"instances/{name}")
    log = open(os.path.join(INSTANCES, f"{name}.log"), "ab")
    kwargs = {}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | 0x00000008  # DETACHED_PROCESS
    else:
        kwargs["start_new_session"] = True
    proc = subprocess.Popen([php_bin(), "-S", f"127.0.0.1:{port}", "-t", "public"], cwd=ROOT, env=env,
                            stdout=log, stderr=log, stdin=subprocess.DEVNULL, **kwargs)
    with open(os.path.join(idir(name), "server.json"), "w") as f:
        json.dump({"pid": proc.pid, "port": port}, f)
    base = f"http://127.0.0.1:{port}"
    for _ in range(60):
        try:
            status, _ = http("GET", base + "/login", timeout=5)
            if status == 200:
                break
        except Exception:
            pass
        time.sleep(0.5)
    else:
        raise SystemExit(f"Grocy did not start on port {port}; see instances/{name}.log")
    # First request to "/" runs Grocy's schema migrations.
    status, body = http("GET", base + "/", timeout=300)
    if status not in (200, 302):
        raise SystemExit(f"migration failed ({status}): {str(body)[:400]}")
    return base


def stop(name):
    p = os.path.join(idir(name), "server.json")
    if not os.path.exists(p):
        return
    pid = json.load(open(p))["pid"]
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        else:
            os.killpg(pid, signal.SIGTERM)
    except Exception:
        pass
    os.remove(p)


def port_of(name):
    return json.load(open(os.path.join(idir(name), "server.json")))["port"]


def seed(name):
    """Create the synthetic test data described in seed_data.json (deterministic ids and keys)."""
    spec = json.load(open(SEED_FILE))
    base = f"http://127.0.0.1:{port_of(name)}/api"
    con = sqlite3.connect(db_path(name))
    con.execute("INSERT OR IGNORE INTO api_keys (api_key, user_id, expires, description) VALUES (?, 1, '2999-12-31 23:59:59', 'SQE admin key')",
                (spec["users"]["admin"]["api_key"],))
    con.commit()
    admin_key = spec["users"]["admin"]["api_key"]
    perm_ids = {r[1]: r[0] for r in con.execute("SELECT id, name FROM permission_hierarchy")}
    info = {"base_url": base[:-4], "users": {}, "locations": {}, "quantity_units": {}, "products": {}}
    info["users"]["admin"] = {"id": 1, **spec["users"]["admin"]}

    def ok(status, body, what):
        if status >= 300:
            raise SystemExit(f"seed step '{what}' failed: {status} {body}")
        return body

    for uname, u in spec["users"].items():
        if uname == "admin":
            continue
        ok(*http("POST", base + "/users", {"username": u["username"], "password": u["password"],
                                            "first_name": u["first_name"], "last_name": u["last_name"]}, admin_key), "user " + uname)
        users = ok(*http("GET", base + "/users", key=admin_key), "list users")
        uid = int(next(x["id"] for x in users if x["username"] == u["username"]))
        ok(*http("PUT", base + f"/users/{uid}/permissions", {"permissions": [perm_ids[p] for p in u["permissions"]]}, admin_key), "perms " + uname)
        con.execute("INSERT INTO api_keys (api_key, user_id, expires, description) VALUES (?, ?, '2999-12-31 23:59:59', ?)",
                    (u["api_key"], uid, f"SQE {uname} key"))
        con.commit()
        info["users"][uname] = {"id": uid, **u}

    existing_qu = {q["name"]: q["id"] for q in http("GET", base + "/objects/quantity_units", key=admin_key)[1]}
    for qname in spec["quantity_units"]:
        if qname in existing_qu:
            info["quantity_units"][qname] = int(existing_qu[qname])
        else:
            body = ok(*http("POST", base + "/objects/quantity_units", {"name": qname, "name_plural": qname + "s"}, admin_key), "qu " + qname)
            info["quantity_units"][qname] = int(body["created_object_id"])

    existing_loc = {l["name"]: l["id"] for l in http("GET", base + "/objects/locations", key=admin_key)[1]}
    for lname, l in spec["locations"].items():
        if lname in existing_loc:
            info["locations"][lname] = int(existing_loc[lname])
            continue
        body = ok(*http("POST", base + "/objects/locations", {"name": lname, "is_freezer": l["is_freezer"]}, admin_key), "location " + lname)
        info["locations"][lname] = int(body["created_object_id"])

    for key, p in spec["products"].items():
        payload = {k: v for k, v in p.items() if k not in ("location", "qu", "initial_stock")}
        payload["location_id"] = info["locations"][p["location"]]
        payload["qu_id_purchase"] = payload["qu_id_stock"] = payload["qu_id_consume"] = payload["qu_id_price"] = info["quantity_units"][p["qu"]]
        body = ok(*http("POST", base + "/objects/products", payload, admin_key), "product " + key)
        pid = int(body["created_object_id"])
        info["products"][key] = {"id": pid, "name": p["name"]}
        if p.get("initial_stock"):
            st = p["initial_stock"]
            ok(*http("POST", base + f"/stock/products/{pid}/add",
                     {"amount": st["amount"], "best_before_date": st["best_before_date"], "price": st.get("price", 1),
                      "transaction_type": "purchase", "location_id": payload["location_id"]}, admin_key), "stock " + key)

    con.close()
    with open(os.path.join(idir(name), "seed_info.json"), "w") as f:
        json.dump(info, f, indent=2)
    return info


def snapshot(name):
    shutil.copy(db_path(name), os.path.join(idir(name), "golden.db"))
    shutil.copy(os.path.join(idir(name), "seed_info.json"), os.path.join(idir(name), "golden_seed_info.json"))


def reset(name):
    golden = os.path.join(idir(name), "golden.db")
    if not os.path.exists(golden):
        raise SystemExit(f"no golden snapshot for {name}; run 'up' first")
    for ext in ("", "-wal", "-shm", "-journal"):
        p = db_path(name) + ext
        if os.path.exists(p):
            os.remove(p)
    shutil.copy(golden, db_path(name))
    shutil.copy(os.path.join(idir(name), "golden_seed_info.json"), os.path.join(idir(name), "seed_info.json"))


def up(name, port):
    stop(name)
    if os.path.exists(os.path.join(idir(name), "golden.db")):
        reset(name)
        start(name, port)
    else:
        if os.path.exists(db_path(name)):
            os.remove(db_path(name))
        start(name, port)
        seed(name)
        snapshot(name)
    print(json.dumps(json.load(open(os.path.join(idir(name), "seed_info.json"))), indent=2))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["up", "start", "stop", "seed", "snapshot", "reset", "info", "destroy"])
    ap.add_argument("name")
    ap.add_argument("port", nargs="?", type=int)
    a = ap.parse_args()
    if a.cmd == "up":
        up(a.name, a.port)
    elif a.cmd == "start":
        print(start(a.name, a.port))
    elif a.cmd == "stop":
        stop(a.name)
    elif a.cmd == "seed":
        print(json.dumps(seed(a.name), indent=2))
    elif a.cmd == "snapshot":
        snapshot(a.name)
    elif a.cmd == "reset":
        reset(a.name)
    elif a.cmd == "info":
        print(open(os.path.join(idir(a.name), "seed_info.json")).read())
    elif a.cmd == "destroy":
        stop(a.name)
        shutil.rmtree(idir(a.name), ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())

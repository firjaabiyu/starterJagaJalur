#!/usr/bin/env python3
"""JagaJalur starter: download, set up and run the backend and the frontend locally.

Run through START-JAGAJALUR (.command / .bat / .sh), which first provides this
script's own Python, Node and (on macOS and Linux) PostgreSQL + PostGIS in
.jagajalur/env. Everything lives inside the starter folder:

    .jagajalur/env       tools (conda-forge)
    .jagajalur/pgdata    the database cluster this starter owns
    .jagajalur/logs      setup, postgres, worker, api, frontend logs
    .jagajalur/run.json  ports and process ids of the running instance

Commands:
    python jagajalur.py            start (or restart) everything
    python jagajalur.py stop       stop everything
    python jagajalur.py --reset    start with the demo data loaded from scratch

Same code on macOS, Linux and Windows. Standard library only.
"""

from __future__ import annotations

import hashlib
import http.cookiejar
import json
import os
import re
import secrets
import shutil
import signal
import socket
import string
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import webbrowser
import zipfile
from pathlib import Path

# ----------------------------------------------------------------------- settings
OWNER = "Nandra-png"
REPOS = {
    "backend": os.environ.get("BACKEND_REPO", f"https://github.com/{OWNER}/jagajalur-backend.git"),
    "frontend": os.environ.get("FRONTEND_REPO", f"https://github.com/{OWNER}/jagajalur-frontend.git"),
}
BRANCH = os.environ.get("JJ_BRANCH", "master")
DEMO_USER = "uji-gerbang@contoh.test"
OPS_USER = "uji-ops@contoh.test"
PORT_START = {"db": 5432, "api": 4000, "web": 3000}

IS_WIN = os.name == "nt"
HERE = Path(__file__).resolve().parent.parent          # the starter folder
JJ = HERE / ".jagajalur"
ENV = JJ / "env"
LOGS = JJ / "logs"
PGDATA = JJ / "pgdata"
RUN_FILE = JJ / "run.json"
SETUP_LOG = LOGS / "setup.log"
BE = HERE / "jagajalur-backend"
FE = HERE / "jagajalur-frontend"
CREDS = Path.home() / "jagajalur-private" / "demo-credentials.txt"
CSP_MARK = "jagajalur-starter: local CSP fix"

# ----------------------------------------------------------------------- output
if IS_WIN:
    os.system("")  # turns on ANSI colours in the Windows console

def _c(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if sys.stdout.isatty() or IS_WIN else text

def step(n: int, title: str) -> None:
    print(f"\n{_c('1', f'[{n}/8] {title}')}", flush=True)
    log(f"\n===== [{n}/8] {title}")

def ok(msg: str) -> None:
    print(f"  {_c('32', 'OK')}    {msg}", flush=True)

def info(msg: str) -> None:
    print(f"  {_c('36', '..')}    {msg}", flush=True)

def warn(msg: str) -> None:
    print(f"  {_c('33', 'WARN')}  {msg}", flush=True)
    log(f"WARN {msg}")

class Stop(Exception):
    def __init__(self, msg: str, logfile: Path | None = None):
        super().__init__(msg)
        self.logfile = logfile

def log(text: str) -> None:
    LOGS.mkdir(parents=True, exist_ok=True)
    with open(SETUP_LOG, "a", encoding="utf-8") as f:
        f.write(text.rstrip("\n") + "\n")

def tail(path: Path, n: int = 20) -> str:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return "\n".join("    " + ln for ln in lines[-n:])

# ----------------------------------------------------------------------- tools
def env_bin_dirs() -> list[Path]:
    if IS_WIN:
        return [ENV, ENV / "Library" / "bin", ENV / "Scripts", ENV / "Library" / "usr" / "bin"]
    return [ENV / "bin"]

def tool_env(extra: dict | None = None, pg_bin: Path | None = None) -> dict:
    e = dict(os.environ)
    dirs = [str(d) for d in env_bin_dirs()]
    if pg_bin:
        dirs.insert(0, str(pg_bin))
    e["PATH"] = os.pathsep.join(dirs + [e.get("PATH", "")])
    for k in ("NODE_ENV", "PYTHONHOME", "PYTHONPATH", "PGHOST", "PGPORT", "PGUSER",
              "PGPASSWORD", "PGDATABASE", "npm_config_prefix"):
        e.pop(k, None)
    if extra:
        e.update({k: str(v) for k, v in extra.items()})
    return e

def node_exe() -> Path:
    return ENV / ("node.exe" if IS_WIN else "bin/node")

def npm_cli() -> Path:
    if IS_WIN:
        return ENV / "node_modules" / "npm" / "bin" / "npm-cli.js"
    return ENV / "lib" / "node_modules" / "npm" / "bin" / "npm-cli.js"

def npm(*args: str) -> list[str]:
    return [str(node_exe()), str(npm_cli()), *args]

def venv_python(repo: Path) -> Path:
    return repo / ".venv" / ("Scripts/python.exe" if IS_WIN else "bin/python")

def run(cmd: list, cwd: Path | None = None, env: dict | None = None, label: str = "",
        stdin: str | None = None, check: bool = True, secret: bool = False) -> subprocess.CompletedProcess:
    """Run to completion; output goes to setup.log. Arguments are never logged:
    they can hold a connection URL or a password hash."""
    log(f"--- {label or Path(str(cmd[0])).name} ({Path(str(cmd[0])).name})")
    p = subprocess.run([str(c) for c in cmd], cwd=str(cwd) if cwd else None, env=env,
                       input=stdin, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    out = (p.stderr or "") if secret else (p.stdout or "") + (p.stderr or "")
    if out.strip():
        log(out)
    if check and p.returncode != 0:
        raise Stop(f"{label or cmd[0]} gagal (kode {p.returncode}).", SETUP_LOG)
    return p

# ----------------------------------------------------------------------- ports
def port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        if s.connect_ex(("127.0.0.1", port)) == 0:
            return True
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if not IS_WIN:
                # Same as Node and PostgreSQL do: connections still in TIME_WAIT
                # after a restart do not make the port unusable.
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("127.0.0.1", port))
    except OSError:
        return True
    return False

def free_port(start: int, taken: set[int]) -> int:
    for p in range(start, start + 200):
        if p not in taken and not port_in_use(p):
            return p
    raise Stop(f"Tidak ada port kosong di {start}-{start + 199}.")

# ----------------------------------------------------------------------- processes
def start_detached(cmd: list, cwd: Path, env: dict, logfile: Path) -> int:
    """Start a service that outlives this window. Returns its pid."""
    logfile.parent.mkdir(parents=True, exist_ok=True)
    out = open(logfile, "ab")
    kw: dict = dict(cwd=str(cwd), env=env, stdout=out, stderr=subprocess.STDOUT,
                    stdin=subprocess.DEVNULL)
    if IS_WIN:
        # Own hidden console: survives closing the START window, and the child
        # processes Next.js spawns inherit it instead of each opening a window.
        kw["creationflags"] = (subprocess.CREATE_NEW_PROCESS_GROUP
                               | 0x08000000)  # CREATE_NO_WINDOW
    else:
        kw["start_new_session"] = True
    p = subprocess.Popen([str(c) for c in cmd], **kw)
    return p.pid

def alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if IS_WIN:
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                           text=True, errors="replace")
        return str(pid) in r.stdout
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False

def started_at(pid: int) -> str:
    """Process start time as the OS reports it; with the pid it identifies a process
    even after npm renames itself or the pid is reused after a reboot."""
    if IS_WIN:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').CreationDate"],
                           capture_output=True, text=True, errors="replace")
    else:
        r = subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True,
                           errors="replace", env={**os.environ, "LC_ALL": "C"})
    return r.stdout.strip()

def ours(pid: int, start: str) -> bool:
    """Only stop a saved pid when it is still the process this starter started."""
    return bool(start) and alive(pid) and started_at(pid) == start

def kill_tree(pid: int) -> None:
    if not alive(pid):
        return
    if IS_WIN:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)
        return
    try:
        os.killpg(pid, signal.SIGTERM)
    except OSError:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            return
    for _ in range(50):
        if not alive(pid):
            return
        time.sleep(0.1)
    try:
        os.killpg(pid, signal.SIGKILL)
    except OSError:
        pass

# ----------------------------------------------------------------------- http
class Http:
    def __init__(self) -> None:
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def req(self, url: str, data: dict | None = None, timeout: float = 30):
        body = json.dumps(data).encode() if data is not None else None
        r = urllib.request.Request(url, data=body, method="POST" if body else "GET")
        if body:
            r.add_header("content-type", "application/json")
        try:
            with self.opener.open(r, timeout=timeout) as resp:
                return resp.status, dict(resp.headers), resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers or {}), e.read().decode("utf-8", "replace")
        except (urllib.error.URLError, OSError, TimeoutError):
            return 0, {}, ""

def wait_http(url: str, seconds: int, want=(200,), timeout: float = 30) -> bool:
    h = Http()
    end = time.time() + seconds
    while time.time() < end:
        code, _, _ = h.req(url, timeout=timeout)
        if code in want:
            return True
        time.sleep(1)
    return False

# ----------------------------------------------------------------------- stop
def stop_instance(quiet: bool = False) -> None:
    state = {}
    if RUN_FILE.exists():
        try:
            state = json.loads(RUN_FILE.read_text())
        except ValueError:
            state = {}
    stopped = []
    for name in ("frontend", "api", "worker"):
        pid = int(state.get("pids", {}).get(name, 0) or 0)
        if pid and ours(pid, state.get("started", {}).get(name, "")):
            kill_tree(pid)
            stopped.append(name)
    pg_ctl = state.get("pg_ctl")
    if pg_ctl and Path(pg_ctl).exists() and (PGDATA / "postmaster.pid").exists():
        subprocess.run([pg_ctl, "-D", str(PGDATA), "-m", "fast", "-w", "stop"],
                       capture_output=True, text=True)
        stopped.append("database")
    RUN_FILE.unlink(missing_ok=True)
    if not quiet:
        print("JagaJalur berhenti." + (f" ({', '.join(stopped)})" if stopped else " Tidak ada yang berjalan."))

# ----------------------------------------------------------------------- repos
def git_ok() -> bool:
    g = shutil.which("git")
    if not g:
        return False
    return subprocess.run([g, "--version"], capture_output=True).returncode == 0

def looks_like(kind: str, d: Path) -> bool:
    if kind == "backend":
        return (d / "services" / "api" / "package.json").exists() and (d / "db").is_dir()
    return (d / "package.json").exists() and (d / "src" / "app").is_dir()

KEEP = {".env", ".env.local", "node_modules", ".venv", ".next", "dist", ".git"}

def download_zip(url: str, dest: Path) -> None:
    zurl = url[:-4] if url.endswith(".git") else url
    zurl = zurl.replace("https://github.com/", "https://codeload.github.com/") + f"/zip/refs/heads/{BRANCH}"
    with tempfile.TemporaryDirectory() as tmp:
        zpath = Path(tmp) / "repo.zip"
        with urllib.request.urlopen(zurl, timeout=120) as r, open(zpath, "wb") as f:
            shutil.copyfileobj(r, f)
        with zipfile.ZipFile(zpath) as z:
            z.extractall(tmp)
        top = next(p for p in Path(tmp).iterdir() if p.is_dir())
        dest.mkdir(parents=True, exist_ok=True)
        for src in top.rglob("*"):
            rel = src.relative_to(top)
            if rel.parts and rel.parts[0] in KEEP:
                continue
            target = dest / rel
            if src.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, target)

def revert_local_csp_fix() -> None:
    mw = FE / "src" / "middleware.ts"
    if (FE / ".git").exists() and mw.exists() and CSP_MARK in mw.read_text(encoding="utf-8"):
        subprocess.run(["git", "-C", str(FE), "checkout", "--", "src/middleware.ts"], capture_output=True)

def fetch_repo(kind: str, dest: Path) -> str:
    url = REPOS[kind]
    if dest.exists() and not looks_like(kind, dest):
        raise Stop(f"{dest} ada tetapi isinya bukan jagajalur-{kind}. Pindahkan atau hapus folder itu.")
    if git_ok():
        if not dest.exists():
            info(f"mengunduh {kind} (branch {BRANCH})")
            run(["git", "clone", "-q", "-b", BRANCH, url, dest], label=f"git clone {kind}")
        elif (dest / ".git").exists():
            info(f"memperbarui {kind} dari GitHub (branch {BRANCH})")
            if kind == "frontend":
                revert_local_csp_fix()
            cur = subprocess.run(["git", "-C", str(dest), "rev-parse", "--abbrev-ref", "HEAD"],
                                 capture_output=True, text=True).stdout.strip()
            if cur != BRANCH:
                run(["git", "-C", dest, "fetch", "-q", "origin", BRANCH], label="git fetch", check=False)
                r = run(["git", "-C", dest, "checkout", "-q", BRANCH], label="git checkout", check=False)
                if r.returncode != 0:
                    raise Stop(f"{dest} tidak bisa dipindah ke branch {BRANCH} (ada perubahan lokal?).")
            r = run(["git", "-C", dest, "pull", "-q", "--ff-only", "origin", BRANCH],
                    label=f"git pull {kind}", check=False)
            if r.returncode != 0:
                warn(f"{kind}: tidak bisa diperbarui (offline atau ada perubahan lokal); memakai yang ada")
        else:
            info(f"{kind} tanpa git: memperbarui dari zip GitHub")
            download_zip(url, dest)
        rev = subprocess.run(["git", "-C", str(dest), "log", "-1", "--format=%h %cd",
                              "--date=format:%d/%m %H:%M"], capture_output=True, text=True).stdout.strip()
        return f"{BRANCH} @ {rev}" if rev else BRANCH
    info(f"git tidak ada: mengunduh {kind} sebagai zip (branch {BRANCH})")
    try:
        download_zip(url, dest)
    except Exception as e:  # noqa: BLE001
        if not dest.exists():
            raise Stop(f"Gagal mengunduh {url}: {e}") from e
        warn(f"{kind}: gagal mengunduh ({e}); memakai yang ada")
    return f"{BRANCH} (zip)"

# ----------------------------------------------------------------------- postgres
def pg_bin_dir() -> Path:
    """macOS/Linux: the starter's own PostgreSQL. Windows: an installed PostgreSQL
    that has PostGIS (conda-forge has no PostGIS for Windows)."""
    if not IS_WIN:
        d = ENV / "bin"
        if not (d / "pg_ctl").exists():
            raise Stop("PostgreSQL tidak ada di .jagajalur/env. Hapus folder .jagajalur lalu jalankan lagi.")
        return d
    roots = [Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "PostgreSQL"]
    found = []
    for root in roots:
        if root.is_dir():
            for v in sorted(root.iterdir(), key=lambda p: int(re.sub(r'\D', '', p.name) or 0), reverse=True):
                b = v / "bin"
                if (b / "pg_ctl.exe").exists() and (v / "share" / "extension" / "postgis.control").exists():
                    found.append(b)
    if found:
        return found[0]
    raise Stop(
        "PostgreSQL dengan PostGIS belum terpasang di Windows ini.\n"
        "        START-JAGAJALUR.bat memasangnya otomatis; bila gagal, pasang manual:\n"
        "        1) winget install -e --id PostgreSQL.PostgreSQL.17\n"
        "        2) https://ftp.postgresql.org/pub/postgis/pg17/v3.6.2/win64/ (installer PostGIS)\n"
        "        lalu klik START-JAGAJALUR.bat lagi.")

def exe(d: Path, name: str) -> str:
    return str(d / (name + ".exe" if IS_WIN else name))

def ensure_cluster(pg: Path, port: int) -> dict:
    """The starter's own cluster in .jagajalur/pgdata: its own superuser and
    password, its own port, no system service touched."""
    su_file = JJ / "pg-superuser.txt"
    if not (PGDATA / "PG_VERSION").exists():
        info("membuat database cluster milik starter")
        pw = secrets.token_urlsafe(18)
        with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8") as f:
            f.write(pw)
            pwfile = f.name
        try:
            run([exe(pg, "initdb"), "-D", PGDATA, "-U", "postgres", "--auth=scram-sha-256",
                 f"--pwfile={pwfile}", "-E", "UTF8", "--no-locale"], label="initdb")
        finally:
            os.unlink(pwfile)
        su_file.write_text(pw, encoding="utf-8")
        try:
            os.chmod(su_file, 0o600)
        except OSError:
            pass
    pw = su_file.read_text(encoding="utf-8").strip()
    opts = f"-p {port} -c listen_addresses=127.0.0.1"
    if not IS_WIN:
        opts += " -c unix_socket_directories=''"
    if (PGDATA / "postmaster.pid").exists():
        run([exe(pg, "pg_ctl"), "-D", PGDATA, "-m", "fast", "-w", "stop"], label="pg_ctl stop (lama)", check=False)
    # Output to a file, not a pipe: on Windows the server inherits pipe handles and
    # a captured pg_ctl start would never return.
    log("--- pg_ctl start")
    with open(SETUP_LOG, "a", encoding="utf-8") as out:
        r = subprocess.run([exe(pg, "pg_ctl"), "-D", str(PGDATA), "-o", opts, "-l", str(LOGS / "postgres.log"),
                            "-w", "-t", "60", "start"], stdin=subprocess.DEVNULL, stdout=out,
                           stderr=subprocess.STDOUT, env=tool_env(pg_bin=pg))
    if r.returncode != 0:
        raise Stop("Database tidak mau menyala.", LOGS / "postgres.log")
    return {"password": pw}

def psql(pg: Path, port: int, su_pw: str, sql: str | None = None, db: str = "postgres",
         file: Path | None = None, url: str | None = None, label: str = "psql",
         check: bool = True, secret_sql: str | None = None) -> str:
    """secret_sql goes through stdin, so it never shows in the process list or the log."""
    cmd = [exe(pg, "psql"), "-X", "-q", "-v", "ON_ERROR_STOP=1", "-tA"]
    env = tool_env(pg_bin=pg)
    if url:  # as the app role; the password goes through the environment, not argv
        from urllib.parse import unquote, urlsplit
        u = urlsplit(url)
        cmd += ["-h", u.hostname or "127.0.0.1", "-p", str(u.port or port), "-U", unquote(u.username or ""),
                "-d", u.path.lstrip("/")]
        env["PGPASSWORD"] = unquote(u.password or "")
    else:
        cmd += ["-h", "127.0.0.1", "-p", str(port), "-U", "postgres", "-d", db]
        env["PGPASSWORD"] = su_pw
    if sql is not None:
        cmd += ["-c", sql]
    if file is not None:
        cmd += ["-f", file]
    return run(cmd, env=env, label=label, check=check, stdin=secret_sql).stdout.strip()

# ----------------------------------------------------------------------- env files
def read_env(path: Path) -> dict:
    out = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^([A-Z0-9_]+)=(.*)$", line)
            if m:
                out[m.group(1)] = m.group(2)
    return out

def write_env(path: Path, updates: dict, template: Path | None = None) -> None:
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else (
        template.read_text(encoding="utf-8").splitlines() if template and template.exists() else [])
    seen = set()
    for i, line in enumerate(lines):
        m = re.match(r"^([A-Z0-9_]+)=", line)
        if m and m.group(1) in updates:
            lines[i] = f"{m.group(1)}={updates[m.group(1)]}"
            seen.add(m.group(1))
    for k, v in updates.items():
        if k not in seen:
            lines.append(f"{k}={v}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass

def rand(n: int = 32) -> str:
    import base64
    return base64.b64encode(secrets.token_bytes(n)).decode()

def marker_ok(path: Path, value: str) -> bool:
    return path.exists() and path.read_text(encoding="utf-8").strip() == value

def file_hash(*paths: Path) -> str:
    h = hashlib.sha256()
    for p in paths:
        if p.exists():
            h.update(p.read_bytes())
    return h.hexdigest()

# ----------------------------------------------------------------------- frontend fix
def frontend_csp_fix() -> bool:
    """Safari applies `upgrade-insecure-requests` to 127.0.0.1 too (WebKit bug
    250776), so CSS and JS went to https and the page rendered unstyled. Until the
    frontend repo sends it only over https, adjust the local copy (reverted before
    every update, so `git pull` is never blocked)."""
    mw = FE / "src" / "middleware.ts"
    if not mw.exists():
        return False
    text = mw.read_text(encoding="utf-8")
    line = '    "upgrade-insecure-requests",'
    if line not in text or CSP_MARK in text:
        return False
    fixed = ('    ...(request.nextUrl.protocol === "https:" || request.headers.get("x-forwarded-proto") === "https"'
             f' ? ["upgrade-insecure-requests"] : []), // {CSP_MARK} (Safari)')
    mw.write_text(text.replace(line, fixed), encoding="utf-8")
    return True

# ----------------------------------------------------------------------- main
def main() -> int:
    args = sys.argv[1:]
    if args and args[0] == "stop":
        stop_instance()
        return 0
    reset = "--reset" in args or os.environ.get("JJ_RESET") == "1"
    JJ.mkdir(exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    SETUP_LOG.write_text("", encoding="utf-8")

    print("\n  ============================================")
    print("   JagaJalur - unduh, pasang, jalankan")
    print("  ============================================")

    # 1 -----------------------------------------------------------------
    step(1, "Menghentikan JagaJalur yang masih berjalan")
    stop_instance(quiet=True)
    ok("siap")

    # 2 -----------------------------------------------------------------
    step(2, "Mengunduh atau memperbarui repository")
    be_rev = fetch_repo("backend", BE)
    ok(f"backend  {BE}  ({be_rev})")
    fe_rev = fetch_repo("frontend", FE)
    ok(f"frontend {FE}  ({fe_rev})")

    # 3 -----------------------------------------------------------------
    step(3, "Memilih port")
    taken: set[int] = set()
    ports = {}
    for k in ("db", "api", "web"):
        ports[k] = free_port(PORT_START[k], taken)
        taken.add(ports[k])
        note = "" if ports[k] == PORT_START[k] else f"  ({PORT_START[k]} dipakai aplikasi lain)"
        ok(f"{ {'db': 'database', 'api': 'API', 'web': 'aplikasi'}[k]:9} 127.0.0.1:{ports[k]}{note}")

    # 4 -----------------------------------------------------------------
    step(4, "Database (PostgreSQL + PostGIS)")
    pg = pg_bin_dir()
    cl = ensure_cluster(pg, ports["db"])
    su = cl["password"]
    ver = psql(pg, ports["db"], su, "SELECT current_setting('server_version')", label="versi")
    ok(f"PostgreSQL {ver} menyala di 127.0.0.1:{ports['db']}")
    if psql(pg, ports["db"], su, "SELECT count(*) FROM pg_available_extensions WHERE name='postgis'") != "1":
        raise Stop("PostGIS tidak tersedia untuk PostgreSQL ini.")
    ok("PostGIS tersedia")

    be_env_path = BE / ".env"
    be_env = read_env(be_env_path)
    db_pw = be_env.get("DB_PASSWORD") or secrets.token_hex(12)
    db_url = f"postgresql://jagajalur:{db_pw}@127.0.0.1:{ports['db']}/jagajalur"
    updates = {"DB_PASSWORD": db_pw, "DATABASE_URL": db_url, "API_HOST": "127.0.0.1",
               "API_PORT": str(ports["api"])}
    for k in ("SESSION_SECRET", "PHONE_ENC_KEY", "PHONE_HMAC_KEY"):
        if not be_env.get(k):
            updates[k] = rand()
    if not be_env.get("WORKER_MODE"):
        updates["WORKER_MODE"] = "fixtures"
    if not be_env.get("APP_TIMEZONE"):
        updates["APP_TIMEZONE"] = "Asia/Jakarta"
    write_env(be_env_path, updates, BE / ".env.example")
    be_env = read_env(be_env_path)
    ok("backend/.env siap (kunci acak dibuat sekali, tidak pernah dicetak)")

    psql(pg, ports["db"], su, label="role", sql=(
        "DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='jagajalur') "
        "THEN CREATE ROLE jagajalur LOGIN; END IF; END $$;"))
    psql(pg, ports["db"], su, secret_sql=f"ALTER ROLE jagajalur WITH PASSWORD '{db_pw}';", label="role password")

    # 5 -----------------------------------------------------------------
    step(5, "Backend: paket Python, paket API, build API")
    vpy = venv_python(BE)
    if not vpy.exists():
        info("membuat Python venv")
        run([ENV / ("python.exe" if IS_WIN else "bin/python"), "-m", "venv", BE / ".venv"], label="venv")
    req = BE / "services" / "worker" / "requirements.txt"
    mark = BE / ".venv" / ".jj-req"
    if not marker_ok(mark, file_hash(req)):
        info("memasang paket Python worker")
        run([vpy, "-m", "pip", "install", "--disable-pip-version-check", "-q", "-r", req],
            env=tool_env(), label="pip install")
        mark.write_text(file_hash(req))
    ok("paket worker terpasang")
    api = BE / "services" / "api"
    mark = api / "node_modules" / ".jj-lock"
    if not marker_ok(mark, file_hash(api / "package-lock.json")):
        info("memasang paket API (npm ci)")
        run(npm("ci", "--no-audit", "--no-fund"), cwd=api, env=tool_env(), label="npm ci api")
        mark.write_text(file_hash(api / "package-lock.json"))
    info("build API")
    run(npm("run", "build"), cwd=api, env=tool_env(), label="npm run build api")
    if not (api / "dist" / "server.js").exists():
        raise Stop("Build API tidak menghasilkan dist/server.js.", SETUP_LOG)
    ok("API ter-build")

    # 6 -----------------------------------------------------------------
    step(6, "Data demo")
    files = sorted((BE / "db").glob("[0-9]*.sql"))
    seeds = sorted((BE / "db" / "seed").glob("*.sql"))
    fixtures = BE / "fixtures" / "magma"
    fp = file_hash(*files, *seeds, fixtures / "manifest.json", BE / "services" / "worker" / "ingest_fixtures.py",
                   BE / "services" / "worker" / "jagajalur_worker" / "ingest.py",
                   BE / "services" / "worker" / "jagajalur_worker" / "reco_parse.py")
    exists = psql(pg, ports["db"], su, "SELECT count(*) FROM pg_database WHERE datname='jagajalur'") == "1"
    current = ""
    gates = "0"
    if exists:
        current = psql(pg, ports["db"], su,
                       "SELECT coalesce(shobj_description(oid,'pg_database'),'') FROM pg_database WHERE datname='jagajalur'")
        gates = psql(pg, ports["db"], su, "SELECT CASE WHEN to_regclass('public.gate') IS NULL THEN 0 "
                     "ELSE (SELECT count(*) FROM gate) END", db="jagajalur", check=False) or "0"
    if reset or not exists or current != f"jagajalur-data:{fp}" or gates in ("", "0"):
        info("memuat skema, arsip MAGMA 10 Des 2026, dan data uji" + (" (reset)" if reset else ""))
        psql(pg, ports["db"], su, "DROP DATABASE IF EXISTS jagajalur WITH (FORCE)", label="drop db")
        psql(pg, ports["db"], su, "CREATE DATABASE jagajalur OWNER jagajalur", label="create db")
        tz = be_env.get("APP_TIMEZONE", "Asia/Jakarta").split()[0]
        psql(pg, ports["db"], su, f"ALTER DATABASE jagajalur SET timezone TO '{tz}'", label="timezone")
        psql(pg, ports["db"], su, "CREATE EXTENSION IF NOT EXISTS postgis", db="jagajalur", label="postgis")
        for f in files:
            psql(pg, ports["db"], su, file=f, url=db_url, label=f"skema {f.name}")
        run([vpy, "-I", BE / "services" / "worker" / "ingest_fixtures.py", fixtures, db_url],
            cwd=BE, env=tool_env(), label="arsip MAGMA")
        for f in seeds:
            psql(pg, ports["db"], su, file=f, url=db_url, label=f"seed {f.name}")
        psql(pg, ports["db"], su, f"COMMENT ON DATABASE jagajalur IS 'jagajalur-data:{fp}'", label="versi data")
        ok("data demo dimuat")
    else:
        ok("data demo sudah ada (keputusan dan rombongan dari demo sebelumnya dipertahankan)")
    counts = psql(pg, ports["db"], su, url=db_url, label="hitung", sql=(
        "SELECT (SELECT count(*) FROM volcano)||' gunung, '||(SELECT count(*) FROM gate)||' gerbang, '"
        "||(SELECT count(*) FROM trail)||' jalur'"))
    db_gates = int(psql(pg, ports["db"], su, "SELECT count(*) FROM gate", url=db_url, label="gerbang"))
    ok(f"isi database: {counts}")

    pw = ""
    if CREDS.exists():
        m = re.search(r"uji-gerbang@contoh\.test\s*:\s*(\S+)", CREDS.read_text(encoding="utf-8"))
        pw = m.group(1) if m else ""
    if not pw:
        alphabet = string.ascii_letters + string.digits
        pw = "".join(secrets.choice(alphabet) for _ in range(16))
    h = run([node_exe(), "scripts/hash-password.mjs"], cwd=api, env=tool_env(), stdin=pw,
            label="hash sandi demo", secret=True).stdout.strip().splitlines()
    if not h or not h[-1].startswith("$argon2"):
        raise Stop("Gagal membuat hash sandi demo.", SETUP_LOG)
    psql(pg, ports["db"], su, url=db_url, label="sandi demo",
         secret_sql=f"UPDATE org_user SET pw_hash = '{h[-1]}' WHERE email IN ('{DEMO_USER}','{OPS_USER}');")
    CREDS.parent.mkdir(parents=True, exist_ok=True)
    CREDS.write_text(f"JagaJalur demo accounts (UJI data, local only)\n{DEMO_USER} : {pw}\n{OPS_USER} : {pw}\n",
                     encoding="utf-8")
    try:
        os.chmod(CREDS, 0o600)
    except OSError:
        pass
    ok("akun demo siap")

    # 7 -----------------------------------------------------------------
    step(7, "Menjalankan worker, API dan aplikasi")
    mark = FE / "node_modules" / ".jj-lock"
    if not marker_ok(mark, file_hash(FE / "package-lock.json")):
        info("memasang paket frontend (npm ci, beberapa menit pada percobaan pertama)")
        r = run(npm("ci", "--no-audit", "--no-fund"), cwd=FE, env=tool_env(), label="npm ci frontend",
                check=False)
        if r.returncode != 0:
            if "ERESOLVE" in (r.stdout or "") + (r.stderr or ""):
                warn("konflik peer dependency; mengulang dengan --legacy-peer-deps")
                run(npm("ci", "--no-audit", "--no-fund", "--legacy-peer-deps"), cwd=FE, env=tool_env(),
                    label="npm ci frontend (legacy)")
            else:
                raise Stop("npm ci gagal di frontend.", SETUP_LOG)
        mark.write_text(file_hash(FE / "package-lock.json"))
    ok("paket frontend terpasang")
    backend_url = f"http://127.0.0.1:{ports['api']}"
    fe_env = read_env(FE / ".env.local")
    fe_up = {"BACKEND_URL": backend_url}
    if not fe_env.get("SESSION_SECRET"):
        fe_up["SESSION_SECRET"] = rand(48)
    for k in ("PHONE_ENC_KEY", "PHONE_HMAC_KEY"):
        if not fe_env.get(k):
            fe_up[k] = rand()
    write_env(FE / ".env.local", fe_up)
    if frontend_csp_fix():
        warn("frontend repo masih mengirim upgrade-insecure-requests; diperbaiki di salinan lokal "
             "supaya Safari memuat CSS dan JS (tidak di-commit)")

    base = {k: v for k, v in be_env.items()}
    fixtures_dir = be_env.get("FIXTURES_DIR") or "fixtures/magma"
    if not Path(fixtures_dir).is_absolute():
        fixtures_dir = str(BE / fixtures_dir)
    worker_env = tool_env({**base, "WORKER_MODE": be_env.get("WORKER_MODE", "fixtures").split()[0],
                           "FIXTURES_DIR": fixtures_dir, "PYTHONPATH": "."})
    pids = {}
    for f in ("worker.log", "api.log", "frontend.log"):
        (LOGS / f).write_text("", encoding="utf-8")
    pids["worker"] = start_detached([vpy, "-m", "jagajalur_worker.scheduler"], BE / "services" / "worker",
                                    worker_env, LOGS / "worker.log")
    pids["api"] = start_detached([node_exe(), "dist/server.js"], api,
                                 tool_env({**base, "API_HOST": "127.0.0.1", "API_PORT": ports["api"],
                                           "NODE_ENV": "production"}), LOGS / "api.log")
    pids["frontend"] = start_detached(npm("run", "dev", "--", "--port", str(ports["web"]), "--hostname",
                                          "127.0.0.1"), FE, tool_env({"BACKEND_URL": backend_url}),
                                      LOGS / "frontend.log")
    started = {k: started_at(v) for k, v in pids.items()}
    RUN_FILE.write_text(json.dumps({"ports": ports, "pids": pids, "started": started,
                                    "pg_ctl": exe(pg, "pg_ctl")}, indent=2))

    if not wait_http(f"{backend_url}/healthz", 60):
        raise Stop("API tidak menjawab dalam 60 detik.", LOGS / "api.log")
    ok(f"API menjawab di {backend_url}")
    web = f"http://127.0.0.1:{ports['web']}"
    info("menunggu aplikasi (npm run dev menyusun halaman, 1-3 menit pertama kali)")
    if not wait_http(f"{web}/masuk", 240, timeout=120):
        raise Stop("Aplikasi tidak menjawab dalam 4 menit.", LOGS / "frontend.log")
    ok(f"aplikasi menjawab di {web}")

    # 8 -----------------------------------------------------------------
    step(8, "Cek end to end")
    time.sleep(2)
    if not alive(pids["worker"]) or "Traceback" in (LOGS / "worker.log").read_text(errors="replace"):
        raise Stop("Worker berhenti atau mencatat galat.", LOGS / "worker.log")
    ok(f"worker berjalan ({be_env.get('WORKER_MODE', 'fixtures').split()[0]})")
    h = Http()
    code, _, body = h.req(f"{web}/api/auth/login", {"email": DEMO_USER, "password": pw}, timeout=120)
    if code != 200:
        raise Stop(f"Login lewat aplikasi gagal (HTTP {code}): aplikasi belum tersambung ke API. {body[:200]}",
                   LOGS / "frontend.log")
    ok("login lewat aplikasi diteruskan ke API")
    code, _, body = h.req(f"{web}/api/gates", timeout=120)
    try:
        listed = json.loads(body).get("gates") or []
    except ValueError:
        listed = []
    if code != 200 or len(listed) != db_gates:
        raise Stop(f"Aplikasi menampilkan {len(listed)} gerbang, database berisi {db_gates}: layar tidak "
                   "membaca database lokal.", LOGS / "frontend.log")
    ok(f"aplikasi membaca {db_gates} gerbang dari database lokal")
    code, headers, html = h.req(f"{web}/papan", timeout=120)
    if code != 200:
        raise Stop(f"Halaman papan tidak terbuka (HTTP {code}).", LOGS / "frontend.log")
    csp = next((v for k, v in headers.items() if k.lower() == "content-security-policy"), "")
    if "upgrade-insecure-requests" in csp:
        raise Stop("Aplikasi masih mengirim upgrade-insecure-requests: Safari tidak akan memuat CSS dan JS.")
    css = re.findall(r'href="(/_next/static/[^"]+\.css)"', html)
    for href in css[:3]:
        c, _, _ = h.req(web + href, timeout=60)
        if c != 200:
            raise Stop(f"Berkas CSS {href} tidak termuat (HTTP {c}).", LOGS / "frontend.log")
    ok(f"halaman papan terbuka; {len(css)} berkas CSS termuat; tanpa upgrade-insecure-requests (penyebab halaman polos di Safari)")
    h.req(f"{web}/api/auth/logout", {}, timeout=30)

    print(f"\n  {_c('1', 'JagaJalur berjalan')}\n")
    print(f"    Buka aplikasi    {_c('4', web)}")
    print(f"    API              {backend_url}/healthz")
    print(f"    Database         127.0.0.1:{ports['db']}\n")
    print(f"    Login gerbang    {DEMO_USER}")
    print(f"    Password         {pw}")
    print(f"    Login ops        {OPS_USER} (password sama)\n")
    print(f"    Frontend         {fe_rev}, dijalankan dengan npm run dev")
    print(f"    Backend          {be_rev}")
    print(f"    Log              {LOGS}")
    print("    Hentikan         klik STOP-JAGAJALUR (atau: jalankan START-JAGAJALUR dengan argumen stop)\n")
    print("    Data dari arsip MAGMA 10 Des 2026, jadi setiap status ditandai basi.")
    print("    Sumber: MAGMA Indonesia, PVMBG. JagaJalur bukan kanal peringatan resmi PVMBG.\n")
    if os.environ.get("JJ_NO_BROWSER") != "1":
        try:
            webbrowser.open(web)
        except Exception:  # noqa: BLE001
            pass
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stop as e:
        print(f"\n  {_c('31', 'STOP')}  {e}")
        if e.logfile and e.logfile.exists():
            print(f"\n  20 baris terakhir dari {e.logfile}:\n{tail(e.logfile)}")
        print(f"\n  Log lengkap: {LOGS}\n")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n  Dibatalkan.")
        sys.exit(130)

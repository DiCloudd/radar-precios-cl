"""Publica el sitio outdoor en su rama propia (y de ahí a GitHub Pages, gratis) y restaura la BD si hace falta.

Cada publicación es un único commit huérfano forzado: la rama nunca crece (el historial vive en la BD).
"""
from __future__ import annotations

import logging
import shutil
import subprocess
import tempfile
from pathlib import Path

import httpx

import config

log = logging.getLogger("publisher")


DEPLOY_KEY = config.DATA_DIR / "deploy_key"   # llave SSH solo-este-repo (la genera deploy/oracle/setup.sh)


def _git(*args: str, cwd: Path, env: dict | None = None) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=180, env=env)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:2])}: {(r.stderr or r.stdout).strip()[:300]}")
    return r.stdout


def _remote() -> tuple[str, dict | None] | None:
    """Token (GitHub Actions) o deploy key SSH (VM). Devuelve (url_remota, entorno_git)."""
    if not config.GH_REPO:
        return None
    if config.GH_TOKEN:
        return f"https://x-access-token:{config.GH_TOKEN}@github.com/{config.GH_REPO}.git", None
    if DEPLOY_KEY.exists():
        import os
        ssh = (f'ssh -i "{DEPLOY_KEY}" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new '
               f'-o UserKnownHostsFile="{config.DATA_DIR / "known_hosts"}"')
        return f"git@github.com:{config.GH_REPO}.git", {**os.environ, "GIT_SSH_COMMAND": ssh}
    return None


def _safe(exc: RuntimeError) -> RuntimeError:
    """Nunca filtrar el token en logs."""
    return RuntimeError(str(exc).replace(config.GH_TOKEN, "***") if config.GH_TOKEN else str(exc))


def publish(site_dir: Path = config.SITE_DIR) -> bool:
    """Publica el sitio en su rama propia (outdoor-site, un commit huérfano forzado). El radar de tecnología la copia
    a gh-pages/outdoor/ en cada una de sus publicaciones; con PAGES_MERGE=true se copia aquí mismo."""
    target = _remote()
    if target is None:
        log.info("Publicación omitida: falta GH_REPO y una credencial (GH_TOKEN o data/deploy_key)")
        return False
    remote, env = target
    branch = config.PAGES_BRANCH
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "site"
        shutil.copytree(site_dir, work)
        _git("init", "-q", "-b", branch, cwd=work)
        _git("config", "user.name", "price-monitor-bot", cwd=work)
        _git("config", "user.email", "price-monitor-bot@users.noreply.github.com", cwd=work)
        _git("add", "-A", cwd=work)
        _git("commit", "-q", "-m", f"dashboard outdoor ({config.RUNNER_NAME})", cwd=work)
        try:
            _git("push", "-q", "--force", remote, branch, cwd=work, env=env)
        except RuntimeError as exc:
            raise _safe(exc) from None
    log.info("Sitio outdoor publicado en la rama %s", branch)
    if config.PAGES_MERGE and branch != "gh-pages":
        merge_into_pages(site_dir, remote, env)
    return True


def merge_into_pages(site_dir: Path, remote: str, env: dict | None) -> None:
    """Copia el sitio a gh-pages/<PAGES_SUBDIR>/ sin tocar el resto (cuando el radar de tecnología está pausado)."""
    sub = config.PAGES_SUBDIR or "outdoor"
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "pages"
        for attempt in range(3):
            shutil.rmtree(work, ignore_errors=True)
            try:
                _git("clone", "-q", "--depth", "1", "-b", "gh-pages", remote, str(work), cwd=Path(tmp), env=env)
            except RuntimeError as exc:
                raise _safe(exc) from None
            shutil.rmtree(work / sub, ignore_errors=True)
            shutil.copytree(site_dir, work / sub)
            _git("config", "user.name", "price-monitor-bot", cwd=work)
            _git("config", "user.email", "price-monitor-bot@users.noreply.github.com", cwd=work)
            _git("add", "-A", sub, cwd=work)
            if not _git("status", "--porcelain", cwd=work).strip():
                return
            _git("commit", "-q", "-m", f"dashboard outdoor ({config.RUNNER_NAME})", cwd=work)
            try:
                _git("push", "-q", remote, "gh-pages", cwd=work, env=env)
                log.info("Sitio outdoor copiado a gh-pages/%s/", sub)
                return
            except RuntimeError as exc:      # alguien publicó entre medio: reintentar sobre lo nuevo
                log.warning("gh-pages cambió mientras publicaba (intento %d): %s", attempt + 1, _safe(exc))
        log.warning("No se pudo copiar el sitio outdoor a gh-pages tras 3 intentos")


def restore_db_if_missing() -> bool:
    """Si la BD local no existe (VM nueva, runner de Actions), la baja del último respaldo publicado."""
    if config.DB_PATH.exists() or not config.PUBLIC_SITE_URL:
        return False
    from backup import ENC_NAME, PLAIN_NAME, decode
    try:
        for name, enc in ((ENC_NAME, True), (PLAIN_NAME, False)):
            url = f"{config.PUBLIC_SITE_URL}/data/{name}"
            r = httpx.get(url, timeout=60, follow_redirects=True)
            if r.status_code == 200:
                config.DB_PATH.write_bytes(decode(r.content, enc))
                log.info("BD restaurada desde %s (%.1f MB)", url, config.DB_PATH.stat().st_size / 1e6)
                return True
        log.info("Sin respaldo previo en %s: se parte de cero", config.PUBLIC_SITE_URL)
        return False
    except (httpx.HTTPError, OSError, RuntimeError) as exc:
        log.warning("No se pudo restaurar la BD: %s", exc)
        return False

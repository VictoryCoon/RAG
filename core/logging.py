from __future__ import annotations  # 반드시 첫 줄 (다른 import보다 앞)

import os
import sys
import logging
import tarfile
import datetime as _dt
from datetime import date
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:                       # Python 3.8 이하 대비
    from backports.zoneinfo import ZoneInfo

from loguru import logger as _logger

# 설정 연동: 프로젝트 settings가 있으면 사용, 없으면 환경변수/기본값
try:
    from core.settings import settings
    _LOG_DIR = settings.LOG_DIR
    _LOG_LEVEL = settings.LOG_LEVEL
    _APP_NAME = settings.app_name
except Exception:
    _LOG_DIR = os.getenv("LOG_DIR", "./logs")
    _LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    _APP_NAME = os.getenv("APP_NAME", "rag-app")


class InterceptHandler(logging.Handler):
    """표준 logging 레코드를 loguru로 전달."""
    def emit(self, record: logging.LogRecord) -> None:
        try:
            level = _logger.level(record.levelname).name
        except ValueError:
            level = record.levelno
        frame, depth = logging.currentframe(), 2
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1
        _logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())


class LoguruManager:
    
    # Colered Form
    _DEFAULT_FORMAT = (
        "<fg 120>{time:YYYY-MM-DD HH:mm:ss.SSS}</fg 120> <fg 236>[{process}]</fg 236> |"
        "<level><bold>{level: <8}</bold></level> | "
        "<fg 45>{name}</fg 45> > <fg 33>{function}</fg 33> (<fg 238>line:{line}</fg 238>):"
        "{message}"
    )
    """
    _DEFAULT_FORMAT = (
        "{time:YYYY-MM-DD HH:mm:ss.SSS} [{process}] | "
        "<level>{level: <8}</level> | "
        "{name} {function} (line:{line}): "
        "{message}"
    )
    """
    def __init__(self, config: dict | None = None):
        cfg = config or {}                                  # LogConfig() → {}
        self._log_dir = Path(cfg.get("log_dir", "./logs"))
        self._log_file = cfg.get("log_file", f"{_APP_NAME}.log")
        self._archive_dir = Path(cfg.get("archive_dir", str(self._log_dir / "archive")))  # 키 통일
        self._log_level = cfg.get("log_level", "INFO").upper()
        self._rotation = cfg.get("rotation", "00:00")
        self._retention = cfg.get("retention", "60 days")   # = 누락 수정
        self._compression = cfg.get("compression", None)
        self._file_format = cfg.get("file_format", self._DEFAULT_FORMAT)
        self._timezone = cfg.get("timezone", "Asia/Seoul")
        self._console = cfg.get("console", True)
        self._tz = ZoneInfo(self._timezone)

        self._log_dir.mkdir(parents=True, exist_ok=True)
        self._archive_dir.mkdir(parents=True, exist_ok=True)

        self._handler_ids: list[int] = []
        self._current_date: date | None = None
        self._current_pid: int | None = None

        self._configure()
        self._auto_archive_if_first_day()

    def _activate_timezone(self) -> None:
        tz = self._tz
        _logger.configure(patcher=lambda record: record.update(time=record["time"].astimezone(tz)))

    def _install_handlers(self) -> None:
        # 표준 logging → loguru 흡수
        logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
        for name in ("uvicorn", "uvicorn.access", "uvicorn.error", "fastapi", "sqlalchemy.engine", "httpx"):
            lib_logger = logging.getLogger(name)
            lib_logger.handlers = [InterceptHandler()]
            lib_logger.propagate = False

        _logger.remove()
        self._handler_ids.clear()

        if self._console:
            # stderr: ERROR 이상
            self._handler_ids.append(_logger.add(
                sys.stderr, level="ERROR", format=self._file_format,
                colorize=True, enqueue=True,
            ))
            # stdout: ERROR 미만만 (stderr와 중복 방지)
            self._handler_ids.append(_logger.add(
                sys.stdout, level=self._log_level, format=self._file_format,
                colorize=True, enqueue=True,
                filter=lambda r: r["level"].no < _logger.level("ERROR").no,
            ))

        # 파일 sink — colorize=False (파일에 ANSI 코드 안 남게)
        self._handler_ids.append(_logger.add(
            str(self._log_dir / self._log_file),
            level=self._log_level, format=self._file_format,
            rotation=self._rotation, retention=self._retention,
            compression=self._compression, encoding="utf-8",
            colorize=True, enqueue=True,
        ))

    def _configure(self) -> None:
        self._activate_timezone()
        self._install_handlers()
        self._current_date = date.today()
        self._current_pid = os.getpid()

    def _ensure_setup(self) -> None:
        today = date.today()
        pid = os.getpid()
        if self._current_date != today or self._current_pid != pid:   # iisself → if self
            print(f"[Loguru] re-init (date {self._current_date}->{today}, pid {self._current_pid}->{pid})",
                  file=sys.stderr, flush=True)
            self._install_handlers()
            self._current_date = today
            self._current_pid = pid

    def _archive_name(self, year: int, month: int) -> str:
        return f"{self._log_file}.{year}-{month:02d}.tar.gz"

    def _auto_archive_if_first_day(self) -> None:
        now = _dt.datetime.now(tz=self._tz)
        if now.day != 1:
            return
        first_of_this_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        last_month_end = first_of_this_month - _dt.timedelta(seconds=1)
        year, month = last_month_end.year, last_month_end.month       # .mont → .month
        if (self._archive_dir / self._archive_name(year, month)).exists():
            _logger.info(f"이미 압축됨: {self._archive_name(year, month)}")
            return
        self.archive_month(year, month)

    def archive_month(self, year: int, month: int) -> Path | None:
        month_start = _dt.datetime(year, month, 1, tzinfo=self._tz)
        month_end = (_dt.datetime(year + 1, 1, 1, tzinfo=self._tz) if month == 12
                     else _dt.datetime(year, month + 1, 1, tzinfo=self._tz))

        active_log = (self._log_dir / self._log_file).resolve()
        target_suffixes = (".log", ".log.gz", ".log.zip", ".log.bz2", ".log.xz")
        targets: list[Path] = []
        for f in self._log_dir.iterdir():
            if f.is_dir() or f.resolve() == active_log:
                continue
            if not any(f.name.endswith(s) for s in target_suffixes):
                continue
            mtime = _dt.datetime.fromtimestamp(f.stat().st_mtime, tz=self._tz)
            if month_start <= mtime < month_end:
                targets.append(f)

        if not targets:
            _logger.info(f"아카이브 대상 없음: {year}-{month:02d}")
            return None

        archive_path = self._archive_dir / self._archive_name(year, month)   # 생성/확인 이름 통일
        with tarfile.open(archive_path, "w:gz") as tar:
            for f in sorted(targets):
                tar.add(f, arcname=f.name)
                _logger.debug(f"아카이브 추가: {f.name}")
        for f in targets:
            f.unlink()

        _logger.info(f"아카이브 완료({len(targets)}개): {archive_path.name} ({year}-{month:02d})")
        return archive_path

    @property
    def level(self) -> str:
        return self._log_level

    @property
    def log_dir(self) -> Path:
        return self._log_dir

    @property
    def archive_dir(self) -> Path:
        return self._archive_dir

    def info(self, msg, *a, **kw):
        self._ensure_setup(); _logger.opt(depth=1).info(msg, *a, **kw)

    def debug(self, msg, *a, **kw):
        self._ensure_setup(); _logger.opt(depth=1).debug(msg, *a, **kw)

    def warning(self, msg, *a, **kw):
        self._ensure_setup(); _logger.opt(depth=1).warning(msg, *a, **kw)

    def trace(self, msg, *a, **kw):
        self._ensure_setup(); _logger.opt(depth=1).trace(msg, *a, **kw)

    def error(self, msg, *a, **kw):
        self._ensure_setup(); _logger.opt(depth=1).error(msg, *a, **kw)

    def critical(self, msg, *a, **kw):
        self._ensure_setup(); _logger.opt(depth=1).critical(msg, *a, **kw)

    def exception(self, msg, *a, **kw):
        self._ensure_setup(); _logger.opt(depth=1).exception(msg, *a, **kw)


config = {
    "log_dir": _LOG_DIR,
    "archive_dir": f"{_LOG_DIR}/archive",
    "log_level": _LOG_LEVEL,
    "log_file": f"{_APP_NAME}.log",
    "rotation": "00:00",
    "retention": "60 days",
    "compression": None,
    "timezone": "Asia/Seoul",
    "console": True,
}

log = LoguruManager(config)
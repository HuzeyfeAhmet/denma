# KRITIK GUVENLIK KURALI: PII alanlari (musteri adi, telefon, adres) loglara asla ham
# olarak yazilmayacak. Su an loglanan hicbir veri PII icermiyor (henuz musteri/abone modeli
# yok). Bu alanlari iceren loglar icin bir maskeleme/redaction fonksiyonu Faz 10 (CRM)
# civarinda eklenecektir — bkz. docs/security-and-compliance.md (AÇIK KARAR / ileri iş notu).
import logging
import sys

import structlog

from src.core.config import get_settings


def configure_logging() -> None:
    settings = get_settings()
    is_dev = settings.app_env == "development"
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.add_logger_name,
    ]

    renderer = structlog.dev.ConsoleRenderer() if is_dev else structlog.processors.JSONRenderer()

    structlog.configure(
        processors=shared_processors + [structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers = [handler]
    root_logger.setLevel(log_level)

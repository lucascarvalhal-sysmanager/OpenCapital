from collections.abc import Callable

import structlog
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random_exponential,
)

logger = structlog.get_logger()


class EmailDeliveryError(Exception):
    """Erro transitório/operacional de entrega de email."""


EmailSender = Callable[[str, str, str], None]
_email_sender: EmailSender | None = None


def set_email_sender(sender: EmailSender | None) -> None:
    global _email_sender
    _email_sender = sender


CREDENTIALS_EMAIL_TEMPLATE = """\
Olá {full_name},

Sua conta na plataforma AI Finance App foi criada com sucesso!

Suas credenciais de acesso:
  Email: {email}
  Senha temporária: {password}

IMPORTANTE: Troque sua senha no primeiro login por questões de segurança.

Instruções de primeiro acesso:
  1. Acesse a plataforma com as credenciais acima
  2. Vá em "Meu Perfil" > "Alterar Senha"
  3. Defina uma senha forte e pessoal

Em caso de dúvidas, entre em contato com o suporte.

Atenciosamente,
Equipe AI Finance App
"""


def _default_sender(to_email: str, full_name: str, temporary_password: str) -> None:
    logger.info(
        "email_credentials_queued",
        to_email=to_email,
    )


@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_random_exponential(multiplier=0.1, max=2),
    retry=retry_if_exception_type(EmailDeliveryError),
)
def send_credentials_email(to_email: str, full_name: str, temporary_password: str) -> None:
    sender = _email_sender or _default_sender
    sender(to_email, full_name, temporary_password)

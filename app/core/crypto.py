"""敏感信息对称加密。

主密钥取自 SECRET_KEY 经 SHA-256 派生。生产环境应改为 KMS 托管密钥，
见 docs/架构方案.md 第 12 节「密钥加密」。
"""

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


def _master_key() -> bytes:
    digest = hashlib.sha256(settings.secret_key.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def _cipher() -> Fernet:
    return Fernet(_master_key())


def encrypt(plaintext: str) -> str:
    return _cipher().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt(ciphertext: str) -> str:
    try:
        return _cipher().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("密文无法解密，可能主密钥已变更") from exc


def mask(plaintext: str, keep: int = 4) -> str:
    """生成脱敏展示串：保留末尾 keep 位。"""
    if len(plaintext) <= keep:
        return "*" * len(plaintext)
    return "*" * (len(plaintext) - keep) + plaintext[-keep:]

"""Registration / login with salted PBKDF2 password hashing (standard library only)."""
import hashlib
import hmac
import os
import re
import sqlite3

import database as db

EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
ITERATIONS = 120_000


def hash_password(password: str, salt: str | None = None):
    salt = salt or os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS)
    return digest.hex(), salt


def verify_password(password: str, password_hash: str, salt: str) -> bool:
    candidate, _ = hash_password(password, salt)
    return hmac.compare_digest(candidate, password_hash)


def register(name, email, password, education="", skills="",
             experience_level="Fresher", target_role="Python Developer"):
    """Returns (user_dict | None, error_message | None)."""
    name, email = (name or "").strip(), (email or "").strip().lower()
    if len(name) < 2:
        return None, "Please enter your full name."
    if not EMAIL_RE.match(email):
        return None, "Please enter a valid email address."
    if len(password or "") < 6:
        return None, "Password must be at least 6 characters."
    pw_hash, salt = hash_password(password)
    try:
        uid = db.create_user(name, email, pw_hash, salt, education.strip(), skills.strip(),
                             experience_level, target_role)
    except sqlite3.IntegrityError:
        return None, "An account with this email already exists."
    return db.get_user(uid), None


def login(email, password):
    """Returns (user_dict | None, error_message | None)."""
    user = db.get_user_by_email((email or "").strip())
    if not user or not verify_password(password or "", user["password_hash"], user["salt"]):
        return None, "Invalid email or password."
    return user, None

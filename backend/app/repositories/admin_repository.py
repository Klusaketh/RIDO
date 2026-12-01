from .base import one, execute


def get_by_email(c, email: str):
    return one(c, "SELECT * FROM admins WHERE lower(email)=lower(:e)", e=email)


def upsert(c, email: str, password_hash: str):
    execute(c, """INSERT INTO admins(email,password_hash) VALUES(:e,:p)
                  ON CONFLICT (email) DO UPDATE SET password_hash=EXCLUDED.password_hash""",
            e=email, p=password_hash)

import uuid

def generate_numeric_uid(length: int = 8) -> str:
    return str(uuid.uuid4().int)[:length]

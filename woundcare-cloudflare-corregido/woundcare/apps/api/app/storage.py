import os, pathlib
CONN = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
LOCAL = pathlib.Path(os.getenv("LOCAL_STORAGE", "./local-photos"))
R2_ENDPOINT = os.getenv("R2_ENDPOINT")
R2_ACCESS_KEY_ID = os.getenv("R2_ACCESS_KEY_ID")
R2_SECRET_ACCESS_KEY = os.getenv("R2_SECRET_ACCESS_KEY")
R2_BUCKET = os.getenv("R2_BUCKET")
_ready = False
_s3 = None

def _r2():
    global _s3
    if not all((R2_ENDPOINT, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET)):
        raise RuntimeError("R2 requiere R2_ENDPOINT, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY y R2_BUCKET")
    if _s3 is None:
        import boto3
        _s3 = boto3.client("s3", endpoint_url=R2_ENDPOINT, aws_access_key_id=R2_ACCESS_KEY_ID,
                           aws_secret_access_key=R2_SECRET_ACCESS_KEY, region_name="auto")
    return _s3

def _container():
    global _ready
    from azure.storage.blob import BlobServiceClient
    c = BlobServiceClient.from_connection_string(CONN).get_container_client("photos")
    if not _ready:
        try: c.create_container()
        except Exception: pass
        _ready = True
    return c

def put(path: str, data: bytes, content_type: str):
    if R2_ENDPOINT:
        _r2().put_object(Bucket=R2_BUCKET, Key=path, Body=data, ContentType=content_type)
    elif CONN:
        from azure.storage.blob import ContentSettings
        _container().upload_blob(path, data, overwrite=True, content_settings=ContentSettings(content_type=content_type))
    else:
        f = LOCAL / path; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(data)

def get(path: str) -> bytes:
    if R2_ENDPOINT:
        return _r2().get_object(Bucket=R2_BUCKET, Key=path)["Body"].read()
    return _container().download_blob(path).readall() if CONN else (LOCAL / path).read_bytes()

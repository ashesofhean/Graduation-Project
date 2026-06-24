"""MinIO 文件存储操作"""

from minio import Minio
from minio.error import S3Error
from app.config import get_settings

settings = get_settings()


def get_minio_client() -> Minio:
    return Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_ACCESS_KEY,
        secret_key=settings.MINIO_SECRET_KEY,
        secure=settings.MINIO_SECURE,
    )


class FileRepository:
    def __init__(self):
        self.client = get_minio_client()
        self.bucket = settings.MINIO_BUCKET

    def ensure_bucket(self):
        """确保桶存在"""
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)

    def upload(self, object_name: str, file_path: str, content_type: str = "application/octet-stream") -> str:
        """上传文件到MinIO，返回对象名"""
        self.ensure_bucket()
        self.client.fput_object(self.bucket, object_name, file_path, content_type=content_type)
        return object_name

    def upload_bytes(self, object_name: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        """上传字节内容"""
        from io import BytesIO
        self.ensure_bucket()
        self.client.put_object(self.bucket, object_name, BytesIO(data), len(data), content_type=content_type)
        return object_name

    def download(self, object_name: str, file_path: str) -> str:
        """下载文件到本地路径"""
        self.client.fget_object(self.bucket, object_name, file_path)
        return file_path

    def delete(self, object_name: str) -> None:
        """删除文件"""
        try:
            self.client.remove_object(self.bucket, object_name)
        except S3Error:
            pass

    def get_presigned_url(self, object_name: str, expires: int = 3600) -> str:
        """获取预签名URL（临时下载链接）"""
        return self.client.presigned_get_object(self.bucket, object_name, expires=expires)

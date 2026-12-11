"""
Django file storage backed by Supabase Storage (used on Vercel, where the
local disk is read-only). Talks to the Supabase Storage REST API with the
standard library only, so no extra dependency is needed.

Settings (from environment variables):
    SUPABASE_URL            https://<project-ref>.supabase.co
    SUPABASE_SERVICE_KEY    service_role key (server-side secret, never in code)
    SUPABASE_BUCKET         public bucket name, default "media"
"""
import json
import mimetypes
import urllib.error
import urllib.request
from urllib.parse import quote

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible


class SupabaseStorageError(Exception):
    pass


@deconstructible
class SupabaseStorage(Storage):
    timeout = 30

    def __init__(self, url=None, key=None, bucket=None):
        self.base_url = (url or settings.SUPABASE_URL).rstrip("/")
        self.key = key or settings.SUPABASE_SERVICE_KEY
        self.bucket = bucket or settings.SUPABASE_BUCKET

    # -- HTTP helpers --------------------------------------------------------
    def _request(self, method, path, data=None, headers=None):
        req = urllib.request.Request(
            f"{self.base_url}/storage/v1/{path}", data=data, method=method
        )
        req.add_header("apikey", self.key)
        if self.key.startswith("eyJ"):
            # Legacy service_role JWT also goes in the Authorization header.
            # New "sb_secret_..." keys are sent in the apikey header only.
            req.add_header("Authorization", f"Bearer {self.key}")
        for k, v in (headers or {}).items():
            req.add_header(k, v)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read()

    @staticmethod
    def _clean(name):
        return name.replace("\\", "/").lstrip("/")

    def _object_path(self, name):
        return f"object/{self.bucket}/{quote(self._clean(name))}"

    # -- Bucket setup (called by seed_data) ----------------------------------
    def ensure_bucket(self):
        body = json.dumps({"id": self.bucket, "name": self.bucket, "public": True})
        status, content = self._request(
            "POST", "bucket", body.encode(), {"Content-Type": "application/json"}
        )
        if status >= 400 and b"already exists" not in content.lower() and status != 409:
            raise SupabaseStorageError(f"Could not create bucket ({status}): {content[:200]!r}")

    # -- Storage API ---------------------------------------------------------
    def _save(self, name, content):
        name = self._clean(name)
        content.seek(0)
        data = content.read()
        ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        status, body = self._request(
            "POST",
            self._object_path(name),
            data,
            {"Content-Type": ctype, "x-upsert": "true", "Cache-Control": "max-age=31536000"},
        )
        if status >= 400:
            raise SupabaseStorageError(f"Upload failed ({status}): {body[:200]!r}")
        return name

    def _open(self, name, mode="rb"):
        status, body = self._request("GET", self._object_path(name))
        if status >= 400:
            raise FileNotFoundError(name)
        return ContentFile(body, name=name)

    def delete(self, name):
        if name:
            self._request("DELETE", self._object_path(name))

    def exists(self, name):
        status, _ = self._request("HEAD", f"object/public/{self.bucket}/{quote(self._clean(name))}")
        return status == 200

    def url(self, name):
        return f"{self.base_url}/storage/v1/object/public/{self.bucket}/{quote(self._clean(name))}"

    def size(self, name):
        return len(self._open(name).read())

"""In-memory registry of immutable packs, with version pinning."""

from __future__ import annotations

import threading
from collections.abc import Iterable

from wuxia.domain.culture.errors import PackConflictError, PackIntegrityError, PackNotFoundError
from wuxia.domain.culture.manifest import PackManifest
from wuxia.domain.culture.version import PackPin, PackVersion


class PackRegistry:
    """Holds (key, version) -> manifest. Entries are never replaced or removed."""

    def __init__(self, manifests: Iterable[PackManifest] = ()) -> None:
        self._lock = threading.Lock()
        self._packs: dict[str, dict[PackVersion, PackManifest]] = {}
        for manifest in manifests:
            self.register(manifest)

    def register(self, manifest: PackManifest) -> bool:
        """Return True when newly added, False when the identical manifest was already present."""
        with self._lock:
            versions = self._packs.setdefault(manifest.key, {})
            existing = versions.get(manifest.version)
            if existing is None:
                versions[manifest.version] = manifest
                return True
            if existing.content_hash == manifest.content_hash:
                return False
            raise PackConflictError(
                f"{manifest.key}@{manifest.version} is already registered with different content; "
                "publish a new version instead"
            )

    def get(self, key: str, version: PackVersion | str) -> PackManifest:
        parsed = PackVersion.parse(version) if isinstance(version, str) else version
        with self._lock:
            manifest = self._packs.get(key, {}).get(parsed)
        if manifest is None:
            raise PackNotFoundError(f"No culture pack registered for {key}@{parsed}")
        return manifest

    def latest(self, key: str) -> PackManifest:
        with self._lock:
            versions = self._packs.get(key)
            if not versions:
                raise PackNotFoundError(f"No culture pack registered with key {key!r}")
            return versions[max(versions)]

    def versions(self, key: str) -> tuple[PackVersion, ...]:
        with self._lock:
            return tuple(sorted(self._packs.get(key, {})))

    def keys(self) -> tuple[str, ...]:
        with self._lock:
            return tuple(sorted(self._packs))

    def pin(self, key: str, version: PackVersion | str | None = None) -> PackPin:
        manifest = self.latest(key) if version is None else self.get(key, version)
        return PackPin(
            key=manifest.key, version=manifest.version, content_hash=manifest.content_hash
        )

    def resolve(self, pin: PackPin) -> PackManifest:
        """Return exactly the pinned version; newer registrations never change the result."""
        manifest = self.get(pin.key, pin.version)
        if manifest.content_hash != pin.content_hash:
            raise PackIntegrityError(
                f"{pin.key}@{pin.version} content differs from the pinned hash; "
                "refusing to render history from altered data"
            )
        return manifest

    def __contains__(self, key: object) -> bool:
        with self._lock:
            return key in self._packs

    def __len__(self) -> int:
        with self._lock:
            return sum(len(versions) for versions in self._packs.values())

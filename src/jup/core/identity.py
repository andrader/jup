from pathlib import Path
from typing import Optional, Tuple
import urllib.parse
from .constants import GITHUB_SOURCE_TYPE, LOCAL_SOURCE_TYPE

class OriginIdentity:
    def __init__(
        self,
        source_type: str,
        identifier: str,  # owner/repo or absolute path
        subpath: Optional[str] = None,
        version: Optional[str] = None,
    ):
        self.source_type = source_type
        self.identifier = identifier.lower() if source_type == GITHUB_SOURCE_TYPE else identifier
        self.subpath = subpath
        self.version = version

    @property
    def key(self) -> str:
        k = self.identifier
        if self.subpath:
            k += f"/{self.subpath}"
        if self.version:
            k += f"@{self.version}"
        return k

    @property
    def storage_key(self) -> str:
        """The key that defines the storage location."""
        k = self.identifier
        if self.version:
            k += f"@{self.version}"
        return k

    def __eq__(self, other):
        if not isinstance(other, OriginIdentity):
            return False
        return (
            self.source_type == other.source_type
            and self.identifier == other.identifier
            and self.subpath == other.subpath
            and self.version == other.version
        )

    def is_related(self, other: "OriginIdentity") -> bool:
        """Checks if two identities share the same base repository/directory and version."""
        return (
            self.source_type == other.source_type
            and self.identifier == other.identifier
            and self.version == other.version
        )

class OriginIdentityService:
    @staticmethod
    def canonicalize(repo_arg: str) -> OriginIdentity:
        # This logic should be similar to parse_repo_arg in add.py but returned as OriginIdentity
        # To avoid duplication, we might want to move parse_repo_arg here or use it.
        
        # For now, let's implement a robust version here.
        if not repo_arg:
            raise ValueError("Empty repo argument")

        # 1. Detect local paths
        if repo_arg.startswith(("/", "./", "../", "~/")):
            path = Path(repo_arg).expanduser().resolve()
            return OriginIdentity(LOCAL_SOURCE_TYPE, str(path))

        # 2. Handle GitHub URLs and shorthands
        # Extract version suffix
        version = None
        work_arg = repo_arg
        if "@" in work_arg and not work_arg.startswith("@"):
            is_url = "://" in work_arg
            # Handle git@github.com:owner/repo.git format
            if not is_url and ":" in work_arg and work_arg.startswith("git@"):
                is_url = True
            
            if not is_url or "/tree/" in work_arg:
                parts = work_arg.rsplit("@", 1)
                if "/" not in parts[1]:
                    work_arg = parts[0]
                    version = parts[1]

        if work_arg.startswith(("http://", "https://", "ssh://")) or (work_arg.startswith("git@") and ":" in work_arg):
            if work_arg.startswith("git@"):
                # Handle git@github.com:owner/repo format
                host_path = work_arg.split("@", 1)[1]
                netloc, path = host_path.split(":", 1)
                parsed = urllib.parse.ParseResult(scheme="https", netloc=netloc, path=path, params="", query="", fragment="")
            else:
                parsed = urllib.parse.urlparse(work_arg)
            
            netloc = parsed.netloc
            if "@" in netloc:
                netloc = netloc.split("@")[-1]
            if ":" in netloc:
                netloc = netloc.split(":")[0]

            if netloc == "github.com":
                path_parts = [p for p in parsed.path.split("/") if p and p != ".."]
                if len(path_parts) >= 2:
                    owner = path_parts[0]
                    repo = path_parts[1]
                    if repo.endswith(".git"):
                        repo = repo[:-4]
                    subpath = None
                    if len(path_parts) > 4 and path_parts[2] == "tree":
                        subpath = "/".join(path_parts[4:])
                        if not version:
                            version = path_parts[3]
                    return OriginIdentity(GITHUB_SOURCE_TYPE, f"{owner}/{repo}", subpath, version)
        
        # Shorthand owner/repo/path
        parts = [p for p in work_arg.split("/") if p and p != ".."]
        if len(parts) >= 2:
            # Check if it exists locally FIRST
            local_path = Path(repo_arg).expanduser()
            if local_path.exists():
                return OriginIdentity(LOCAL_SOURCE_TYPE, str(local_path.resolve()))
            
            owner = parts[0]
            repo = parts[1]
            subpath = "/".join(parts[2:]) if len(parts) > 2 else None
            return OriginIdentity(GITHUB_SOURCE_TYPE, f"{owner}/{repo}", subpath, version)

        # Fallback to local if it exists, else error or assume github owner/repo (if possible)
        local_path = Path(repo_arg).expanduser()
        if local_path.exists():
            return OriginIdentity(LOCAL_SOURCE_TYPE, str(local_path.resolve()))
        
        raise ValueError(f"Invalid origin identity: {repo_arg}")

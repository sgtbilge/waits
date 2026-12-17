"""WAITS Filesystem, [PRJ,PRG] PPNs, Mail Spool, and Prancing Pony Ledger.

Models Stanford AI Lab's PDP-10 WAITS disk structure:
- 6-character filename + 3-character extension + [PRJ,PRG] Project-Programmer Number
- 3-digit octal protection codes (e.g., 055 owner-full / world-read)
- Persistent JSON disk image (~/.waits/waits_disk.json by default)
- Mail spool and Prancing Pony (PONY) automated vending account ledger
- Clean snapshot export/import hooks for future bare-metal PDP-10 integration
"""

from __future__ import annotations

import datetime
import fnmatch
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


PPN_RE = re.compile(r"^\[\s*([A-Za-z0-9$*]{1,3})\s*,\s*([A-Za-z0-9$*]{1,3})\s*\]$")
FILE_SPEC_RE = re.compile(
    r"^(?:([A-Za-z0-9$*?]{1,6})(?:\.([A-Za-z0-9$*?]{0,3}))?)?"
    r"(?:\[\s*([A-Za-z0-9$*?]{1,3})\s*,\s*([A-Za-z0-9$*?]{1,3})\s*\])?$"
)


def _now_iso() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


@dataclass(frozen=True)
class PPN:
    """Stanford WAITS Project-Programmer Number [PRJ,PRG]."""

    prj: str
    prg: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "prj", self.prj.strip().upper()[:3] or "1")
        object.__setattr__(self, "prg", self.prg.strip().upper()[:3] or "STU")

    def __str__(self) -> str:
        return f"[{self.prj},{self.prg}]"

    @classmethod
    def parse(cls, text: str, default: Optional["PPN"] = None) -> "PPN":
        raw = text.strip().upper()
        if not raw:
            if default is not None:
                return default
            raise ValueError("Empty PPN")
        m = PPN_RE.match(raw)
        if m:
            return cls(m.group(1), m.group(2))
        if "," in raw and "[" not in raw and "]" not in raw:
            parts = [p.strip() for p in raw.split(",", 1)]
            if parts[0] and parts[1]:
                return cls(parts[0], parts[1])
        # Single programmer name shorthand e.g. "JMC" -> [1,JMC]
        if re.fullmatch(r"[A-Z0-9$*]{1,3}", raw):
            prj = default.prj if default is not None else "1"
            return cls(prj, raw)
        raise ValueError(f"Invalid PPN syntax: {text!r}")


def parse_file_spec(
    spec: str,
    default_ppn: PPN,
    default_ext: str = "",
) -> Tuple[str, str, PPN]:
    """Parse NAME.EXT[PRJ,PRG] into (NAME, EXT, PPN)."""
    raw = spec.strip().upper()
    if not raw:
        raise ValueError("Empty file specification")
    m = FILE_SPEC_RE.match(raw)
    if not m:
        raise ValueError(f"Invalid WAITS file spec: {spec!r}")
    name = (m.group(1) or "*").upper()[:6]
    ext_part = m.group(2)
    if ext_part is None:
        ext = default_ext.upper()[:3]
    else:
        ext = ext_part.upper()[:3]
    if m.group(3) and m.group(4):
        ppn = PPN(m.group(3), m.group(4))
    else:
        ppn = default_ppn
    return name, ext, ppn


def format_filename(name: str, ext: str, ppn: Optional[PPN] = None) -> str:
    base = f"{name.upper()}.{ext.upper()}" if ext else name.upper()
    return f"{base}{ppn}" if ppn is not None else base


@dataclass
class WAITSFile:
    name: str
    ext: str
    ppn: str
    content: str
    protection: str = "055"
    created: str = field(default_factory=_now_iso)
    modified: str = field(default_factory=_now_iso)
    e_formatted: bool = False

    @property
    def full_name(self) -> str:
        return f"{self.name}.{self.ext}" if self.ext else self.name

    @property
    def word_count(self) -> int:
        # 5 ASCII chars per PDP-10 36-bit word
        return max(1, (len(self.content) + 4) // 5)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WAITSFile":
        return cls(**data)


@dataclass
class UserAccount:
    ppn: str
    full_name: str
    office: str
    project_note: str
    password: str = ""
    pony_tab: float = 0.0
    last_login: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserAccount":
        return cls(**data)


@dataclass
class MailMessage:
    sender_ppn: str
    recipient_prg: str
    subject: str
    body: str
    timestamp: str = field(default_factory=_now_iso)
    read: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MailMessage":
        return cls(**data)


class WAITSFileSystem:
    """Persistent WAITS PDP-10 disk filesystem, user directory, mail & PONY ledger."""

    def __init__(self, data_dir: Optional[str | Path] = None) -> None:
        self.data_dir = (
            Path(data_dir).expanduser()
            if data_dir
            else (Path.home() / ".waits")
        )
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.audio_dir = self.data_dir / "audio"
        self.audio_dir.mkdir(parents=True, exist_ok=True)
        self.disk_path = self.data_dir / "waits_disk.json"

        self.accounts: Dict[str, UserAccount] = {}
        self.files: Dict[str, Dict[str, WAITSFile]] = {}
        self.mail: Dict[str, List[MailMessage]] = {}
        self.disk_ops: int = 0

        if self.disk_path.exists():
            self.load()

    def _file_key(self, name: str, ext: str) -> str:
        n = name.strip().upper()[:6]
        e = ext.strip().upper()[:3]
        return f"{n}.{e}" if e else n

    def load(self) -> None:
        raw = json.loads(self.disk_path.read_text(encoding="utf-8"))
        self.import_snapshot(raw)

    def save(self) -> None:
        self.disk_path.write_text(
            json.dumps(self.export_snapshot(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def export_snapshot(self) -> Dict[str, Any]:
        """Serialize full WAITS disk state (also usable by future bare-metal backends)."""
        return {
            "version": 1,
            "accounts": {k: v.to_dict() for k, v in self.accounts.items()},
            "files": {
                ppn_str: {fk: fv.to_dict() for fk, fv in fdict.items()}
                for ppn_str, fdict in self.files.items()
            },
            "mail": {
                prg: [m.to_dict() for m in msgs]
                for prg, msgs in self.mail.items()
            },
        }

    def import_snapshot(self, data: Dict[str, Any]) -> None:
        self.accounts = {
            k: UserAccount.from_dict(v) for k, v in data.get("accounts", {}).items()
        }
        self.files = {
            ppn_str: {
                fk: WAITSFile.from_dict(fv) for fk, fv in fdict.items()
            }
            for ppn_str, fdict in data.get("files", {}).items()
        }
        self.mail = {
            prg: [MailMessage.from_dict(m) for m in msgs]
            for prg, msgs in data.get("mail", {}).items()
        }

    # --- Accounts & PPNs ---

    def ensure_account(self, account: UserAccount) -> None:
        ppn_str = str(PPN.parse(account.ppn))
        if ppn_str not in self.accounts:
            self.accounts[ppn_str] = UserAccount(
                ppn=ppn_str,
                full_name=account.full_name,
                office=account.office,
                project_note=account.project_note,
                password=account.password,
                pony_tab=account.pony_tab,
                last_login=account.last_login,
            )
            self.files.setdefault(ppn_str, {})

    def get_account(self, ppn: PPN | str) -> Optional[UserAccount]:
        ppn_str = str(ppn) if isinstance(ppn, PPN) else str(PPN.parse(ppn))
        return self.accounts.get(ppn_str)

    def find_accounts_by_prg(self, prg: str) -> List[UserAccount]:
        target = prg.strip().upper()
        matches: List[UserAccount] = []
        for acc in self.accounts.values():
            p = PPN.parse(acc.ppn)
            if p.prg == target or target in acc.full_name.upper():
                matches.append(acc)
        return matches

    def touch_login(self, ppn: PPN) -> None:
        ppn_str = str(ppn)
        acc = self.accounts.get(ppn_str)
        if acc is None:
            acc = UserAccount(
                ppn=ppn_str,
                full_name=f"SAIL User {ppn.prg}",
                office="Artificial Intelligence Lab",
                project_note="WAITS Time-Sharing",
            )
            self.accounts[ppn_str] = acc
            self.files.setdefault(ppn_str, {})
        acc.last_login = _now_iso()
        self.save()

    # --- Files ---

    def read_file(self, name: str, ext: str, ppn: PPN) -> Optional[WAITSFile]:
        self.disk_ops += 1
        ppn_str = str(ppn)
        key = self._file_key(name, ext)
        return self.files.get(ppn_str, {}).get(key)

    def resolve_file(
        self,
        spec: str,
        current_ppn: PPN,
        search_exts: Tuple[str, ...] = ("", "SAI", "LSP", "PUB", "SCR", "MUS", "TXT", "DOC"),
        fallback_ppns: Tuple[PPN, ...] = (),
    ) -> Optional[WAITSFile]:
        """Locate a file using explicit PPN/ext, or fall back to standard extensions/libraries."""
        name, ext, ppn = parse_file_spec(spec, current_ppn, default_ext="")
        if "*" in name or "?" in name or "*" in ext:
            return None
        if ext:
            found = self.read_file(name, ext, ppn)
            if found is not None:
                return found
            for fb in fallback_ppns:
                found = self.read_file(name, ext, fb)
                if found is not None:
                    return found
            return None

        for candidate_ext in search_exts:
            found = self.read_file(name, candidate_ext, ppn)
            if found is not None:
                return found
        for fb in fallback_ppns:
            for candidate_ext in search_exts:
                found = self.read_file(name, candidate_ext, fb)
                if found is not None:
                    return found
        return None

    def write_file(
        self,
        name: str,
        ext: str,
        ppn: PPN,
        content: str,
        *,
        protection: Optional[str] = None,
        e_formatted: bool = False,
        persist: bool = True,
    ) -> WAITSFile:
        self.disk_ops += 1
        ppn_str = str(ppn)
        n = name.strip().upper()[:6]
        e = ext.strip().upper()[:3]
        key = self._file_key(n, e)
        bucket = self.files.setdefault(ppn_str, {})
        existing = bucket.get(key)
        now = _now_iso()
        if existing is not None:
            existing.content = content
            existing.modified = now
            if protection is not None:
                existing.protection = protection
            if e_formatted:
                existing.e_formatted = True
            wf = existing
        else:
            wf = WAITSFile(
                name=n,
                ext=e,
                ppn=ppn_str,
                content=content,
                protection=protection or "055",
                created=now,
                modified=now,
                e_formatted=e_formatted,
            )
            bucket[key] = wf
        if persist:
            self.save()
        return wf

    def delete_file(self, name: str, ext: str, ppn: PPN) -> bool:
        self.disk_ops += 1
        ppn_str = str(ppn)
        key = self._file_key(name, ext)
        bucket = self.files.get(ppn_str, {})
        if key in bucket:
            del bucket[key]
            self.save()
            return True
        return False

    def rename_file(
        self,
        src_name: str,
        src_ext: str,
        src_ppn: PPN,
        dst_name: str,
        dst_ext: str,
        dst_ppn: PPN,
    ) -> bool:
        wf = self.read_file(src_name, src_ext, src_ppn)
        if wf is None:
            return False
        self.write_file(
            dst_name,
            dst_ext,
            dst_ppn,
            wf.content,
            protection=wf.protection,
            e_formatted=wf.e_formatted,
            persist=False,
        )
        self.delete_file(src_name, src_ext, src_ppn)
        return True

    def copy_file(
        self,
        src_name: str,
        src_ext: str,
        src_ppn: PPN,
        dst_name: str,
        dst_ext: str,
        dst_ppn: PPN,
    ) -> Optional[WAITSFile]:
        wf = self.read_file(src_name, src_ext, src_ppn)
        if wf is None:
            return None
        return self.write_file(
            dst_name,
            dst_ext,
            dst_ppn,
            wf.content,
            protection=wf.protection,
            e_formatted=wf.e_formatted,
        )

    def set_protection(self, name: str, ext: str, ppn: PPN, code: str) -> bool:
        wf = self.read_file(name, ext, ppn)
        if wf is None:
            return False
        if not re.fullmatch(r"[0-7]{3}", code):
            raise ValueError("Protection must be a 3-digit octal code (e.g., 055)")
        wf.protection = code
        wf.modified = _now_iso()
        self.save()
        return True

    def list_files(
        self,
        ppn: PPN,
        name_pat: str = "*",
        ext_pat: str = "*",
    ) -> List[WAITSFile]:
        self.disk_ops += 1
        out: List[WAITSFile] = []
        for ppn_str, bucket in sorted(self.files.items()):
            cur_ppn = PPN.parse(ppn_str)
            if not fnmatch.fnmatch(cur_ppn.prj, ppn.prj) or not fnmatch.fnmatch(
                cur_ppn.prg, ppn.prg
            ):
                continue
            for wf in bucket.values():
                if fnmatch.fnmatch(wf.name, name_pat.upper()) and fnmatch.fnmatch(
                    wf.ext, ext_pat.upper()
                ):
                    out.append(wf)
        out.sort(key=lambda f: (f.ppn, f.name, f.ext))
        return out

    # --- Mail Spool ---

    def send_mail(self, sender_ppn: PPN, recipient_prg: str, subject: str, body: str) -> MailMessage:
        prg = recipient_prg.strip().upper()[:3]
        msg = MailMessage(
            sender_ppn=str(sender_ppn),
            recipient_prg=prg,
            subject=subject.strip() or "(no subject)",
            body=body.rstrip(),
        )
        self.mail.setdefault(prg, []).append(msg)
        self.save()
        return msg

    def get_mail(self, prg: str, *, unread_only: bool = False) -> List[MailMessage]:
        msgs = list(self.mail.get(prg.strip().upper()[:3], []))
        if unread_only:
            return [m for m in msgs if not m.read]
        return msgs

    def mark_all_read(self, prg: str) -> None:
        msgs = self.mail.get(prg.strip().upper()[:3], [])
        changed = False
        for m in msgs:
            if not m.read:
                m.read = True
                changed = True
        if changed:
            self.save()

    # --- Prancing Pony (PONY) Ledger ---

    def get_pony_tab(self, ppn: PPN) -> float:
        acc = self.get_account(ppn)
        return acc.pony_tab if acc else 0.0

    def charge_pony(self, ppn: PPN, amount: float) -> float:
        acc = self.get_account(ppn)
        if acc is None:
            self.touch_login(ppn)
            acc = self.get_account(ppn)
        assert acc is not None
        acc.pony_tab = round(acc.pony_tab + amount, 2)
        self.save()
        return acc.pony_tab

    def pay_pony(self, ppn: PPN, amount: Optional[float] = None) -> float:
        acc = self.get_account(ppn)
        if acc is None:
            return 0.0
        if amount is None:
            acc.pony_tab = 0.0
        else:
            acc.pony_tab = round(max(0.0, acc.pony_tab - amount), 2)
        self.save()
        return acc.pony_tab

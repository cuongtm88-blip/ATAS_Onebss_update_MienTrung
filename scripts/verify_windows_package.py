from __future__ import annotations

import hashlib
import sys
import tempfile
import zipfile
from pathlib import Path
from types import CodeType

from PyInstaller.archive.readers import CArchiveReader

from ats_onebss import __version__


ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = "Giao phiếu_MT_v1.xlsx"


def _code_strings(code: CodeType) -> list[str]:
    values: list[str] = []
    for constant in code.co_consts:
        if isinstance(constant, str):
            values.append(constant)
        elif isinstance(constant, CodeType):
            values.extend(_code_strings(constant))
    return values


def _find_code(code: CodeType, name: str) -> CodeType | None:
    if code.co_name == name:
        return code
    for constant in code.co_consts:
        if isinstance(constant, CodeType):
            found = _find_code(constant, name)
            if found is not None:
                return found
    return None


def verify(archive_path: Path) -> None:
    expected_version = __version__
    source_workbook = next(
        path
        for path in ROOT.glob("*.xlsx")
        if path.name == WORKBOOK
    )
    with zipfile.ZipFile(archive_path) as package:
        files = set(package.namelist())
        root = "ATS-OneBSS/"
        required = {
            f"{root}ATS-OneBSS.exe",
            f"{root}VERSION.txt",
            f"{root}_internal/{WORKBOOK}",
            f"{root}_internal/regions.toml",
            f"{root}_internal/regions/central/config.toml",
            f"{root}_internal/regions/central/project_rules.toml",
        }
        missing = sorted(required - files)
        if missing:
            raise RuntimeError(f"Gói thiếu tệp Miền Trung: {missing}")
        version = package.read(f"{root}VERSION.txt").decode("ascii").strip()
        if version != expected_version:
            raise RuntimeError(
                f"Sai phiên bản trong gói: {version}; cần {expected_version}"
            )
        packaged_workbook = package.read(f"{root}_internal/{WORKBOOK}")
        source_hash = hashlib.sha256(source_workbook.read_bytes()).hexdigest()
        package_hash = hashlib.sha256(packaged_workbook).hexdigest()
        if source_hash != package_hash:
            raise RuntimeError("Workbook trong gói không khớp workbook nguồn MT")

        for filename in (
            "regions.toml",
            "regions/central/config.toml",
            "regions/central/project_rules.toml",
        ):
            if package.read(f"{root}_internal/{filename}") != (ROOT / filename).read_bytes():
                raise RuntimeError(f"Cấu hình trong gói không khớp nguồn MT: {filename}")

        binary = package.read(f"{root}ATS-OneBSS.exe")
        with tempfile.TemporaryDirectory() as temp_dir:
            executable = Path(temp_dir) / "ATS-OneBSS.exe"
            executable.write_bytes(binary)
            archive = CArchiveReader(str(executable))
            pyz_name = next(name for name in archive.toc if name.endswith(".pyz"))
            pyz = archive.open_embedded_archive(pyz_name)
            module = pyz.extract("ats_onebss.browser")
            version_module = pyz.extract("ats_onebss")
        if not isinstance(module, CodeType):
            raise RuntimeError("Không đọc được module browser nhúng trong app")
        if not isinstance(version_module, CodeType) or expected_version not in (
            _code_strings(version_module)
        ):
            raise RuntimeError("Phiên bản trong code app không khớp phiên bản gói")

        constants = _code_strings(module)
        for expected in (
            "Ghi lại",
            "Gửi SMS",
        ):
            if expected not in constants:
                raise RuntimeError(
                    f"App đóng gói chưa chứa thay đổi cần thiết: {expected}"
                )
        if _find_code(module, "_click_dialog_action") is None or _find_code(
            module, "_wait_for_assignment_ui_idle"
        ) is None:
            raise RuntimeError("App đóng gói chưa chứa helper xử lý popup mới")
        for name in (
            "_grid_ticket_rows", "_select_assignment_tickets", "_verify_assignment_popup"
        ):
            if _find_code(module, name) is None:
                raise RuntimeError(f"App đóng gói thiếu xử lý lưới OneBSS: {name}")
        if not any("shadowRoot" in value for value in constants):
            raise RuntimeError("App đóng gói thiếu xử lý checkbox Shadow DOM")
        save_method = _find_code(module, "_save_and_send_sms")
        actions = (
            [
                value
                for value in save_method.co_consts
                if isinstance(value, str) and value in {"Ghi lại", "Gửi SMS"}
            ]
            if save_method is not None
            else []
        )
        if actions != ["Ghi lại", "Gửi SMS"]:
            raise RuntimeError("App không lưu rồi mới gửi SMS theo đúng thứ tự")

    print(
        f"Windows package ATS OneBSS Central {expected_version} verified: "
        "matching workbook, Central configuration and updated grid/popup handlers."
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Cách dùng: verify_windows_package.py <gói.zip>")
    verify(Path(sys.argv[1]).resolve())

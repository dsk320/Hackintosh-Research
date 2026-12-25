"""Plan the per-launch macOS experiment. Use --launch to actually open the editor."""
import argparse
import platform
import shlex
import subprocess
from pathlib import Path


def command(editor, project, device, cvars, ansi):
    result = ["/usr/bin/open", "-n", "--env", "NVKZINK_DISABLE=1",
              "--env", f"force_vk_devicename={device}", str(editor), "--args",
              str(project), "-metalsm5", "-noraytracing", "-NoLiveCoding"]
    if ansi:
        result.append("-ansimalloc")
    if cvars:
        result.append(f"-cvarsini={cvars}")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--device", required=True, help="Actual NVMTL GPU name on this test host")
    parser.add_argument("--editor", type=Path, default=Path("/Users/Shared/Epic Games/UE_5.7/Engine/Binaries/Mac/UnrealEditor.app"))
    parser.add_argument("--cvars", type=Path)
    parser.add_argument("--allocator", choices=["ansi", "default"], default="ansi")
    parser.add_argument("--launch", action="store_true")
    args = parser.parse_args()
    project, editor = args.project.expanduser().resolve(), args.editor.expanduser().resolve()
    config = args.cvars.expanduser().resolve() if args.cvars else None
    if project.suffix != ".uproject" or not args.device.strip():
        parser.error("provide a .uproject path and the device name")
    cmd = command(editor, project, args.device, config, args.allocator == "ansi")
    if not args.launch:
        print(shlex.join(cmd))
        return
    if platform.system() != "Darwin" or platform.machine() != "x86_64":
        parser.error("this test is intended for Intel macOS")
    if not project.is_file() or not (editor / "Contents/MacOS/UnrealEditor").is_file():
        parser.error("check project and editor paths")
    if config and not config.is_file():
        parser.error("missing cvars file")
    check = subprocess.run(["/usr/bin/pgrep", "-x", "UnrealEditor"], stdout=subprocess.DEVNULL)
    if check.returncode != 1:
        parser.error("cannot confirm the editor is closed, check existing sessions")
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()

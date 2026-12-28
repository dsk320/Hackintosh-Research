# P360 Tower · OpenCore 1.0.9

[Release and checksums](https://github.com/dsk320/Hackintosh-Research/releases/tag/p360-oc109-r1) · [Full Chinese installation guide](README.md) · [Hardware checklist](HARDWARE.md) · [Components and licenses](CREDITS.md)

This experimental snapshot comes from the OCSTART volume on a ThinkStation P360 Tower with an i9-12900K, an RTX 3080 and Intel macOS 15.8.4 build 24H326. No public template includes working machine identifiers. **Never boot the Template directory.** Use only a verified, personalized copy on separate test media. This is a research kit for experienced users with physical recovery access.

## Before using it

- Check the processor topology, ACPI namespace, USB wiring and PCI paths on the target computer. There are 40 ACPI patches for processor entries PR24 through PR63. The P360-specific kexts are gated to Darwin 24.6.0 on x86_64. Tiny, Ultra, other processors and other OS builds are untested.
- This exact configuration relaxes SIP and AMFI protections, disables the OpenCore secure boot model and excludes IONDRVSupport. Booting can change NVRAM even from USB. Keep your original independent boot media, firmware settings, data backups and Windows recovery key available. Shut down any VM using physical disks. Do not change storage mode or erase existing partitions.
- The USB wiring favors the front panel. [Review the port table](https://github.com/dsk320/Hackintosh-Research/blob/main/ThinkStation-P360-Hackintosh/usb.md). The rear Type-A ports have USB 2.0 mappings. The optical drive rule is device specific. Internal audio, fan RPM, sleep and wake remain limited. Start with one display, wired input and no critical peripherals.
- The [RC25 system driver](https://github.com/dsk320/nvidia-macos-driver-nvk/releases/tag/v3.4.1-dsk-rc25) is separate. See its [recovery guide](https://github.com/dsk320/nvidia-macos-driver-nvk/blob/dsk-rc25/rc25/RECOVERY.md) first. The RTX 3080 may show a black screen without matching system drivers. Do not test sleep, graphics removal or display switching on your only working environment.

## Generate and verify

Download P360-OC109-R1.zip and SHA256SUMS. From the download directory, verify the checksum before extraction. Use a fresh local folder outside a synced directory. Run as an ordinary user with Python 3.9 or later. This bundle has no Apple notarization. The matching upstream tools and their hashes are documented in [the manifest](manifest.json).

```bash
shasum -a 256 -c SHA256SUMS
unzip -q P360-OC109-R1.zip
cd P360-OC109-R1
python3 -I -B prepare.py
python3 -I -B prepare.py --verify Local-P360/EFI
```

On x64 Windows use `Get-FileHash -Algorithm SHA256 .\P360-OC109-R1.zip`, compare with SHA256SUMS, extract and use `py -3 -I -B -X utf8 prepare.py`. A command file is included for Windows and macOS. On x86-64 Linux use the Python commands above. Only the macOS path was exercised on hardware.

The public kit contains 56 EFI files and a pinned list of 72 files from six upstream archives. Every selected file is checked against SHA-256. Run `prepare.py --check` for a dry run. Run `prepare.py --cache` before moving a fresh kit to an offline machine, then `prepare.py --offline` on the destination. For regression checks run `python3 -I -B test_kit.py` with the cache prepared. The builder verifies all references and runs ocvalidate 1.0.9 before and after personalization. It refuses to overwrite Local-P360.

The tool creates a MacPro7,1 serial and MLB with macserial, a UUIDv4 and a random locally administered unicast ROM. It makes no changes to the NIC. Keep this set private and stable. Never share Local-P360 or replace an existing machine's known-good identity with newly generated values. Uniqueness and Apple service activation are not guaranteed.

## Boot and rollback

1. Identify a separate, empty, FAT32 UEFI test partition by physical disk, capacity and bus. Follow the [USB preparation guide](https://dortania.github.io/OpenCore-Install-Guide/installer-guide/) if needed. Keep the OS installer on separate media. This kit contains no OS installer.
2. Copy the generated EFI directory intact, including dotfiles. The test partition must contain `EFI/BOOT/BOOTx64.efi` and `EFI/OC/config.plist`. Avoid nesting EFI inside EFI. Never overwrite an existing EFI or Windows Boot Manager. Check the copied EFI with `prepare.py --verify` and its path.
3. Eject the test volume, shut down normally and choose the USB device from the firmware one-time UEFI menu. The picker has a five-second timeout. Use the arrow keys and Enter to choose the test macOS volume. Leave the default boot order unchanged.
4. Verify display, input, CPU topology, networking, USB, storage, system security status, normal shutdown and cold boot. Only consider [disk migration](https://dortania.github.io/OpenCore-Post-Install/universal/oc2hdd.html) after repeatable USB starts and a verified fallback. This kit was checked offline and has not been boot-tested on a second computer.
5. On failure, use the original boot path. Unplugging the test USB cannot undo all firmware variable changes. In the auxiliary menu, **Start once without NVIDIA driver** attempts a one-time bypass. **Remove NVIDIA driver** is destructive. Do not use it to test a boot.

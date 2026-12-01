# limine

## EDK2 OVMF firmware images for `check()`

The `limine` test suite relies on images of EDK2 OVMF firmware for QEMU built from [this repo](https://github.com/osdev0/edk2-ovmf-stable-bins) (said images are booted as part of the test suite).

If `check()` fails, try to bump the `_ovmfbins` variable to the latest [`edk2-ovmf-stable-bins` tag](https://github.com/osdev0/edk2-ovmf-stable-bins/tags).

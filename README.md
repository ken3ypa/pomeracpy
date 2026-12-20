<div align="center">

# pomeracpy

Browser-based screen mirror and remote keyboard for Linux framebuffer devices such as Pomera DM250.

[![CI](https://img.shields.io/github/actions/workflow/status/ken3ypa/pomeracpy/ci.yml?branch=main&style=for-the-badge&label=CI)](https://github.com/ken3ypa/pomeracpy/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue?style=for-the-badge)](pyproject.toml)
[![License: MIT](https://img.shields.io/github/license/ken3ypa/pomeracpy?style=for-the-badge)](LICENSE)

<p>
  <a href="#features">Features</a> ·
  <a href="#install">Install</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#configuration">Configuration</a> ·
  <a href="#development-and-testing">Development</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

<img src="assets/demo.gif" alt="pomeracpy browser viewer demo" width="880" />

<sub><i>Browser viewer streaming a 1024x600 Linux framebuffer with remote keyboard input and ASCII clipboard paste.</i></sub>

</div>

pomeracpy streams a Linux framebuffer (/dev/fb0) to any web browser and injects key events back into the device through /dev/uinput. It needs no X11, Wayland, or VNC client, making it suitable for console-first handhelds like Pomera DM250 running Debian, as well as Raspberry Pi and other embedded Linux devices.

## Features

| Capability | Details |
| --- | --- |
| Zero display-server dependency | Reads /dev/fb0 via mmap and injects keys via /dev/uinput |
| Automatic geometry detection | Queries FBIOGET_VSCREENINFO and FBIOGET_FSCREENINFO for resolution, stride, and 32/24/16bpp color order |
| Low idle overhead | Computes an Adler-32 checksum per frame and encodes JPEG only when pixels change |
| Remote keyboard and paste | Forwards browser key events plus ASCII text paste with JIS and US key tables |
| Access control | Supports optional shared-token auth (Bearer, custom header, query string, HttpOnly cookie) and read-only mode |

## Install

Install Python 3.10+ and Pillow on the target Linux device, then install pomeracpy:

```sh
sudo apt-get install -y python3-pil
pip install git+https://github.com/ken3ypa/pomeracpy.git
```

## Quick start

Run the server as root (or a user with read access to /dev/fb0 and write access to /dev/uinput):

```sh
sudo pomeracpy --host 0.0.0.0 --port 18765 --layout jis
```

Open http://<device-ip>:18765/ in a desktop browser and click the screen to send keyboard input. On Pomera DM250 or other Tailscale-connected devices, bind to the Tailscale address or set a token:

```sh
sudo pomeracpy --token my-secret-token --layout jis
```

Then open http://<device-ip>:18765/?token=my-secret-token. The server sets an HttpOnly cookie so subsequent stream and key requests stay authenticated.

To run pomeracpy on boot, copy [systemd/pomeracpy.service](systemd/pomeracpy.service) to /etc/systemd/system/pomeracpy.service and enable it:

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now pomeracpy
```

## Configuration

Defaults are shown below. Pass flags or environment variables only for values you want to change.

| Flag | Environment variable | Default | Description |
| --- | --- | --- | --- |
| --host | POMERACPY_HOST | 0.0.0.0 | Bind address |
| --port | POMERACPY_PORT | 18765 | HTTP listen port |
| --fb | POMERACPY_FB | /dev/fb0 | Framebuffer device path |
| --uinput | POMERACPY_UINPUT | /dev/uinput | uinput device path |
| --quality | POMERACPY_QUALITY | 88 | JPEG quality (10 to 95) |
| --fps | POMERACPY_FPS | 20 | Maximum stream frame rate when pixels change |
| --layout | POMERACPY_LAYOUT | jis | Keyboard layout for text paste (jis or us) |
| --token | POMERACPY_TOKEN | unset | Shared secret required on all routes except /health |
| --read-only | none | false | Disable /key and /paste input endpoints |
| --backlight-cmd | POMERACPY_BACKLIGHT_CMD | /usr/local/bin/pomera-backlight | Optional backlight helper supporting up and down arguments |

## Development and testing

Run unit and HTTP integration tests locally:

```sh
uv run --with pytest pytest -q
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines, [SECURITY.md](SECURITY.md) for vulnerability reporting, and [CHANGELOG.md](CHANGELOG.md) for release history.

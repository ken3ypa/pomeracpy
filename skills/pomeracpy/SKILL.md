---
name: pomeracpy
description: Install, run, and troubleshoot pomeracpy for mirroring a Linux framebuffer (/dev/fb0) to a browser and sending remote keyboard input via /dev/uinput.
---

# pomeracpy

Use pomeracpy to mirror a Linux console or framebuffer device (such as Pomera DM250 or Raspberry Pi) into a desktop browser without X11 or VNC.

## Install on target Linux device

```sh
sudo apt-get install -y python3-pil
pip install git+https://github.com/ken3ypa/pomeracpy.git
```

## Run

```sh
sudo pomeracpy --host 0.0.0.0 --port 18765 --layout jis
```

Pass --token SECRET to require authentication on all routes except /health, or --read-only to disable /key and /paste.

## Troubleshooting

- Verify framebuffer access: ls -la /dev/fb0 and cat /sys/class/graphics/fb0/virtual_size /sys/class/graphics/fb0/bits_per_pixel
- Verify uinput access: ls -la /dev/uinput (load modprobe uinput if missing)
- Check server health: curl -s http://<device-ip>:18765/health

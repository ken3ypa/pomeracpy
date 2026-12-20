# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Automatic framebuffer geometry and pixel format detection via FBIOGET_VSCREENINFO and FBIOGET_FSCREENINFO (32bpp, 24bpp, and 16bpp RGB565 with stride support).
- Change-triggered MJPEG streaming over HTTP with near-zero idle CPU usage.
- Remote keyboard input through Linux /dev/uinput with JIS and US layout ASCII clipboard paste.
- Optional token authentication (Bearer header, X-Pomeracpy-Token header, query parameter, and HttpOnly cookie) and read-only mirror mode.
- Systemd service template and bundled Agent Skill.

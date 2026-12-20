# Contributing

Bug reports, device compatibility notes, and pull requests are welcome.

## Design principles

- Keep runtime dependencies minimal (Python standard library plus Pillow).
- Avoid requiring X11, Wayland, or external VNC clients.
- Keep idle CPU and network usage near zero when the framebuffer has not changed.
- Test hardware-independent logic (ioctl parsing, pixel conversion, key mapping, HTTP routes, and auth) without needing a physical framebuffer.

## Local development

Run the test suite locally before opening a pull request:

```sh
uv run --with pytest pytest -q
```

## Pull request checklist

- Keep each pull request focused on one change.
- Add or update unit tests for new behavior or bug fixes.
- Update README.md and CHANGELOG.md when changing CLI flags, endpoints, or user-visible behavior.

# Roku Cloud Integration for Home Assistant

A Home Assistant custom integration that polls the Roku Cloud API to expose the Guest Mode state of each Roku device in your account as a binary sensor (one per device). No other device attributes are exposed.

## Disclaimer

**Unofficial.** This project is not affiliated with, endorsed by, or supported by Roku, Inc. It works by polling an undocumented endpoint of the my.roku.com account site using your own account session, which may violate Roku's Terms of Service and may stop working without notice if Roku changes their API. Use at your own risk; no warranty of any kind. You are responsible for your own account.

## Installation

Install via HACS by adding this repository as a custom repository (Category: Integration). After installing, restart Home Assistant and add the integration via **Settings → Devices & Services → Add Integration → Roku Cloud**.

## Authentication

This integration authenticates using your Roku account session cookie. To obtain the cookie header, log in to [my.roku.com](https://my.roku.com) in your browser, then copy the full `Cookie:` header value from a network request (e.g., using browser DevTools). Paste this value into the configuration flow. The cookie will expire periodically and will need to be re-entered when it does.

> ⚠️ **Your session cookie is a credential** — it grants access to your Roku account. Never paste it into a GitHub issue, log, screenshot, or anywhere public. The integration stores it only in Home Assistant's encrypted config-entry storage. If you ever expose it, sign out of my.roku.com to invalidate the session.

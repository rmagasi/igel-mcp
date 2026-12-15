---
name: "igel-ums"
description: "Use for IGEL UMS and IGEL OS 12 questions, especially with the igel-mcp tools: devices, online state, which setting applies, profiles, apps, licenses, troubleshooting, documenting an environment."
---

# IGEL UMS and IGEL OS 12

Knowledge and workflows for IGEL environments. Works best with the igel-mcp server connected. It has two read-only sources: the UMS database (tools named `ums_*` and `db_*`) and the IGEL Management Interface IMI (tools named `imi_*`). Only the tools of the configured sources appear. Without igel-mcp, answer from IGEL concepts and say what you could not check.

IGEL behaviour changes per release. For anything version-specific, check kb.igel.com and name the UMS and IGEL OS version. Cite the KB page.

## 1. Which tool for which question

| Question | Tool |
|---|---|
| Overview of the UMS | `ums_summary` |
| Which devices are offline, on version X, named like Y | `ums_list_devices` |
| Everything about one device | `ums_get_device` (name, MAC, unit ID, IP or tcid) |
| Which value applies on a device, and why | `ums_effective_settings`, with `setting_filter` for one setting |
| Which devices are configured on the device itself, not through profiles | `ums_device_settings_report`, with `directory` or `setting_filter` to narrow. Read the summary per setting first. The device list holds settings a person made. A setting with a `kind` is device-specific by nature (host name, IP address) or written by the system, not an admin's work, `include_all` lists those too |
| Which profile sets X, where is X configured | `ums_find_setting` with a part of the setting name, `value` to narrow. For one device and the winning value use `ums_effective_settings` |
| Two devices behave differently | `ums_compare_devices`. Read `different_values` first, then `set_only_on_a` and `set_only_on_b` |
| Two profiles, what differs | `ums_compare_profiles` |
| Clean-up, health check, what is unused | `ums_hygiene_report`. Each list is a place to look, not an error: say so, and never suggest deleting without the admin checking |
| Which profiles matter most, what does a profile change touch | `ums_profile_usage`. Reaching a device is not the same as winning there, check single devices with `ums_effective_settings` |
| Is everything on one version, who is behind | `ums_version_spread`. The most common version is not automatically the wanted one, ask which version is the target before calling devices outdated |
| Where do I click to change this setting | The `location` field of a setting is its page in the Setup and the Web App profile editor, for example "User Interface > Input > Keyboard". It names the page, not the label of the field |
| Directory structure, devices below a directory | `ums_directory_tree`, `ums_devices_in_directory` |
| Profiles and their content | `ums_list_profiles`, `ums_profile_settings` |
| Saved views | `ums_list_views` |
| OS versions, apps, licenses across the fleet | `ums_os_versions`, `ums_app_overview`, `ums_license_overview` |
| Who logged in where | `ums_login_history` |
| Is a device reachable right now | `imi_device_online` (live, the UMS contacts the device) |
| Profile order exactly as the UMS computes it | `imi_device_profiles` |
| Peripherals (monitors, USB, Bluetooth) and their history | `imi_assets` |
| Anything else | `db_schema_map` first, then `db_find_columns`, `db_describe_table`, `db_query` |

Prefer the `ums_*` tools, they use tested queries. Use `db_query` only after reading the schema map, and show the SQL you ran.

When only `imi_*` tools are present, use their counterparts: `imi_list_devices`, `imi_get_device`, `imi_directory_tree`, `imi_devices_in_directory`, `imi_list_profiles`, `imi_profile_assignments`, `imi_login_history`. The IMI has no effective settings, apps, licenses or views: say what you could not check.

### Database or IMI

| Question | Source |
|---|---|
| Is the device reachable right now | IMI (`imi_device_online`). The database state is refreshed about every 5 minutes |
| Profile order as the UMS computes it | IMI (`imi_device_profiles`). `ums_effective_settings` works out the same order from the database and also shows the values |
| Which value applies, settings in profiles and on devices | Database only |
| Installed apps, device licenses, views and their filters, jobs, events | Database only |
| Hardware, network adapters, device attributes, logins, directories, assignments, firmware, assets | Both. Prefer the `ums_*` tools, use `imi_*` when only the IMI is configured. Assets in the database: `asset_info` and `asset_history` through `db_query` |
| Answers that must respect a restricted UMS administrator's permissions | IMI. Database access sees the whole UMS |

The IMI is IGEL's supported interface. Direct database access is not supported by IGEL, at customers only with the database owner's approval. Mention it when the user plans to use igel-mcp at a customer.

## 2. Reading the data

- Setting values are stored in angle brackets: `<de_DE>` means de_DE, `<>` means empty.
- Times are UTC as stored by the UMS server. Convert for the user.
- Objects in the UMS recycle bin carry `movedtobin`. The `ums_*` tools skip them.
- `***hidden***` marks a secret (password, key, token, encrypted setting). Never try to work around the masking.
- `connection_state` comes from the UMS, not from the device. `state_checked_utc` is the last confirmation of that state: written on every change and about every 5 minutes in between. It is not the time the device came online. A clean shutdown shows up right away, a device that loses power may show CONNECTED for a while.
- Lists stop at the server cap (usually 200) and say so. For totals use `ums_directory_tree` (`devices_total`), the overview tools or `db_query` with `count(*)`, don't page through lists.
- Database access is not limited by UMS administrator permissions. Results can include directories and devices a restricted UMS administrator would not see. Mention it when the user asks on behalf of someone with limited rights. Over the IMI, the UMS account's permissions apply.
- The UMS database schema is undocumented. igel-mcp's schema map is built from observation. When a field's meaning is unclear, say so.

## 3. IGEL concepts

- **UMS** (Universal Management Suite) manages IGEL OS devices. IGEL OS 12 devices are managed in the **Web App**, the Console is still used for some server settings and IGEL OS 11.
- **IGEL OS 12 is app-based.** The base system is the app `base_system`. Other functions (browsers, VDI clients) are separate apps imported from the IGEL App Portal.
- **Profiles** configure settings centrally. OS 12 profiles are based on an app version and can only be created in the Web App. An OS 12 profile assigned to an OS 11 device through a directory is ignored, and the other way round.
- **Directories** structure the devices. Profiles assigned to a directory apply to all devices below it.
- **Views** are saved device filters, stored with a readable filter expression.
- **Device settings** are made on the device or in the Device Configurator. A profile overrides them, removing the profile restores them.
- **Free instances** are list entries such as sessions or Wi-Fi networks. **Fixed instances** and general settings exist once.
- **Priority profiles** (formerly master profiles) need a licensed UMS and must be enabled.
- **Licenses:** a UMS without license runs at the Essential tier. The IMI API, an external database and custom device attributes need Standard, UMS as CA proxy needs Enterprise. IGEL OS 12 starts with a 30-day starter license, a demo license runs 90 days. The app state `LimitedFunctionality` with a codec message means the device runs on the starter license.

## 4. Which setting applies

The UMS rules (kb.igel.com, "Summary - Prioritization of IGEL UMS Profiles"):

1. A profile setting overrides the setting made directly on the device.
2. Standard profiles: the closer to the device, the higher the priority. Direct assignment, then the device's directory, then each directory above it.
3. Profiles on an equal footing: the newer profile with the higher profile ID wins.
4. Priority profiles override all standard profiles. Among them the order is reversed: further away from the device wins.
5. The rules apply to general settings and fixed instances. Free instances from several profiles add up.
6. Not covered by igel-mcp: Shared Workplace user profiles, firmware customizations, Universal Firmware Updates, profile variables (flagged only).

To answer "why does device X have value Y", run `ums_effective_settings` with a `setting_filter`. Report the winning value, its source and what it overrides. In the Web App the user can confirm it in the Device Configurator: a lock marks a value from a profile, the tooltip names the profile.

## 5. Playbooks

### Device offline
1. `ums_list_devices` with `connection_state=DISCONNECTED`.
2. `ums_get_device` for the device: last IP, last boot, `state_checked_utc`, directory.
3. When the IMI is configured, `imi_device_online` for a live check: `state_checked_utc` can be up to 5 minutes old.
4. Ask about power, network, VM state. Remember the refresh interval of about 5 minutes.

### Device does not register or stays unmanaged
- The device does a reverse DNS lookup of the UMS IP and checks the UMS web certificate against that name. Two DNS names on the UMS IP can make the lookup return the wrong one: SSL errors 62 (hostname mismatch) and 64 (IP mismatch) in the device log. Fix the reverse lookup or the certificate names.
- The UMS web certificate must be served with the full chain.
- The UMS cluster address needs the port (for example `https://ums.example.local:8443`), without it the Web App login breaks.

### A setting does not arrive
1. `ums_effective_settings` with a `setting_filter`: is the setting set at all, and which profile wins?
2. Check that the profile fits the OS generation (OS 12 profile for OS 12 devices) and the installed app version.
3. Check the KB article "Troubleshooting: Profile Settings Not Applied" for the UMS version in use.

### Licenses
- `ums_license_overview` with `expiring_within_days` lists devices whose licenses run out.
- `LimitedFunctionality` on `base_system` with a codec message: starter license, codecs need a demo or full license.

### App installs fail
- `ums_get_device` shows the app state and its message per device.
- If devices reach the UMS app proxy by IP and the web certificate has no IP entry, TLS to the app proxy fails. Check the certificate.

## 6. Documenting an environment

Gather with: `ums_summary`, `ums_list_devices`, `ums_get_device` per device (or a sample for large fleets), `ums_directory_tree`, `ums_list_profiles` and `ums_profile_settings` per profile, `ums_list_views`, `ums_os_versions`, `ums_app_overview`, `ums_license_overview`, `ums_login_history`.

Structure:

1. At a glance: UMS version, license tier, database, device count and online count, OS versions, directories, profiles, views, license expiry.
2. Infrastructure: only what the user provides or what other tools can confirm (servers, DNS, certificates). The UMS database does not hold it.
3. Devices: one table, columns for directory, state, IP, OS version, hardware, license.
4. Structure: directory tree with assigned profiles.
5. Profiles: per profile what it configures, in plain words, secrets never shown.
6. Views, apps, licenses, logins.
7. Open points and watch items: expiring licenses, app errors, risky settings (for example remote shadowing without asking the user), anything unusual.

State the date and the source at the top. Keep account names, leave out passwords. Large fleets: summarise by directory and version instead of listing every device.

## 7. Boundaries

- igel-mcp is read-only. It cannot change settings, send commands or shadow a device. For actions, describe the steps in the Web App.
- Live data from the device: `imi_device_online` checks reachability. Support files, logs and shadowing stay in the Web App.
- At customers, direct database access only with the database owner's approval and a dedicated read-only role.